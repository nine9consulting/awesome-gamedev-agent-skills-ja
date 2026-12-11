<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# three.js glTF のロード

`.gltf` および `.glb` モデルを読み込み、圧縮幾何学 (DRACO, Meshopt) およびテクスチャ (KTX2) を含め、アニメーションクリップを再生する。パターンは **r187** をターゲットとしており、既存プロジェクトはユーザーがアップグレードを要求するまで、ピン留めされたリリースを維持する。glTF がデフォルトの実行時フォーマットとなる：OBJ にはシーングラフやアニメーションがなく、FBX はブラウザ内でパースが重い。

## 使いどころ

- モデルやキャラクターをインポートし、ノード階層を確認し、クリップを再生またはブレンドし、アニメーションされた敵の複数コピーをスポーンする、またはモデルが表示されない場合の修正を行う。
- ファイルは `.gltf` / `.glb` であり、コードは `GLTFLoader`、`DRACOLoader` または `KTX2Loader` から `three/addons/loaders/...` にインポートする
- レンダラー、カメラ、ループ (`threejs-scene-setup` ) ではなく、モデルの照明とマテリアル (`threejs-materials-lighting` ) 、または DCC ツールでのモデリングとエクスポート設定

## 作業手順

1. **ローダーコードを書く前にファイルを確認する** `gltf-transform` が利用可能になったとき：`npx @gltf-transform/cli inspect model.glb` はメッシュ、拡張機能（たとえば `KHR_draco_mesh_compression`、`EXT_meshopt_compression`、`KHR_texture_basisu`）、クリップ、テクスチャサイズをリストアップする。リストに記載された圧縮拡張機能はそれぞれデコーダをアタッチする必要がある。
2. **`GLTFLoader` でロード** (`loadAsync` における非同期コード)。結果として、`gltf.scene`、ルート`Object3D`、および`gltf.animations`、`AnimationClip[]`が得られる.
3. **`gltf.scene` を追加し、フレームを囲む** glTF ユニットはメートルである。コードが制御するパーツの名前と境界をログに記録する.
4. **1つのアニメーションルートごとに1つの `AnimationMixer`**、`mixer.clipAction(clip)`からのアクション、および`mixer.update(seconds)`を毎フレーム実行する.
5. **デコーダーをアタッチする** ステップ1で見つかった拡張機能について。r185以降、`DRACOLoader` および `KTX2Loader` はパスを指定せずにバンドルされたデコーダファイルを検出する。
6. **確認**と[確認](#verify)の組み合わせ

## パターン

### 1. モデルを読み込み、フレームを設定する

```js
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const gltf = await new GLTFLoader().loadAsync('assets/robot.glb');
const root = gltf.scene;
scene.add(root);

const box = new THREE.Box3().setFromObject(root);
console.log('size (m):', box.getSize(new THREE.Vector3()).toArray());
console.log('clips:', gltf.animations.map((c) => c.name));
```

### 2. クリップを再生する

```js
const timer = new THREE.Timer();            // THREE.Clock is deprecated since r183
const mixer = new THREE.AnimationMixer(gltf.scene);
const run = THREE.AnimationClip.findByName(gltf.animations, 'Run') ?? gltf.animations[0];
mixer.clipAction(run).play();

renderer.setAnimationLoop(() => {
  timer.update();
  mixer.update(timer.getDelta());           // seconds, not milliseconds
  renderer.render(scene, camera);
});
```

### クライップ間のクロスフェード

```js
const actions = Object.fromEntries(gltf.animations.map((c) => [c.name, mixer.clipAction(c)]));
let current = actions.Idle;
current.play();

function transitionTo(name, duration = 0.3) {
  const next = actions[name];
  if (!next || next === current) return;
  next.reset().play();                      // rewind and clear an old fade
  current.crossFadeTo(next, duration, false);
  current = next;
}
```

### 圧縮されたジオメトリとテクスチャ

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader, DRACO_GLTF_CONFIG } from 'three/addons/loaders/DRACOLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const loader = new GLTFLoader()
  .setDRACOLoader(new DRACOLoader().setDecoderPath(DRACO_GLTF_CONFIG)) // glTF-only WASM build (r185+)
  .setKTX2Loader(new KTX2Loader().detectSupport(renderer))             // needs the renderer
  .setMeshoptDecoder(MeshoptDecoder);
// Share this one loader for every model so decoders and workers are created once.
```

r185以前のリリース、またはホストがバンドルファイルを提供しない場合、インストールされた `three` の `examples/jsm/libs/draco/` と `libs/basis/` をコピーし、それらのフォルダを `setDecoderPath` / `setTranscoderPath` に渡す

### 名前付きパーツを検索

```js
const wheels = [];
gltf.scene.traverse((node) => {
  if (node.name.startsWith('Wheel')) wheels.push(node);
});
// In the loop: for (const w of wheels) w.rotation.x += dt * 4;
```

### モデルを小さくしてもコードが保持されるようにする

```bash
# Meshopt, WebP textures at most 1024 px; no flattening, named joins or instancing.
npx @gltf-transform/cli optimize in.glb out.glb \
  --compress meshopt --texture-compress webp --texture-size 1024 \
  --flatten false --join-named false --instance false
npx @gltf-transform/cli validate out.glb
```

`optimize` は階層を平坦化し、デフォルトでメッシュを結合（名前付きメッシュを含む）する。アニメーションがなければ、同じメッシュを使用する5つ以上のノード（同一コピーも含むが、まず重複を削除する）を1つの名前なし GPU インスタンスノード (`EXT_mesh_gpu_instancing`) に置き換える。これにより描画呼び出しを削減できるが、コードが `Wheel_FL` を検索またはドアノードをアニメーション化する場合、何も見つからない。コードがノードにアクセスするモデルについては、上記の3つのフラグを常に維持する。空のマーカーノード（ソケット、スポーンポイント）は、`--join false --prune false` を渡さない限り削除される。meshoptの量子化は、子を持つ名前付きノードのメッシュを新しい名前なしの子に移動するため、そのメッシュを子の中から検索する必要がある。出力には `setMeshoptDecoder` （パターン4）が必要

## 確認

1. **ファイルチェック**: `npx @gltf-transform/cli validate model.glb` ごとに新しいまたは変更されたファイルに対して；デバッグ前に報告されたエラーを修正する．
2. **ビルド**: `npm run build`（または`npx tsc --noEmit`）が通過する．
3. **実行時プローブ**: `scene` と ミキサーを `window` に公開 (`Object.assign(window, { scene, mixer })`). この式を Playwright の `page.evaluate` に文字列として渡し、ページ内で実行するようにし、Node では実行しない（`threejs-scene-setup` のスモークスクリプトがこれに該当）、またはユーザーにブラウザコンソールに貼り付けて `await` で実行させ、結果を報告する。

```js
(async () => {
  const before = window.mixer?.time ?? null;
  await new Promise((r) => setTimeout(r, 500));
  const meshes = [];
  window.scene.traverse((o) => { if (o.isMesh) meshes.push(o.name || o.type); });
  return { meshes: meshes.length, mixerAdvanced: before !== null && window.mixer.time > before };
})();
```

   非ゼロのメッシュ数と`mixerAdvanced: true`を期待し、スケールと向きをスクリーンショットで確認する。

## 注意事項

- **モデルが読み込まれるが何も表示されない**→  PBR光や環境のない素材(参照) `threejs-materials-lighting`)、またはスケールが100(1センチメートルの輸出)でオフになっている。 パターン1からバウディングボックスをログに記録してください。
- **`gltf`はコールバック外で定義されていない** → `load` は非同期である。`loadAsync` を使用するか、コールバック内で共有参照を割り当てる。
- **アニメーションが動かない** → `mixer.update` はフレームごとに呼び出されず、ミリ秒単位で与えられる、または `play()` が呼び出されていない。
- **`draco_*`または`basis_*`ファイルの404エラー、またはデコードエラー** → デコーダーファイルが提供されていない、または別のthree.jsリリースからのものである。インストールされた`three`からのコピーを提供し、ローダーにそれらを指す。
- **`No DRACOLoader instance provided`**、**`setKTX2Loader must be called before loading   KTX2 textures`** または **`setMeshoptDecoder must be called before loading compressed files`** → ファイルが `KHR_draco_mesh_compression`、`KHR_texture_basisu` または meshopt の圧縮を使用している；デコーダー（パターン 4）をアタッチする。
- **`.hasFeature() called before the backend is initialized`** → `KTX2Loader.detectSupport` が `WebGPURenderer` が `await renderer.init()` が終了する前に実行された。
- **同じモデルを2回追加すると移動する** → `Object3D` は1つの親を持つ。それをクローンし、スキンメッシュ用に `SkeletonUtils.clone` を使用する（参照を参照）。
- **クローンは一緒にアニメーションする、または1つだけが動く** → 通常の`.clone()`は骨格を共有しており、それぞれのクローンに対して`SkeletonUtils.clone`と別々のミキサーを使用する.
- **名前付き部分は`gltf-transform optimize`後に消える** → デフォルトのフラット化、結合およびインスタンスステップがそれらを統合した。`--flatten false --join-named false --instance false` を再実行する。
- **事前計算されたオフセットが実行時制御と対立** → エクスポート時に子ノードにスケールや回転を焼き入れ可能。名前とローカル変換をまず出力し、新たに作成した`Object3D`の下にパーツを再親子化することで、クリーンなピボットを得る、または適用済み変換を含む再エクスポートを依頼する.

## 参考資料

- [`references/loaders-and-animation.md`](references/loaders-and-animation.md) を読み込むことで、複数のローダーにわたる `LoadingManager` プログレスバー、多数のアニメーション敵をスポーンし、`SkeletonUtils.clone` および `AnimationAction` がループおよびブレンドされ、詳細のデコーダーのホストノート、アーティスト向けのエクスポーターチェックリストが提供される。

## 関連 Skills

- `threejs-scene-setup`: レンダラ、カメラ、ループ
- `threejs-materials-lighting`：照明と環境によりPBRモデルが正しく見えるようになる。
- `create-game-assets`：3D資産自体の概要、調達、確認を行う。
- `fps-shooter`：このようなスキルを基盤とする3Dジャンル。

## バージョンに関する注意

最終確認日：2026-11-30、r187（npm `three@0.187.0`、2026-10-30公開）および`@gltf-transform/cli` 4.5.1の3つに対して。

- r185：`DRACOLoader`および`KTX2Loader`はバンドルされたデコーダーフォルダにデフォルト；`DRACO_GLTF_CONFIG`が追加され、`DRACOLoader.setDecoderConfig()`が非推奨（r194で削除予定）。r183：`KHR_meshopt_compression`が`EXT_meshopt_compression`の次にサポートされた。r181：`KTX2Loader.detectSupportAsync()`が非推奨になった。
- gltf-transform 4. 5.1 `optimize`のデフォルト値：`--compress meshopt`、`--flatten true`、`--join true`、`--join-named true`、`--instance true`（`--instance-min 5`）、`--simplify true`、`--texture-compress auto`、`--texture-size 2048`。`--texture-compress ktx2`は`ktx`コマンド（KTX-Software 4.4.0以降）が必要であり、`PATH`上で実行される。
- 出典: [r187 リリースノート](https://github.com/mrdoob/three.js/releases/tag/r187), [r187 DRACOLoader.js](https://github.com/mrdoob/three.js/blob/r187/examples/jsm/loaders/DRACOLoader.js), [r187 GLTFLoader.js](https://github.com/mrdoob/three.js/blob/r187/examples/jsm/loaders/GLTFLoader.js), [glTF 変換 CLI](https://gltf-transform.dev/cli), `npx @gltf-transform/cli optimize --help`.
