<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# three.js シーンの設定

three.js が必要なベースを構築する：モジュールのロード、シーン、カメラ、レンダラー、1回のレンダリングループ、サイズ変更時の処理、および解像度予算。パターンは **r187** をターゲットとしている。まずインストールされた `three` バージョンを読むこと。アドオン、デフォルト設定、および非推奨機能は毎回リリースで移動する。

## 使いどころ

- three.js シーンの起動、黒いまたは空白のキャンバスの修正、キャンバスのレスポンシブ化、ループの設定、`OrbitControls` の追加、または `WebGLRenderer` と `WebGPURenderer` の選択。
- `package.json` は `three` に依存する、またはコードが `import * as THREE from 'three'` を実行する。
- モデルやアニメーション (`threejs-gltf-loading`), 表面の見た目、照明と陰影 (`threejs-materials-lighting`), または React Three Fiber (`@react-three/fiber`) コンポーネントに対しては適用されない。これらのコンポーネントの `<Canvas>` がレンダラーとループを所有しているため。2D では `pixijs-rendering` または Phaser を使用。

## 作業手順

1. **`three` を `package.json` またはインポートマップから読み込む** 既存のプロジェクトは、ユーザーがアップグレードを要求するまでリリースを維持する.
2. **`three` と `three/addons/` を解決する** はバンドラーまたはインポートマップを使用し、アドオンは `three/addons/...` 以下に存在する.
3. **シーン、カメラ、レンダラーを作成** において、カメラを原点から後方に移動し、ピクセル比を上限値に設定（パターン2）.
4. **パイプラインを未照明メッシュで検証** (`MeshNormalMaterial`). その時点で、ライトされたマテリアルに切り替え、ライトを追加する.
5. **すべてを `renderer.setAnimationLoop` から駆動する** は `Timer` とdeltaを制限し、ゲーム状態をシンプルなオブジェクトとして保持し、各フレームでメッシュにコピーする。メッシュはその時点でビューとして扱われ、状態はGPUなしで保存およびテストできる。
6. **リサイズの処理** (アスペクト比、投影行列、レンダラーサイズ) および開発中に`OrbitControls`を追加する。
7. **確認**と[確認](#verify)の組み合わせ

## パターン

### 1. マップをインポート（バンドラーは不要）

```html
<canvas id="c"></canvas>
<script type="importmap">
{
  "imports": {
    "three": "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.module.js",
    "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.187.0/examples/jsm/"
  }
}
</script>
<script type="module" src="./main.js"></script>
```

Vite または webpack では、`npm i three` と同じインポートがマップなしで解決される

### 2. シーン、カメラ、レンダラー

```js
import * as THREE from 'three';

const canvas = document.querySelector('#c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5)); // starting budget; profile on target hardware
renderer.setSize(window.innerWidth, window.innerHeight);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x101018);

const camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.1, 100);
camera.position.set(3, 2, 5);
camera.lookAt(0, 0, 0);

const cube = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshNormalMaterial());
scene.add(cube);

Object.assign(window, { renderer, scene }); // for the smoke check and console debugging
```

### 3. タイマーを使用したレンダーループ

```js
const timer = new THREE.Timer();        // replaces the deprecated THREE.Clock (r183+)
timer.connect(document);                // optional: no huge delta after a hidden tab

renderer.setAnimationLoop(() => {
  timer.update();                      // use performance.now(), like visibility reset
  const dt = Math.min(Math.max(timer.getDelta(), 0), 0.1); // seconds; bound stalls and negative deltas
  cube.rotation.x += dt;                // frame-rate independent
  cube.rotation.y += dt * 0.7;
  renderer.render(scene, camera);
});
// renderer.setAnimationLoop(null); // stop the loop
// timer.dispose();                 // remove visibility listener when tearing down
```

タイマーが接続されたとき、`update()` を引数なしで呼び出し。可視性がリセットされるサンプル `performance.now()` のため、ループのタイムスタンプを渡すと隠れたタブが戻った直後に負のデルタが発生する。クランプは固定ステップ積分器を保護し、0.1秒の上限値は停止後に意図的に時間の減少をもたらすため、ゲームのキャッチアップポリシーに合わせて調整する

### 4. サイズ変更

```js
window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();      // required after changing aspect
  renderer.setSize(window.innerWidth, window.innerHeight);
});
```

### 5. OrbitControls

```js
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
// In the loop, before render: controls.update(); (required every frame with damping)
```

### 6. WebGPURenderer、必要に応じてのみ

立ち上がらい  `WebGLRenderer`デフォルトでは。 プロジェクトが必要なときに切り替えてください  TSLノード材料またはコンピュートシェーダー;  `WebGPURenderer`再び戻って、  WebGL2 バックエンド 場所  WebGPU行方不明です。

```js
// Official WebGPU examples map both "three" and "three/webgpu" to
// build/three.webgpu.js, plus "three/tsl" to build/three.tsl.js.
import * as THREE from 'three/webgpu';

const renderer = new THREE.WebGPURenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5)); // starting budget; profile on target hardware
renderer.setSize(window.innerWidth, window.innerHeight);
document.body.appendChild(renderer.domElement);
await renderer.init();                  // required before direct render()/compute()

renderer.setAnimationLoop(() => renderer.render(scene, camera));
```

シーン、カメラ、ほとんどのアドオンおよび組み込みの `Mesh*Material` は継承されるが、`MeshDepthMaterial` および `MeshDistanceMaterial` は除かれる。カスタム GLSL (`ShaderMaterial`, `RawShaderMaterial`, `onBeforeCompile`) および `EffectComposer` パスは：TSL および `RenderPipeline`（r183以前の `PostProcessing`）に移行するか、あるいは `WebGLRenderer` を保持する

## 確認

1. `npm run build`（または `npx tsc --noEmit` で `@types/three` が `three` のバージョンと一致する場合）の通過
2. ヘッドレスブラウザでスモークテストを行う。開発サーバーが実行されており、`window.renderer` が公開されている（パターン2）場合、`node smoke.mjs <url>` を `npm i -D playwright` および `npx playwright install chromium` の後に実行する。ブラウザ自動化がない場合は、ユーザーにページを開くように指示し、コンソール出力とキューブが可視で回転しているかを報告する

```js
// smoke.mjs: fails on page errors; checks that frames are drawn and survive a context loss.
import { chromium } from 'playwright';

const browser = await chromium.launch();
const page = await browser.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
await page.goto(process.argv[2]);
await page.waitForFunction(() => window.renderer?.info.render.calls > 0, null, { timeout: 15000 });
const state = await page.evaluate(() => ({
  drawCalls: window.renderer.info.render.calls,
  triangles: window.renderer.info.render.triangles,
  geometries: window.renderer.info.memory.geometries,
  canvas: [window.renderer.domElement.width, window.renderer.domElement.height],
}));
await page.screenshot({ path: 'smoke.png' });
await page.evaluate(async () => {           // WebGLRenderer only: lose and restore the context
  if (!window.renderer.forceContextLoss) return;
  window.renderer.forceContextLoss();
  await new Promise((r) => setTimeout(r, 200));
  window.renderer.forceContextRestore();
  await new Promise((r) => setTimeout(r, 500));
});
await page.screenshot({ path: 'smoke-restored.png' });
await browser.close();
console.log(JSON.stringify({ ...state, errors }, null, 2));
process.exit(errors.length ? 1 : 0);
```

`drawCalls` が 0 を超えること、キャンバスサイズが 0×0 でないこと、かつエラーがないことを期待する。両方のスクリーンショットを開くこと。2番目のスクリーンショットにはシーンが表示されているべきであり、それ以外のものが GPU オブジェクトを保持している可能性がある。

## 注意事項

- **`Failed to resolve module specifier "three"`** → インポートマップまたはバンドラーの使用なし。`"three"` および `"three/addons/"` をマップし、アドオンのエントリは必ず `/` で終わる。
- **黒いキャンバス、エラーなし** → カメラがオブジェクトの内部または後方にある、または明るいマテリアルが照明を持たない場合。カメラを後ろに移動し、`MeshNormalMaterial`でテストする。
- **サイズ変更後の引き伸ばし表示** → レンダラがリサイズされたが、`camera.aspect`および`updateProjectionMatrix()`が更新されていない。
- **HiDPI またはスマートフォンでの動作が遅いまたは熱い** → 2のピクセル比は1のピクセル比の4倍のピクセルを描くため、2×スクリーンでは2の上限は効果がない。1.25から1.5の範囲からスタートし、解像度設定を提供する。アダプティブ解像度は参照に記載されている。
- **タブが戻った後にシミュレーションがフリーズ** → r186およびr18及びr187において、`timer.update(time)`に渡されたループタイムスタンプが可視性リセットの前に通過し、負のデルタを生じる可能性がある。`update()`に引数なしで呼び出し、パターン3の通りにclampする。
- **`THREE.Clock: This module has been deprecated`** → r183 以降、`THREE.Timer` を使用する。
- **古いチュートリアルでは `<script src="three.min.js">` または `examples/js/...` を使っている** → `examples/js`はr148で削除され、`build/three.min.js`はr161で削除された。モジュールとインポートマップを使用する。
- **OrbitControls が死んでいるように感じる** → `enableDamping`がオンの状態で、`controls.update()`は毎フレーム実行される必要がある。
- **GPU のリセットや多数のタブを開いた後、キャンバスが黒くなる** → WebGLコンテキストが失われた。`WebGLRenderer`は`webglcontextlost`を処理し、復元時に自身の状態を再構築するが、原始GLオブジェクトを保持するコードや、失われた状態でループをスキップするコードは回復しない。`forceContextLoss()` / `forceContextRestore()`を用いてテストする。
- **`.render() called before the backend is initialized`**(WebGPURenderer→  `await   renderer.init()`直接の前に `render()`/`compute()`または、レンダリングのみから `setAnimationLoop`最初に初期化される。
- **`Material "ShaderMaterial" is not compatible` または `onBeforeCompile` が無視される** (WebGPURenderer) → そのノードマテリアルのみを描画する。効果をTSLに移行するか、`WebGLRenderer`に残す。

## 参考資料

- 座標の規約、`Group` を使用した親子関係、2.5D における `OrthographicCamera` の使用、レベル間でのジオメトリ、マテリアル、テクスチャの破棄、ループの終了、レンダリングをオンデマンドで実行、および適応解像度について、[`references/scene-graph.md`](references/scene-graph.md) を参照する。

## 関連 Skills

- `threejs-materials-lighting`：ライト、シャドウ、PBR および環境マップ。
- `threejs-gltf-loading`：モデルのロードとそのアニメーションの再生。
- `camera-systems`：フォロー、オービット、第一人称カメラの設計。
- `fps-shooter`：このようなスキルを基盤とする3Dジャンル。

## バージョンに関する注意

最終確認日：2026-11-30。r187 の3つのバージョン（npm `three@0.187.0`、2026-10-30 に公開された `@types/three@0.187.0`）に対して。

- `Timer.update()` は r186 と r187 の間で変更されていないため、負の差分ノートは保持されている。
- r187 の WebGPU 例では、`three` と `three/webgpu` がまだ `build/three.webgpu.js` にマッピングされている。
- 出典: [r187 リリースノート](https://github.com/mrdoob/three.js/releases/tag/r187), [移行ガイド](https://github.com/mrdoob/three.js/wiki/Migration-Guide), [r187 Timer.js](https://github.com/mrdoob/three.js/blob/r187/src/core/Timer.js), [r187 レスポンシブレンダリングマニュアル](https://github.com/mrdoob/three.js/blob/r187/manual/pages/responsive.html), [WebGLRenderer.js コンテキストの処理](https://github.com/mrdoob/three.js/blob/r187/src/renderers/WebGLRenderer.js).
