<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Phaser 4コア

Phaser ゲームの基礎となる：1つの `Phaser.Game`、1画面1シーン、シーンごとにアセットをグローバルキャッシュにロードし、ゲームルールと描画されるシーンを明確に分離する。新規プロジェクトは**Phaser 4.2**をターゲットとする。Phaser 3.90にピン留めされたプロジェクトは、ユーザーがマイグレーションを要求するまで3.xに留まる

## 使いどころ

- Phaser ゲームの開始、シーンの構成、アセットの読み込み、カメラの接続、シーン間でのデータのやり取り、またはPhaser 3のコードをPhaser 4に移植する
- このプロジェクトには `phaser` が `package.json`、`import Phaser from 'phaser'`、または `Phaser.Scene` を継承するクラスが含まれています。
- ボディ、コライダー、移動 (`phaser-arcade-physics`), Matter.js 物理、またはエンジンに依存しないメニューおよび HUD デザイン (`game-ui-ux`; そのスキルの隣にロードしてください。UI の作業に使用します。)

## 作業手順

1. **インストール済みのメインバージョンを読みましょう。**チェック  `package.json`そしてロックファイル。  Phaser3および4はシーンモデルを共有しているが、レンダーは共有していないため、v4ではv3のスニペットが動作し、依然として誤って見える可能性がある。
2. **シーンにルールを含めないでください。** を使って状態とルール（スコア、ターン数、インベントリ、AI）を、Phaser のインポートなしのシンプルなモジュールに配置します。シーンはその状態を読み取り、描画し、入力アクションを送ります。そのルールは `node --test` でブラウザなしで実行され、再起動は新しい状態に置き換えるだけです。
3. **1つのゲームを設定ファイルから作成** と `type: Phaser.AUTO`、サイズ、`scale` モード、および `scene` 配列。配列内の最初のシーン（および `active: true` を持つシーン）は起動時に開始されます。
4. **1つのスクリーンごとに1つの `Scene` のサブクラス** にユニークなキーを持つ．`init()`で実行状態をリセットし、`preload()`にアセットをキュー、`create()`でオブジェクトを構築し、`update(time, delta)`でステップを進める．
5. **画面間の移動には適切な動詞を使用** (`start`, `launch`, `run`, `switch`, `sleep`; パターン4を参照) は、`this.registry` またはシーンの `events` を通じてデータを共有します。
6. **UI がどこに存在するかを選択してください。** スコアまたはヘルス表示は並列HUDシーンに適合する．テキストが多いメニューおよび設定は、キャンバス上でのHTML（`this.add.dom`またはシンプルなオーバーレイ）の方が効果的である．
7. **確認** ビルドおよびヘッドレススモークチェックにおいて[確認](#verify)

## パターン

### 1. ゲーム設定と起動

```js
// main.js: one Game owns the renderer, loop, cache and Scene Manager.
import Phaser from 'phaser';
import BootScene from './scenes/BootScene.js';
import PlayScene from './scenes/PlayScene.js';
import HudScene from './scenes/HudScene.js';

const config = {
  type: Phaser.AUTO,               // WebGL, Canvas only as a fallback
  parent: 'game',                  // id of the element that holds the canvas
  width: 800,
  height: 600,
  backgroundColor: '#1d1d28',
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
  dom: { createContainer: true },  // only if you use this.add.dom(); needs `parent`
  scene: [BootScene, PlayScene, HudScene], // later in the list = drawn on top
};

const game = new Phaser.Game(config);
Object.assign(window, { game }); // for the smoke check and console debugging (TS-safe)
```

### 2. 完全なライフサイクルを持つシーン

```js
// scenes/PlayScene.js
import Phaser from 'phaser';
import { createRun, stepRun } from '../rules/run.js'; // plain module, no Phaser import

export default class PlayScene extends Phaser.Scene {
  constructor() {
    super('play');
  }

  init(data) {
    this.run = createRun({ level: data.level ?? 1 }); // runs on every (re)start
  }

  preload() {
    this.load.image('player', 'assets/player.png');
    this.load.spritesheet('coin', 'assets/coin.png', { frameWidth: 16, frameHeight: 16 });
  }

  create() {
    this.player = this.add.sprite(400, 300, 'player');
    this.cursors = this.input.keyboard.createCursorKeys();
    if (!this.scene.isActive('hud')) this.scene.launch('hud');
  }

  update(time, delta) {
    const dir = (this.cursors.right.isDown ? 1 : 0) - (this.cursors.left.isDown ? 1 : 0);
    stepRun(this.run, { dir }, delta / 1000); // delta is milliseconds
    this.player.x = this.run.playerX;
    // set() emits changedata-score even when the value is unchanged
    if (this.registry.get('score') !== this.run.score) this.registry.set('score', this.run.score);
  }
}
```

### 3. 画面間のデータとイベント

```js
// HUD scene: react to registry changes instead of polling every frame.
create() {
  this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#fff' });
  const onScore = (_parent, value) => this.scoreText.setText(`Score: ${value}`);
  this.registry.events.on('changedata-score', onScore);
  // The registry outlives scenes: remove the listener or it stacks on every restart.
  this.events.once('shutdown', () => this.registry.events.off('changedata-score', onScore));
}

// Talk to another running scene directly through its event emitter.
this.scene.get('hud').events.emit('show-message', 'Level cleared!');
```

### シーン遷移

```js
this.scene.start('gameover', { score }); // stop this scene, start the target
this.scene.launch('hud');                // run in parallel; restarts it if already running
this.scene.run('hud');                   // wake if asleep, resume if paused, else start
this.scene.switch('menu');               // sleep this scene, start or wake the target
this.scene.pause();                      // stop updating, keep drawing (modal menus)
this.scene.sleep();                      // stop updating and drawing, keep state
this.scene.bringToTop('hud');            // draw order follows the scene list
```

### 5. キャンバス上で HTML を操作

```js
// Requires dom.createContainer and parent in the game config (Pattern 1).
const panel = this.add.dom(400, 300).createFromHTML(`
  <form class="settings"><label>Volume <input name="vol" type="range"></label></form>`);
panel.addListener('input');
panel.on('input', (event) => this.sound.setVolume(event.target.value / 100));
```

### カメラのフォロー

```js
this.cameras.main.setBounds(0, 0, 1600, 1200);
this.cameras.main.startFollow(this.player, true, 0.1, 0.1); // lerp follow
```

## 確認

1. まず構築または型チェックを行う: `npm run build` (または `npx tsc --noEmit` が TypeScript プロジェクトにある場合) が通過しなければなりません。
2. ワークフローのステップ2を実行した場合、`node --test` を使ってルールモジュールをテストしてください。
3. ヘッドレスブラウザで実行中のゲームをスモークテストしてください。開発サーバーが実行中で `window.game` が公開されている（パターン1）場合、`node smoke.mjs <url>` で保存して実行してください。これには `npm i -D playwright` と `npx playwright install chromium` が必要です。ユーザーがそれを使いたいとしない場合は、ページを開き、コンソール出力と見ている内容を報告してもらいます。

```js
// smoke.mjs: fails on any page error; prints renderer, running scenes and a screenshot path.
import { chromium } from 'playwright';

const browser = await chromium.launch();
const page = await browser.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
await page.goto(process.argv[2]);
await page.waitForFunction(() => window.game?.isRunning, null, { timeout: 15000 });
await page.waitForTimeout(1500); // let the first scenes finish preload
const state = await page.evaluate(() => ({
  renderer: window.game.config.renderType === 2 ? 'webgl' : 'canvas', // Phaser.WEBGL = 2
  scenes: window.game.scene.getScenes(true).map((s) => s.sys.settings.key),
}));
await page.screenshot({ path: 'smoke.png' });
await browser.close();
console.log(JSON.stringify({ ...state, errors }, null, 2));
process.exit(errors.length ? 1 : 0);
```

`renderer: "webgl"`、意図したシーンキー（例: `["play", "hud"]`）、および空の `errors` リストを期待します。`smoke.png` を開き、プレイフィールドと HUD が描かれていないか確認してください。DOM のチェックだけでは何も描かれないキャンバスを無視します。

## 注意事項

- **アセットは `undefined` に `create` で格納されています。** → `preload`にキューされなかった、またはキーが誤っている．ローダーは`preload`と`create`の間で実行される．ファイルの読み込み失敗はコンソールに404として表示され、そのキーを使用するスプライトはPhaserのプレースホルダー「missing」テクスチャを描画する．
- **リスタート時に状態が漏れる** → コンストラクタで設定されたフィールド。シーンインスタンスは再利用されるため、実行状態を `init()` でリセットし、`shutdown` にコレクションをクリアする。
- **HUD 隠蔽、リセット、または上に描かれない** → `start`がゲームプレイシーンを停止した。`launch`を使用する。実行中のシーンに2つ目の`launch`または`run`が存在するとシーンが再起動されるため、`isActive`で保護する。シーンはシーンリストの順番で描画される。リストに最初に記載された場合、`bringToTop('hud')`を呼び出す。
- **`start`/`launch` 後に読み取られたシーン状態は古くなっている** → シーン操作はキューされ、次のゲームステップの開始時に実行される。
- **`No DOM Container set in game config`** から `this.add.dom()` へ → ゲーム設定に`dom: { createContainer: true }`および`parent`要素を追加
- **キーが解放後も保持されたり、左キーと右キーがキャンセルされ合う** → Phaser 3.90 から 4.2.1 にアップグレードする場合、すでに `defaultPrevented` として処理されたキーボードイベントをスキップするため、ホストページリスナーが `keyup` をキャンセルしてもキーが保持される。移動コードに触れる前に、ホストリスナーおよび拡張機能を確認する（参照ドキュメントでの診断を参照）。
- **Phaser 3 スニペットは実行されるが、Phaser 4 では不正に見える** → `preFX`/`postFX`および`BitmapMask`はフィルターとなった（`obj.enableFilters()`、その後`obj.filters.internal` / `.external`）。`setMask()`が`GeometryMask`を持つ場合、Canvas環境でのみ機能し、WebGLでは警告を出す（`obj.filters.internal.addMask(shape)`を使用）。`setPipeline('Light2D')`は`setLighting(true)`となった。`setTintFill(c)`はエラーをログ出力するだけであり、`setTint(c).setTintMode(Phaser.TintModes.FILL)`を使用する。`Phaser.Math.TAU`は現在2π（v3コードでπ/2を意味する場所では`Phaser.Math.PI_OVER_2`を使用）。`Phaser.Math.PI2`は削除された（`TAU`を使用）。`Geom.Point`は削除された（`Phaser.Math.Vector2`を使用）。
- **`RenderTexture` または `DynamicTexture` が `draw()` または `fill()` 後に空白を維持する** → Phaser 4バッファの描画コマンド；それらの後に`rt.render()`を呼び出す（`preserve(true)`は次の`render()`のためのコマンドを保持する）.
- **Phaser 3 カスタムパイプライン、レンダラプラグイン、`Mesh` または `Plane` が Phaser 4 で失敗する** → レンダラが再構築された；古いパイプライン拡張ポイントおよび`Mesh`/`Plane`オブジェクトは消滅（4.2では`Mesh2D`が平面テクスチャ三角形に適用される）．v4の移行ガイドに準拠し、レンダラの内部構造をコピーしない．キャンバスレンダリングはまだ機能するが、非推奨である．
- **ピクセルアートがぼやけたり、揺れたりする**→ 設定 `pixelArt: true`反アリアイジングをオフにして、起動します `roundPixels`デフォルトは  `false`で  Phaser4.
- **エラーなしの黒画面** → シーンが開始されていない、またはキャンバスのサイズが存在しない。コンソールで `game.scene.dump()` を実行してシーン状態を確認する。
- **ホットリロード後に2つのキャンバスが出現またはReact/Vueの再マウント時に2つのキャンバスが出現**→ 1秒  `new Phaser.Game`最初の人が生きていた間に走った。 1つのインスタンスを保存して、呼び出してください  `game.destroy(true)`マウント解除。次のフレームでの引き裂きが終了します。 立ち去る  `noReturn`false または Ner Ner の新しいゲームが起動できません。

## 参考資料

- 遷移が不正に動作する（一時停止 vs スリープ vs 停止）、リスナーが再起動後に積み重なる、シーンキーを置き換える必要がある、またはキーが常に押されている場合に、[`references/scene-flow.md`](references/scene-flow.md)を参照

## 関連 Skills

- `phaser-arcade-physics`: 速度、重力、コライダー、重なり、グループ
- `game-ui-ux`: HUD およびメニュー配置、スケーリング、フォーカスルール
- `input-systems`: 再バインド可能な、マルチデバイス入力アーキテクチャ
- `platformer`, `puzzle`, `tower-defense`: ジャンルスキルが Phaser をベースに構築する

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- npm `latest` は Phaser 4.2.1 (2026-07-0-9 に公開)。npm 上の最新 3.x は 3.90.0
- キーボード `defaultPrevented` スキップは3.90.0および4.0.0～4.2.1で同一である；`game.destroy(removeCanvas, noReturn)`はv4.2.1ソースコードで確認された
- ソース：`npm view phaser dist-tags`、[Phaser 4 マイグレーションガイド](https://github.com/phaserjs/phaser/blob/v4.0.0/changelog/v4/4.0/MIGRATION-GUIDE.md)、[Phaser 3 から 4 への記事](https://phaser.io/news/2026/04/migrating-from-phaser-3-to-phaser-4-what-you-need-to-know)、[v4.2.1ソースコード](https://github.com/phaserjs/phaser/tree/v4.2.1/src)。
