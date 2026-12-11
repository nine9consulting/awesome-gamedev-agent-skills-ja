<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# three.js glTF: ローダー、圧縮、アニメーションの詳細 (r187)

glTF スキルの奥深さ：デコーダーの組み合わせ、非同期ロードと進行状況、スキンメッシュの複製、エクスポートの清掃。過去のリリースとの違いは注釈で示されている

コンテンツ：

- 圧縮：DRACO、Meshopt、KTX2（デコーダーファイルのホスト、バージョンの一致）
- プログレスバー付きの非同期読み込み
- モデルを複数回再利用 (`SkeletonUtils.clone`, `InstancedMesh`)
- AnimationMixer の詳細
- エクスポートの清掃（Blender → glTF）

## 圧縮: DRACO, Meshopt, KTX2

生産用 glTF パイプラインでは、幾何学データ (DRACO または Meshopt) およびテクスチャ (KTX2/Basis) を圧縮します。ローダーの設定は `SKILL.md` のパターン4です。以下のノートはホスティングとバージョンマッチングについて述べています。

- デフォルトファイルが404（一部のバンドラー/ホスティング設定では提供されない）場合、インストール済みの `three` から `examples/jsm/libs/draco/` および `examples/jsm/libs/basis/` を静的アセットにコピーし、`draco.setDecoderPath('/decoders/draco/')` および `ktx2.setTranscoderPath('/decoders/basis/')` を呼び出します。ピン留めされた CDN フォルダ（例: `https://cdn.jsdelivr.net/npm/three@0.187.0/examples/jsm/libs/basis/`）も可能です。r185以前のリリースでは、こうしたパスのいずれかが必要です。
- インストール済みの `three` リリースからデコーダー/トランスコーダーファイルを提供してください。古いリリースからのコピーは読み込み時に失敗する可能性があります。
- `ktx2.detectSupport(renderer)`まずレンダーの存在を要求します。 と `WebGPURenderer`,  `await renderer.init()`それを呼び出す前に( `detectSupportAsync()`r181 以降、非推奨です。
- `DRACOLoader.setDecoderConfig()` は r185 以降で非推奨となり、ローダーは WASM または JS 自体を選択します。
- 圧縮はダウンロードサイズを縮小しますが、CPU/Worker のデコード時間の追加をもたらします。両方を測定してください。

## プログレスバー付きの非同期読み込み

```js
import { LoadingManager } from 'three';

const manager = new LoadingManager();
manager.onProgress = (url, loaded, total) => {
  setBarWidth(`${(loaded / total) * 100}%`);
};
manager.onLoad = () => hideLoadingScreen();

const loader = new GLTFLoader(manager);

// Promise form — clean with async/await and Promise.all for many assets.
const [hero, level] = await Promise.all([
  loader.loadAsync('assets/hero.glb'),
  loader.loadAsync('assets/level.glb'),
]);
scene.add(hero.scene, level.scene);
```

`LoadingManager` は複数の共有ローダーの進行状況を統合するため、1つの進行バーがモデル、テクスチャ、および音声をカバーできます。

## モデルを繰り返し使用する

同じ `gltf.scene` をシーンに2回追加しても複製されません — 代わりに移動されます。アニメーションキャラクターの複数インスタンスを配置する場合、`SkeletonUtils` を使用してクローンすることで、スキンメッシュとそのスケルトンが正しく複製されます（単純な `.clone()` ではスケルトンが複製されません）。

```js
import * as THREE from 'three';
import { clone as skeletonClone } from 'three/addons/utils/SkeletonUtils.js';

const enemy = await loader.loadAsync('assets/enemy.glb');
const mixers = [];
for (let i = 0; i < 10; i++) {
  const instance = skeletonClone(enemy.scene);
  instance.position.x = i * 2;
  scene.add(instance);
  const mixer = new THREE.AnimationMixer(instance);   // each clone needs its own mixer
  mixer.clipAction(enemy.animations[0]).play();       // clips can be shared
  mixers.push(mixer);
}
// In the loop: for (const m of mixers) m.update(dt);
```

静的（スキンなし）メッシュの場合、数千のコピーに `InstancedMesh` を好むべきです — 1回の呼び出しで描画されます。

## AnimationMixer の詳細

- 1つの`AnimationMixer`ごとにアニメーションルートオブジェクトを作成；そのマキサー(`mixer.clipAction(clip)`)からそれぞれ`AnimationAction`を作成する。
- `action.play()`が開始を担当；`action.stop()`／`action.reset()`はそれをリワードする。
- ループ：`action.setLoop(THREE.LoopRepeat)`（デフォルト）または`THREE.LoopOnce`と`action.clampWhenFinished = true`で最終ポーズを保持する。
- `action.timeScale`がクリップの速度を調整；`action.weight`は2つの再生中のクリップ(e.g)をブレンド（歩行↔走行を速度で制御）。
- `from.crossFadeTo(to, duration, warp)`または`to.crossFadeFrom(from, duration, warp)`でブレンド遷移を行う。
- 完了を監視：`mixer.addEventListener('finished', (e) => {...})`。

リアルタイムに進めるように常に進める：ループ内で`timer.update()`を呼び出し、その後`mixer.update(timer.getDelta())`を呼び出す（`THREE.Timer`；`Clock`はr183以降で非推奨）。

## エクスポートの清掃（Blender → glTF）

ほとんどの「モデルの見た目が間違っている」問題は、作成時の問題であり、ローダーのバグではない。

- **変換を適用**をエクスポートする前に（オブジェクト→適用→すべての変換）実行し、ノードが識別位置/回転/スケールを持つようにする。そうでなければ、焼き付けされたオフセットが実行時制御と競合する。
- **一つのクリーンなルートを設定**において、単一のルート`Object3D`を持つようにし、そのルートに変換を適用せず、意味のある子ノード名を設定する。これにより、部分をシーンに再親子化できるようになる。
- **メートル単位での作者情報**において、現実世界のスケールを維持する。親ノードのスケーリングを避ける。
- **ノードとクリップの名前を付ける** — 名前で検索する（`getObjectByName`、`AnimationClip.findByName`）。
- ウェブ向けでは`.glb`（1つのバイナリファイル）を好む；これは幾何学、テクスチャ、アニメーションを1つのリクエストにバンドルする。
