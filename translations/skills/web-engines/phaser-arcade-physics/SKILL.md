<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Phaser 4 アーケード物理

スプライトの移動と衝突判定は、Phaser のアーケードエンジンで行われ、軸並行の矩形と円、回転なし、ジョイントなし。これはほとんどのプラットフォームゲーム、シューティングゲーム、トップダウンゲームに十分であり、高速である。新規プロジェクトは **Phaser 4.2** をターゲットとしているため、既存プロジェクトを編集する前にインストールされた主要バージョンを確認してください。ひも、ばね、傾斜、または回転した多角形が必要な場合は、マター物理エンジンがその用途に適しており、そのボディはアーケードボディと衝突しません。

## 使いどころ

- プラットフォーマーまたはトップダウン移動、重力、跳ね返り、世界境界、およびスプライト、グループ、タイルマップレイヤー間の衝突または重なりについて。
- 設定に`physics: { default: 'arcade' }`が含まれている、またはコードが`this.physics.add.*`、`body.setVelocity`または`this.physics.add.collider`を呼び出している
- シーン構造やロード（`phaser-core`）、コイートタイムのようなジャンプの感覚ルール（`platformer`）、あるいは固定フレーム間隔とトンネル現象の一般（`physics-tuning`）には対応しない

## 作業手順

1. **デバッグ描画を有効にする**: `physics: { default: 'arcade', arcade: {    gravity: { x: 0, y: 600 }, debug: true } }`. 物理ボディの外枠と速度線は、「なぜ衝突しなかったのか」という疑問を一目で解決します。リリース前にデバッグをオフにします。
2. **物理ボディを物理ファクトリーメソッドで生成**: `this.physics.add.sprite` (動的), `this.physics.add.staticImage`または`staticGroup` (壁および床), または`this.physics.add.existing(obj)` で既に作成されたオブジェクトを使用する。
3. **動的ボディをbodyメソッドで移動** に速度、加速度および重力が適用される。`x`/`y` を直接書き込むと、ボディがコライダーを通過してしまった状態になる。
4. **それぞれの`collider`と`overlap`を`create`に1回ずつ登録する** コライダーはボディを分離します。重なりは接触のみを報告します（ピックアップ、トリガー、ヒットボックスなど）。
5. **グループの使用** により、1つのコライダーが複数のオブジェクトをカバーし、`maxSize` を使用して弾をプールする。
6. **確認** にプローブを [確認](#verify) に配置する

## パターン

### 1. アーカード物理を有効化

```js
const config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { x: 0, y: 600 }, // top-down games use { x: 0, y: 0 }
      debug: true,               // body outlines and velocity while building
    },
  },
  scene: [PlayScene],
};
```

### 2. 上向き移動

```js
update() {
  const speed = 220;
  const body = this.player.body;
  body.setVelocity(0);
  if (this.cursors.left.isDown) body.setVelocityX(-speed);
  if (this.cursors.right.isDown) body.setVelocityX(speed);
  if (this.cursors.up.isDown) body.setVelocityY(-speed);
  if (this.cursors.down.isDown) body.setVelocityY(speed);
  body.velocity.normalize().scale(speed); // diagonals at the same speed (zero stays zero)
}
```

### 3. 地面チェックをもつプラットフォーマー

```js
create() {
  this.platforms = this.physics.add.staticGroup();
  this.platforms.create(400, 568, 'ground');

  this.player = this.physics.add.sprite(100, 450, 'player');
  this.player.setCollideWorldBounds(true);
  this.player.body.setSize(20, 36, true); // hitbox tighter than the art, centred

  this.physics.add.collider(this.player, this.platforms); // once, here
  this.cursors = this.input.keyboard.createCursorKeys();
}

update() {
  const onGround = this.player.body.blocked.down; // same as body.onFloor()
  const dir = (this.cursors.right.isDown ? 1 : 0) - (this.cursors.left.isDown ? 1 : 0);
  this.player.setVelocityX(dir * 160);
  if (this.cursors.up.isDown && onGround) this.player.setVelocityY(-450);
}
```

### 4. コライダーと重なり判定

```js
// Push apart, then react.
this.physics.add.collider(this.player, this.enemies, (player, enemy) => this.hurt(player, enemy));

// Detect only. The optional 4th argument returns false to skip a pair before the callback.
this.physics.add.overlap(this.player, this.coins, (player, coin) => {
  coin.disableBody(true, true); // deactivate and hide; the group can reuse it
  this.registry.inc('score', 10);
});
```

### 5. プールされた弾丸

```js
create() {
  this.bullets = this.physics.add.group({ defaultKey: 'bullet', maxSize: 30 });
}

fire(x, y) {
  const bullet = this.bullets.get(x, y); // an inactive member, or a new one under maxSize
  if (!bullet) return;                   // every bullet is in flight
  bullet.enableBody(true, x, y, true, true);
  bullet.body.setAllowGravity(false);
  bullet.setVelocityY(-500);
}

update() {
  // Return off-screen bullets to the pool, or firing stops after 30 shots.
  for (const bullet of this.bullets.getChildren()) {
    if (bullet.active && bullet.y < -32) bullet.disableBody(true, true);
  }
}
```

## 確認

1. `npm run build` (または `npx tsc --noEmit`) が通過する
2. 実行中のゲームをプローブする。`phaser-core` のヘッドレススモークスクリプトが使用されている場合、2秒の待機後、このボディをその `page.evaluate(() => { ... })` に配置する。シーンキーとオブジェクト名を調整する：

```js
const s = window.game.scene.getScene('play');
return {
  bodies: s.physics.world.bodies.size,          // dynamic bodies alive
  staticBodies: s.physics.world.staticBodies.size,
  playerOnFloor: s.player.body.blocked.down,    // true once the player has landed
  playerY: Math.round(s.player.y),
};
```

   プレイヤーが地面に座っている `playerOnFloor: true` と `playerY` が存在し、撃ち続けた場合のボディ数が変わらない（プールがリサイクルされている）ことを期待する
3. `debug: true` の場合、スクリーンショットを撮影し、ヒットボックスがアートに合っているか確認する。ブラウザ自動化がない場合は、ユーザーに `debug: true` を使用して実行させ、ヒットボックスがスプライトと一致しているか、そしてプレイヤーがどこで停止するかを報告してもらう

## 注意事項

- **スプライトが物理を無視**→ それはそれを使って作られた `this.add.sprite`だから、体がない。 使用  `this.physics.add.sprite`または `this.physics.add.existing(obj)`.
- **`onFloor()` は常に false** → どこにも着地しない：地面に `collider` を追加し、重力がオンになっていることを確認。通常の動的ボディに着地した場合、`blocked` は設定されません。プラットフォームは静的で動かせない (`setImmovable(true)`) または押せない (`setPushable(false)`) にする必要があります。
- **プレイヤーがプラットフォームを押し動かす** → これらは動的ボディであるため、`staticGroup`または`setImmovable(true)`を使用する。
- **静的ボディは移動するが、旧い位置で衝突する** → 静的ボディはそのゲームオブジェクトを追いかけることができません。`body.updateFromGameObject()`を呼び出してください（またはオブジェクトの`refreshBody()`を呼び出してください）.
- **速い弾が薄い壁を貫通する** → Arcadeはス윕衝突をサポートしていないため、1ステップで壁の厚さを超える移動を行うボディはその壁をスキップします。壁のボディを厚くする、速度を`setMaxVelocity`で制限する、または`arcade.fps`をデフォルトの60より高く設定する（ただしCPUのコストが発生します）.
- **衝突カテゴリを追加した後、ボディが衝突を停止する** → 2つのオブジェクトが衝突するのは、それぞれのマスクに相手のカテゴリが含まれている場合のみであり、未変更のボディはマスク`1`を保持します。相手側のマスクも広げてください。また、グループとそのメンバーをそれぞれ設定してください（参照を参照）。
- **キーが保持されている間、ドラッグは効果を発揮しない** → Arcadeは加速度が0の軸に対してのみ抵抗を適用します。入力が終了したとき、加速度を0に設定してください。
- **コライダーが複数生成され、ゲームが遅くなる** → `collider`/`overlap`が`update`で呼び出されており、毎フレーム新しいものが増えています。`create`で1回だけ登録し、`collider.active = false`で無効化してください。
- **弾のプールが弾を配布しなくなる** → メンバーは非表示になっても無効化されていないため、まだアクティブとカウントされています。`disableBody(true, true)`でリサイクルしてください。

## 参考資料

- ドラッグ、バウンス、最大速度の調整、`setSize`/`setCircle`/`setOffset` を使用してヒットボックスを調整、衝突カテゴリまたはプロセスコールバックでペアをフィルタリング、`touching` と `blocked` の比較、または `worldbounds` イベントの監視を行うために [`references/bodies-and-collision.md`](references/bodies-and-collision.md) を読み込む

## 関連 Skills

- `phaser-core`：ゲーム設定、シーン、ローダーおよびカメラ
- `platformer`：コイオーテタイム、ジャンプバッファリング、可変ジャンプ高さおよびレベル構造
- `physics-tuning`：エンジンに依存しない体験、タイムステップ、トンネル効果およびジャイター
- `level-design`：これらのボディが衝突するタイルおよびプラットフォームレイアウト

## バージョンに関する注意

最終確認日：2026-11-30、Phaser 4.2.1（npm `latest`、2026--07-09 発行）

- v4.2.1 ソースコードで確認：`arcade.fps` はデフォルトで 60、`fixedStep` は true と設定されている；ボディ、静的ボディおよび静的グループはカテゴリ 1、マスク 1 で開始；動的グループのマスクは `2147483647`（ビット 0 から 30）であり、32番目のカテゴリ `nextCategory()`（ビット 31）はその範囲外にある；ドラッグは加速度がゼロのときのみ適用される
- ソース： [アーケード World.js](https://github.com/phaserjs/phaser/blob/v4.2.1/src/physics/arcade/World.js), [アーケード Body.js](https://github.com/phaserjs/phaser/blob/v4.2.1/src/physics/arcade/Body.js), `npm view phaser dist-tags`.
