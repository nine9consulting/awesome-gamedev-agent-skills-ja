<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# PixiJS 8によるゲームのレンダリング

PixiJSの**8.23**ゲームレンダラーを構築し、async`Application`、資産ロードによる`Assets`、`Container`シーングラフ、タイッカーループ、ポインターイベント、レンダーファンクションを構成します。PixiJSが描画を行います。シーン、物理、入力マッピングは存在しません。これらの機能を内蔵で提供したい場合は、通常はPhaserが適しています。PixiJSでは、ループ、スクリーンマネージャー、衝突判定を自ら実装します。

## 使いどころ

- PixiJS v8ゲームの開始またはプレイ可能な状態の設定、キャンバスが空白になる問題の修正、ディスプレイリストの構造化、テクスチャおよびスプライトシートの読み込み、tickerによるアニメーション、またはポインタ入力の処理
- `package.json` は `pixi.js` 8.x および `'pixi.js'` からのコードインポートに依存する
- ダッシュボード、チャート、またはその他の非ゲームUIには適用せず、Phaser プロジェクト（`phaser-core`）または3D（`threejs-scene-setup`）に限る。PixiJS v7 コード（`new Application({...})`、`Loader`、`beginFill`）はまず移行が必要；「注意点」リストにリネームが記載されている

## 作業手順

1. **インストール済みバージョンを確認** v8では起動、ロード、グラフィックスおよびイベントの処理が変更されたため、v7のメモリからの応答はここでは破綻する．
2. **作成後、`await app.init({...})` を実行する** v8のコンストラクタはオプションを受け取りません。ページに`app.canvas`を追加してください。
3. **ビルド前にロード** `await Assets.load(...)`または各スクリーンごとのマニフェストバンドル；返された`Texture`は`Sprite`が受け取るものである．
4. **表示リストを `Container` から構築する**、1レイヤーずつ（ワールド、エフェクト、HUD）。子のトランスフォームは親に対して相対的であり、後続の子は上に描画されます。
5. **1つのタイッカー呼び出しでゲームロジックを実行**スケールで拡大  `ticker.deltaMS / 1000`(秒)または  `ticker.deltaTime`(1 ドルあたり ≈1  60 Hzフレーム)。 コールバックコールは、ルールをプレーンモジュールに保存してください。
6. **各オブジェクトごとに入力を有効にする** で `eventMode = 'static'`、その後 `on('pointerdown', ...)`.
7. **画面変更時にクリーンアップを行う**: `destroy()` が削除され、`Assets.unload()` が次の画面で実行される必要はない。
8. **確認**と[確認](#verify)の組み合わせ

## パターン

### 1. 非同期起動

```js
import { Application, Assets, Sprite } from 'pixi.js';

const app = new Application();
await app.init({
  background: '#1099bb',
  resizeTo: window,
  antialias: true,
  // preference: 'webgpu', // a hint; default order is webgl, webgpu, canvas
});
document.body.appendChild(app.canvas);
Object.assign(window, { app }); // for the smoke check and console debugging (TS-safe)

const texture = await Assets.load('assets/bunny.png');
const bunny = new Sprite(texture);
bunny.anchor.set(0.5);
bunny.position.set(app.screen.width / 2, app.screen.height / 2);
app.stage.addChild(bunny);
```

### 2. レイヤーをコンテナとして扱う

```js
import { Container } from 'pixi.js';

const world = new Container();       // camera: move or scale this, not every sprite
const hud = new Container();         // added last, so it draws over the world
app.stage.addChild(world, hud);

world.position.set(-camera.x, -camera.y);
world.scale.set(2);
```

### 3. テicker に1つのゲームループを設定

```js
app.ticker.add((ticker) => {
  const dt = ticker.deltaMS / 1000;  // seconds since the last frame
  stepGame(state, input, dt);        // rules live in a plain module
  bunny.rotation += 1.5 * dt;
});
```

### 4. ポインター入力とドラッグ

```js
bunny.eventMode = 'static';          // the v8 default 'passive' ignores the object itself
bunny.cursor = 'pointer';
bunny.on('pointerdown', () => { dragging = true; });
bunny.on('pointerup', () => { dragging = false; });
bunny.on('pointerupoutside', () => { dragging = false; });
// pointermove fires only over the object in v8; globalpointermove fires on every move.
bunny.on('globalpointermove', (event) => {
  if (dragging) bunny.position.copyFrom(event.global);
});
```

### 5. スクリーンのアセットを名前で読み込む

```js
// addBundle works at any time; Assets.init({ manifest }) only works before the first load.
Assets.addBundle('level-1', [
  { alias: 'hero', src: 'assets/hero.png' },
  { alias: 'atlas', src: 'assets/characters.json' }, // TexturePacker JSON
]);
Assets.addBundle('level-2', [{ alias: 'boss', src: 'assets/boss.png' }]);

const level = await Assets.loadBundle('level-1');
const hero = new Sprite(level.hero);
Assets.backgroundLoadBundle('level-2'); // warm the next screen while this one plays
```

### 6. 大きな静的レイヤー用のレンダリンググループ

```js
const background = new Container({ isRenderGroup: true });
app.stage.addChildAt(background, 0);
// Hundreds of static tiles go in here. Moving `background` stays cheap;
// adding and removing children every frame cancels the benefit.
```

## 確認

1. `npm run build` (または `npx tsc --noEmit`) が通過する
2. ヘッドレスブラウザでスモークテストを行う。開発サーバーが実行されており、`window.app` が公開されている（パターン1）場合、`node smoke.mjs <url>` を `npm i -D playwright` および `npx playwright install chromium` の後に実行する。ブラウザ自動化がなければ、ユーザーにページを開いてもらい、コンソール出力と描画内容を報告してもらう

```js
// smoke.mjs: fails on page errors; prints the backend and the display list size.
import { chromium } from 'playwright';

const browser = await chromium.launch();
const page = await browser.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
await page.goto(process.argv[2]);
await page.waitForFunction(() => window.app?.renderer, null, { timeout: 15000 });
await page.waitForTimeout(1000); // let the first assets load
const state = await page.evaluate(() => ({
  backend: window.app.renderer.name,           // 'webgl', 'webgpu' or 'canvas'
  stageChildren: window.app.stage.children.length,
  tickerRunning: window.app.ticker.started,
  canvasSize: [window.app.canvas.width, window.app.canvas.height],
}));
await page.screenshot({ path: 'smoke.png' });
await browser.close();
console.log(JSON.stringify({ ...state, errors }, null, 2));
process.exit(errors.length ? 1 : 0);
```

バックエンド名、ゼロでない子要素数、`tickerRunning: true`、キャンバスサイズが 0×0 でない、かつエラーがないことを期待する。`smoke.png` を開く：正しく構築された表示リストであっても、テクスチャが欠落している場合でも、空白スプライトが表示される

## 注意事項

- **キャンバスが空白、または `TypeError` が `canvas` または `screen` を読み取っている** → `init()`がawaitされていない、またはオプションがコンストラクタに渡された。`app.stage`は同時に存在するが、`app.renderer`は`undefined`まで`init()`が解決するまで存在しない。
- **タイマー呼び出し関数がアニメーションを実行しない (`NaN`)** → コールバックの引数は`Ticker`であり、デルタ数ではありません。その`ticker.deltaTime`または`ticker.deltaMS`を読み取ってください。
- **フレームレートに応じて速度が変化する** → 移動がdeltaでスケーリングされていない。`deltaTime`はスケーリング係数（≈1 が 60 Hz で成立）であり、ミリ秒ではない。
- **クリックは何もしない** → `eventMode` はまだ `'passive'` である。`'static'` を使用するか、`'dynamic'` を使用してカーソルが静止している場合のオブジェクトに適用する。
- **ドラッグはオブジェクトの端までに停止する** → v8ではオブジェクトにのみ`pointermove`が発火する。`globalpointermove`を使用する。
- **`AssetManager already initialized` の警告後、`loadBundle` が `undefined` を返す** → `Assets.init({ manifest })`が`Assets.load`の後に実行されたため、マニフェストが無視された。まずロード前に`init`を1回呼び出してください、または`Assets.addBundle`でバンドルを登録してください。
- **`Texture.from(url)` が空白テクスチャを生成する** → v8では`Assets`キャッシュのみを読み取ります。`await Assets.load(url)`を最初に読み込み、返されたテクスチャを使用してください。
- **`addChild` が `Sprite`、`Graphics` または `Text` において非推奨警告をログ出力** → v8では`Container`のみが子を保持すべきです。スプライトとその子を`Container`に並べて配置してください。
- **右クリックでゲーム上のブラウザメニューを開く** → オブジェクトで`contextmenu`を監視し、`event.preventDefault()`(PixiJS 8.22+)を呼び出す。`rightdown`をキャンセルしてもメニューは停止しない。8.xの古いバージョンでは、`app.canvas`にネイティブ`contextmenu`リスナーを追加する。
- **ピクセルアートがぼやけたり、揺れたりする** → 読み込み前に `TextureStyle.defaultOptions.scaleMode =   'nearest'` を設定（または `texture.source.scaleMode = 'nearest'` ごとにテクスチャに設定）し、`roundPixels: true` を `init()` に渡す。
- **WebGPU に限定されたコードは一部のマシンで失敗** → `preference`はヒントであり、PixiJSがフォールバックします。バックエンド固有の機能を使用する前に`app.renderer.name`を分岐してください。
- **メモリはレベルごとに増加する** → `removeChild`はGPUにおいて何の解放も行わない。`destroy()`が削除されたオブジェクトと、`Assets.unload()`が次の画面で使用されないアセットは、次の画面で使用されない。
- **同じタブでアプリを再作成した後、テクスチャがちらつくまたは破損する** → 旧のものを`app.destroy({ removeView: true, releaseGlobalResources: true })`で破壊する。
- **v7コードの移植**→ `Loader`/ `loader.add`になった `Assets.load`;  `new Application({...})`空のコンストラクタプラスになりました `await app.init({...})`; `beginFill()`/ `endFill()`形が最優先になった `.rect(...).fill(...)`;  `app.view`になった `app.canvas`;  `interactive = true`になった `eventMode = 'static'`;  `buttonMode`になった `cursor = 'pointer'`;  `cacheAsBitmap`になった `cacheAsTexture()`. 昔の人  `app.view`およびコンストラクタオプションは、依然として非推奨警告で機能する。  `interactive = true`依然として無言の別名です `eventMode = 'static'`ですが、より好ましいです `eventMode`.

## 参考資料

- スプライトシートやアニメーション、背景のロード・アンロード、`Graphics`、`Text`および`BitmapText`、`TilingSprite`、`ParticleContainer`、フィルタ、またはシャットダウンおよびコンテキストの喪失に関する処理を行う場合、[`references/assets-and-display.md`](references/assets-and-display.md)を参照してください。

## 関連 Skills

- `phaser-core`：2Dゲームフレームワークとしてシーン、物理、入力に対応
- `create-game-assets`：スプライトおよびアタスの作成とパッキング PixiJS のロード
- `game-ui-ux`：HUD およびメニューレイアウト規則の `hud` レイヤー適用
- `prototype-fast`：プレイ可能なスライスをグレーアンダーバックス

## バージョンに関する注意

最終確認日：2026-11-30、pixi.js 8.23.0（npm `latest`、2026--11-11リリース）

- 8.22 で federated `contextmenu` イベントが追加
- 8.23 では、ポインター下のオブジェクトのインタラクティブな祖先（例：インタラクティブ `app.stage`）に、1回の移動ごとに `globalpointermove`、`globalmousemove`、`globaltouchmove` を送信するようになり、呼び出し回数をカウントまたは移動量を合計するコードは、元の半分の回数しか見られない
- レンダラ順序 `["webgl", "webgpu", "canvas"]`、コンストラクタオプションの非推奨警告 `app.view` および葉 `addChild`、キャッシュのみ `Texture.from` が 8.23.0 ビルドで確認
- PixiJSのクイックスタートでは、Vite 6.0.6以前のバージョンではブートコードにトップレベル`await`が存在すると失敗するとしており、その場合、ブートコードをasync関数で囲む必要があります。現在のViteは8.xです。
- 出典: [v8.23.0リリースノート](https://github.com/pixijs/pixijs/releases/tag/v8.23.0), [v8.22.0リリースノート](https://github.com/pixijs/pixijs/releases/tag/v8.22.0), [PixiJS v8移行ガイド](https://pixijs.com/8.x/guides/migrations/v8), [クイックスタート](https://pixijs.com/8.x/guides/getting-started/quick-start), `npm view pixi.js dist-tags`.
