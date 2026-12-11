<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Phaser シーンフロー (Phaser 4.2；コアライフサイクルも3.90に適用）

シーンマネージャーはすべてのシーンを小さなステートマシンを通じて実行する。どの遷移語が何を実行するかを理解することで、最もよく発生するPhaserバグ（非表示シーン、再起動後の古い状態、重複するイベントリスナー）を回避できる。

コンテンツ：

- ライフサイクルの順序
- 遷移動詞（テーブルおよびルールの概要）
- 再起動状態のバグ
- 重複するリスナー
- シーンの削除または置き換え
- キーが解放後も保持される (Phaser 3.90 から 4.2.1)

## ライフサイクルの順序

シーンは **1回だけ起動**（状態 `INIT`）であり、**複数回起動** できます。開始時に次のように実行されます：

```
start → (loading, if preload queued anything) → create → running
```

- `init(data)` — すべての開始時に最初に実行されます。**ここに、実行ごとの状態をリセットする。**
- `preload()` — アセットのダウンロードをキューに追加。オプション。
- `create(data)` — ゲームオブジェクトの構築；`preload` にキューされたアセットは現在準備完了。
- `update(time, delta)` — シーンが `running` である間、毎フレーム呼び出される。

同じ `data` オブジェクトが `init` および `create` に渡され、`scene.start(key, data)` / `scene.launch(key, data)` から来ている。

## 遷移動詞

| メソッド | ターゲットへの影響 | 呼び出し側への影響 |
|--------|------------------|------------------|
| `start(key, data)` | 開始（または再開始） | **停止**を呼び出す呼び出し側 |
| `launch(key, data)` | 並列で開始；**再開始** がすでに実行されている場合はそれを終了します | 呼び出し側は継続 |
| `run(key, data)` | 睡眠中なら覚醒、一時停止中なら継続、それ以外は（再）開始 | 呼び出し側は継続 |
| `switch(key)` | 睡眠中なら覚醒、それ以外は開始（一時停止中のターゲットは再開始） | **睡眠**を呼び出す呼び出し側 |
| `pause(key?)` | 更新を停止し、レンダリングは保持 | — |
| `resume(key?)` | 更新を継続 | — |
| `sleep(key?)` | AND のレンダリング更新を停止し、状態を保持 | — |
| `wake(key?)` | 睡眠中のシーンを継続 | — |
| `stop(key?)` | シャットダウン（オブジェクトの解放） | — |

これらすべてがキューされている：シーンマネージャーは次のゲームステップの開始時に適用するため、ターゲットシーンは `start`/`launch` の行の後に開始されていない。

コツ：

- **HUD/オーバーレイ**→  `launch`一度だけ。もう一回だ  `launch`または  `run`実行中は再起動しますので、警戒してください `this.scene.isActive('hud')`. シーンはシーンリスト順に描画されるため、ゲームプレイシーンの後に登場する場合にのみ上位に設定される  `scene`設定配列;それ以外の場合は呼び出します `this.scene.bringToTop('hud')`. 切り替える  `setVisible()`または `sleep`/`wake`、そうではない `start`.
- **モーダルな一時停止メニュー** → `pause` はゲームプレイシーン、`launch` はメニュー；`resume` で閉じます。
- **タイトル画面とゲームプレイの間で戻りを繰り返す** → 再初期化コストが高い場合、`sleep`/`wake`（状態を保持し、一度だけ開始）を `stop`/`start`（毎回新規）に優先します。

## 再起動状態のバグ

シーンは長期間存在するインスタンスです。コンストラクタで設定されたフィールドは**一度**に設定され、再起動後もその最後の値を保持します：

```js
// WRONG — gameOver stays true forever after the first game over.
export default class Play extends Phaser.Scene {
  constructor() {
    super('play');
    this.gameOver = false;   // runs once, never again
  }
}

// RIGHT — init() runs on every (re)start.
export default class Play extends Phaser.Scene {
  constructor() { super('play'); }
  init() { this.gameOver = false; }
}
```

モジュールレベルの配列がゲームオブジェクトを収集する場合も同様：`shutdown` でクリアするか、それにより前の実行で破壊されたオブジェクトが残る。

```js
create() {
  this.enemies = [];
  // Clean up when the scene stops so the next run starts empty.
  this.events.once('shutdown', () => { this.enemies.length = 0; });
}
```

## 重複するリスナー

`create`に追加されたリスナーは、**グローバル**エミッター（レジストリ、入力マネージャー、別のシーン）において、シーンの再起動後も生存し、積み重なります。いずれの場合も：

- `.once(...)` で追加するか、
- `shutdown` から削除する

```js
create() {
  const onChange = (p, v) => this.refresh(v);
  this.registry.events.on('changedata-coins', onChange);
  this.events.once('shutdown', () => {
    this.registry.events.off('changedata-coins', onChange);
  });
}
```

## シーンの削除または置き換え

シーンキーを再利用することはできず、元のシーンが破棄されるまでそのキーは再利用できない。同じキーでインスタンスを切り替える場合は、そのインスタンスがシャットダウン終了するまで削除する必要がある：

```js
this.scene.remove('level'); // remove by key
// then later
this.scene.add('level', NewLevelScene, true); // true = autostart
```

キーを操作するためのキーを管理する代わりに、現在アクティブなレベルキーをレジストリに保存し、その値に基づいて追加・削除を行うと便利である。

## キーが解放後も保持される (Phaser 3.90 から 4.2.1)

キーボードマネージャーは、すでに`defaultPrevented`でマークされたイベントをスキップする。デフォルトの`window`イベントターゲットを持つ場合、プロパゲーションの早期段階でホストページリスナーが`keyup`をキャンセルすると、Phaserがそれを処理する前にキャンセルされる。その結果、追跡された`Key`は`isDown`のままになる。逆方向の操作は互いにキャンセルされ、後の押下はダウンエッジを失う。これは3.90.0および4.0.0～4.2.1で成り立つ。その他のバージョンについてはソースコードを確認する。

1. ウィンドウキャプチャおよび設定されたキーボードターゲットにおいて、`keydown`および`keyup`を確認し、`event.code`、`event.defaultPrevented`、および追跡されたキーステートを比較する。
2. ホストのキーハンドラを一時的に無効にし、拡張機能を無効にした状態でテストを行う。ゲームが所有するキーの解放をキャンセルするハンドラを削除または制限する。
3. 干渉を除去した後、影響を受けるシーンの`this.input.keyboard.resetKeys()`を1回呼び出して、その古い追跡キーブロックをクリアする。毎フレーム呼び出すと保持された入力が破壊される。Phaserはゲームのフォーカス喪失、シーンの一時停止、シーンの睡眠時にすでにこれらのキーブロックをリセットしているため、追加のフォーカス喪失リセットだけでは、ゲームがフォーカスされている間でキャンセルされたリリースを修復できない。

デフォルトのキーボードターゲットでローカル再現を行う場合、一時的にこのリスナーを登録し、矢印キーを押下・リリースし、その`isDown`の値を確認する。

```js
const cancelRelease = (event) => {
  if (event.code === 'ArrowLeft') event.preventDefault();
};
document.addEventListener('keyup', cancelRelease);
// After inspecting the stuck key, remove the diagnostic listener:
// document.removeEventListener('keyup', cancelRelease);
// Then reset the affected Scene's keys once as described above.
```

ホストを変更できない場合、キーボード処理を意図的に置き換える：ゲームに`input: { keyboard: false }`を設定し、`createCursorKeys()`および他のキーボードプラグイン呼び出しを削除し、`keydown`/`keyup`に対して自らの`window`キャプチャリスナーを所有する。置き換えリーダーにはこの契約が必要である。

- `event.code`で保持キーブロックを追跡し、シミュレーションのターンがそれらを消費するまで、押下・リリースエッジをキャッチするようにする。キーが保持されている間は、繰り返しの`keydown`エッジを抑制する。
- フォーカス喪失またはドキュメントの非表示時に保持状態とpendingエッジをクリアする。シーンの一時停止または睡眠時にゲームプレイ入力をクリアおよび一時停止し、復帰または復活時にクリーンに再開し、シャットダウン時にDOMおよびシーンリスナーを削除することで、再起動時にそれらが重複しないようにする。
- ゲームプレイがフォーカスを保持している間のみ、ゲームが所有するキーのキャプチャを制限し、テキストフィールド、編集可能なコンテンツ、ブラウザショートカットは使用可能とする。フォーカスが変更された場合でも、すでに保持しているキーの解放を処理する。
- 短押し、逆方向、キー繰り返し、フォーカス喪失、一時停止/再開、睡眠/復活、シーン再起動をテストする。キャプチャは後続のキャンセル以前のイベントを認識するが、早期の`stopImmediatePropagation()`によってブロックされたイベントは回復できない。

主なソース：Phaser 4.2.1 [KeyboardManager](https://github.com/phaserjs/phaser/blob/v4.2.1/src/input/keyboard/KeyboardManager.js) および [KeyboardPlugin](https://github.com/phaserjs/phaser/blob/v4.2.1/src/input/keyboard/KeyboardPlugin.js)。
