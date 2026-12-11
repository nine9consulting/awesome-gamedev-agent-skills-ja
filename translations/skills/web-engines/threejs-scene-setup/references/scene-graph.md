<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# three.js シーンツリー、カメラ、クリーンアップ (r150+)

シーン設定スキルの奥深さ：座標体系、`Object3D`階層、正射カメラ、リソースの解放、および解像度予算

コンテンツ：

- 座標と慣例
- Object3D階層
- PerspectiveCamera と OrthographicCamera
- リソースの解放（リークを回避）
- ループの停止と再開始
- レンダリングオンデマンド
- アダプティブリゾリューション

## 座標と慣例

- 右利き座標系：**+Xが右、+Yが上、+Zが視聴者向き**。新しい `PerspectiveCamera` は **-Z** を下に見ます。
- 回転は **ラジアン**（ただし `PerspectiveCamera` の `fov` は度数単位）で行われます。度数を想定する場合は `THREE.MathUtils.degToRad(deg)` を使用してください。
- 単位は任意だが、一貫性を保つこと。glTFモデルはメートル単位で作成されている；プロジェクト全体で同じスケールを選び、それを維持する

## Object3D階層

すべての視覚的な要素（`Mesh`、`Group`、`Camera`、`Light`）は `Object3D` を継承し、`position`、`rotation`、`quaternion`、および `scale` を持つ。子オブジェクトは親の変換を継承する

```js
import * as THREE from 'three';

const turret = new THREE.Group();         // empty transform node
turret.add(barrelMesh);                   // child, positioned relative to turret
scene.add(turret);
turret.rotation.y = Math.PI / 4;          // rotates the whole group

barrelMesh.removeFromParent();            // detach (r129+)
scene.add(barrelMesh);                    // re-parent to the scene root
```

便利なトラバース／リクエストヘルパー：

```js
scene.getObjectByName('Player');          // first descendant with that .name
root.traverse((obj) => { /* visit every descendant */ });
obj.getWorldPosition(new THREE.Vector3()); // world-space position
```

物理体やプレイオブジェクトの親をスケーリングしない：非単位スケールの親は子供に累積され、世界空間の計算（レイキャスト、距離）に誤差をもたらす。

## PerspectiveCamera と OrthographicCamera

- **PerspectiveCamera(fov, aspect, near, far)** — 距離に応じてオブジェクトが縮小する。3Dのデフォルト設定。`near`/`far`はシーンが許容する範囲でできるだけ密に保つこと。遠近比が大きすぎると、深さ精度（z-fighting）が損なわれる。
- **OrthographicCamera(左、右、上、下、近く、遠)** — パースペクティブなし；2.5D、等角、またはCAD風の視点に最適。視野をアスペクト比に合わせる。

```js
const aspect = window.innerWidth / window.innerHeight;
const d = 5;
const cam = new THREE.OrthographicCamera(-d * aspect, d * aspect, d, -d, 0.1, 100);
// On resize, recompute left/right from the new aspect, then updateProjectionMatrix().
```

プロJECTIONプロパティ（`aspect`、`fov`、視野の範囲、`zoom`）を変更した後は必ず `camera.updateProjectionMatrix()` を呼び出す

## リソースの解放（リークを回避）

three.jsはGPUのメモリを自動で解放してくれない。シーンからオブジェクトを削除しても、GPU上で何も解放されない；幾らかの幾何学、マテリアル、テクスチャを明示的に解放する必要がある

```js
// Disposes everything under obj. Skip geometries/materials/textures that other
// objects still share, or they will be re-uploaded (or break) on the next frame.
function disposeObject(obj) {
  obj.traverse((node) => {
    if (node.geometry) node.geometry.dispose();
    const materials = Array.isArray(node.material) ? node.material : [node.material];
    for (const mat of materials) {
      if (!mat) continue;
      for (const key of Object.keys(mat)) {
        const value = mat[key];
        if (value && value.isTexture) value.dispose(); // map, normalMap, etc.
      }
      mat.dispose();
    }
    if (node.isSkinnedMesh) node.skeleton.dispose();    // bone texture
    node.dispose();   // Object3D.dispose() (r186+): shadow maps, instancing buffers
  });
  obj.removeFromParent();
}
```

`Object3D.dispose()`はr186以降すべてのオブジェクトに存在する（それ以前は照明、`InstancedMesh`、および`BatchedMesh`のみが持っていた — 旧バージョンでは`node.dispose?.()`で保護する）。基本メソッドは幾何学、マテリアル、テクスチャを解放しない；それらはすべて手動で管理される（`BatchedMesh`は例外：自身の幾何学を所有し、解放する）

レンダーターゲット(`renderTarget.dispose()`)も解放し、完全に解体時にレンダラー(`renderer.dispose()`)も解放する。レベルを切り替える際は、次のレベルを読み込む前に古いレベルのサブツリーを解放する必要がある。これにより、各遷移ごとにメモリが増大しない。

## ループの停止と再開始

`renderer.setAnimationLoop(fn)`ループを開始します。  `setAnimationLoop(null)`それを止める(e.g. タブがページ可視性で非表示にされた場合 APIまたはメニューが開いている。 これはまた、必要なループでもある  WebXR-  `requestAnimationFrame`XRフレームは駆動しません。

## レンダリングオンデマンド

静的なシーンやエディタでは、継続的なループは不要である。変更（入力、コントロールの`change`イベント、アニメーションのステップ）が発生した際にのみレンダリングを行う。

```js
let needsRender = true;
controls.addEventListener('change', () => { needsRender = true; });
renderer.setAnimationLoop(() => {
  controls.update();          // keeps damping alive; fires 'change' while moving
  if (!needsRender) return;
  needsRender = false;
  renderer.render(scene, camera);
});
```

これは、アニメーションが無いコンテンツの場合、GPUおよびバッテリー消費を大幅に削減する。

## アダプティブリゾリューション

ピクセルレートは、フィル率の予算である。2のピクセルレートは、同じCSSサイズの1のピクセルレートの4倍のピクセルを描画する。ピクセルレートを下げることは、GPUがボトルネックである場合に有効であり、シミュレーションがボトルネックである場合には効果がない。

実行時でのアダプテーション：

- アセットのロードおよびシェーダーのウォームアップ後、数秒間のフレームタイムを測定する。隠されたタブ間の期間やロード中の停止を無視する。
- 持続的なGPU圧力が予算を超える場合、0.25ステップごとに比率を下げ、選択された下限（例：1）まで下げること。デバイスの比率やユーザー設定を超えることは絶対にしない。
- コールドダウンを待って、再び値を上げる前に別途高い回復しきりのしきい値を使用するようにし、比が振動しないようにする。
- ディスプレイや`devicePixelRatio`が変更された場合、選択された比率を再適用し、レンダーターゲットおよびポストプロセスバッファのサイズをレンダラーのサイズに合わせる。
