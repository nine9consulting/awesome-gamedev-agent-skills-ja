<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# アーカードボディの解剖と衝突詳細 (Phaser 4.2)

アーカード `Body` および衝突システムにおける深さ。`SKILL.md` は一般的なパスをカバーしており、体験の調整、ヒットボックスの形状付け、または衝突フィルタリングの際にはこれを参照する

コンテンツ：

- 動的と静的ボディ
- 移動プロパティ（テーブル）
- カスタムヒットボックス
- コライダー、重なり、コールバック
- 接触状態 (`touching`, `blocked`, `wasTouching`)
- ワールドバウンド
- 衝突カテゴリとマスク
- デバッグ

## 動的と静的ボディ

- **動的** (`this.physics.add.sprite`, `image`, `group`): 速度、加速度、抵抗、重力によって移動し、衝突によって押し出されます。
- **静的** (`staticImage`, `staticSprite`, `staticGroup`): まったく動かないし、押し出されません。コストが低い。地面、壁、プラットフォームなどに使用します。親ゲームオブジェクトを移動した後、`body.updateFromGameObject()`（または`gameObject.refreshBody()`）を呼び出してボディを再同期させます — 静的ボディは自動的に**否定** 親の移動を追跡しません。

動的ボディを壁のように`body.setImmovable(true)`で動作させる；それはシミュレーション内に存在するが、衝突によって移動されない

## 移動特性

| プロパティ | セッター | 補足 |
|----------|--------|-------|
| 速度 | `setVelocity(x, y)` / `setVelocityX/Y` | ピクセル毎秒 |
| 加速度 | `setAcceleration(x, y)` | ピクセル/秒²；速度に累積される |
| 重力 | `setGravity(x, y)` | 世界重力の上に追加された |
| ドラッグ | `setDrag(x, y)` | 軸に加速度がなければ適用される減速量（px/sec²）；`setDamping(true)`では、1秒あたりの速度の保持率（e.g）がこの値となる。`0.05` |
| 最大速度 | `setMaxVelocity(x, y)` | 速度を制限 |
| 跳ね返り | `setBounce(x, y)` | 0 = 当たったとき停止、1 = 完全に跳ね返る |
| 摩耗 | `setFriction(x, y)` | 乗っている物体に移された運動の割合 |

`body.stop()`は1回の呼び出しで速度、加速度、スピードをゼロにし、`body.reset(x, y)`はボディをテレポートし、運動をクリアする

ボディにかかる合計重力 = `world.gravity + body.gravity`。個別のボディに世界重力を無効にする（飛行敵などに有用） `body.setAllowGravity(false)`

## カスタムヒットボックス

ボディはデフォルトでスプライトのフレームサイズになります。アートに合わせて調整します：

```js
sprite.body.setSize(20, 36, true);   // width, height, center on the frame
sprite.body.setOffset(6, 4);         // nudge the box within the frame
sprite.body.setCircle(16);           // circular body of radius 16
```

`setSize`の第三引数でボディを再中心化します。`false`を渡すと、`(0, 0)`のオフセットを維持し、`setOffset`で自らの位置を設定できます。

## コライダー、重なり、コールバック

```js
const collider = this.physics.add.collider(
  objectsA, objectsB,
  collideCallback,   // (objA, objB) => {}   runs after separation
  processCallback,   // (objA, objB) => boolean  return false to skip this pair
  this               // callback context
);

collider.active = false;                 // temporarily disable
this.physics.world.removeCollider(collider); // remove entirely
```

`overlap(...)`は同じ署名を持ちますが、ボディを分離しません——ピックアップ、ダメージ領域、トリガーなどに使用します。`processCallback`が`false`を返す場合、メインコールバック(e.g)の前にペアを破棄します（同盟ユニットとの衝突を無視）。

`objectsA`/`objectsB`はそれぞれ1つのゲームオブジェクト、配列、または物理グループである可能性がありますので、1つの呼び出しで「すべての弾 vs すべての敵」といった組み合わせを接続できます。

## 接触状態

物理ステップ後に、各ボディが接触している側を公開する

```js
body.blocked.down   // can't move down: bounds, tile, or a blocking body below
body.touching.left  // touching another body on the left this step
body.onFloor()      // shorthand for blocked.down
body.onWall()       // blocked.left || blocked.right
body.wasTouching    // touching state from the previous step (edge detection)
```

`touching`はすべてのボディ接触時に設定されます。`blocked`はボディがその方向に移動できないことを意味し、世界境界、衝突したタイル、移動不可、静的、または押し込められない(`sprite.setPushable(false)`)ボディ、またはその自体がブロックされているボディ（床に置かれた箱など）です。そのため、`blocked.down`/`onFloor()`は`staticGroup`プラットフォーム上で地面チェックとして機能し、しかし通常の動的ボディに空中で着地した場合、`false`のままになります。`touching`と`wasTouching`を比較することで、衝突の最初のフレームを検出できます（e.gで着地時に音を1回だけ再生）。

## ワールドバウンド

```js
this.physics.world.setBounds(0, 0, 1600, 1200);        // simulation bounds
body.setCollideWorldBounds(true);                       // clamp this body
body.onWorldBounds = true;                              // emit events at edges
this.physics.world.on('worldbounds', (b, up, down, left, right) => { /* ... */ });
```

## 衝突カテゴリとマスク

すべての体はカテゴリーから始めます  `1`マスク付き `1`だから、すべてがすべてと衝突する。 ペアは、テストされた場合にのみテストされる  **それぞれ**サイドのマスクには、もう一方の側面のカテゴリーが含まれています。 新しいカテゴリーに体を移すと、触れていないすべての体からそれが遮断される。なぜなら、彼らのマスクはまだ残っているからだ `1`:

```js
const WORLD  = 1;                                  // the default category
const PLAYER = this.physics.nextCategory();        // 2, 4, 8, ... (keep to 31 categories; see below)
const ENEMY  = this.physics.nextCategory();

player.setCollisionCategory(PLAYER);
player.setCollidesWith([WORLD, ENEMY]);            // keep the untouched ground

// The ground still has mask 1, so it would now ignore PLAYER: widen it too.
ground.setCollidesWith([WORLD, PLAYER, ENEMY]);    // or ground.resetCollisionCategory()
```

コライダーの一方がグループの場合、グループ自体のカテゴリとマスクがそれぞれのメンバーに対して**および**チェックされます。グループの値はメンバーにコピーされませんので、両方を設定する必要があります。

```js
enemies.setCollisionCategory(ENEMY).setCollidesWith([WORLD, PLAYER]);
const enemy = enemies.create(600, 400, 'enemy');   // and every other member
enemy.setCollisionCategory(ENEMY).setCollidesWith([WORLD, PLAYER]);
```

動的物理グループは初期マスクが`2147483647`（ビット0～30）です。静的グループおよびすべてのボディは初期マスクが`1`です。`resetCollisionCategory()`はカテゴリ`1`を設定し、その同じマスク（「すべてと衝突」）を設定します。これは新ボディのデフォルトより広い範囲です。Phaserは32カテゴリを記述していますが、32番目の(`nextCategory()`)ビット31、(`-2147483648`)はそのマスク範囲を超えています：31以内に留めるか、マスクを明示的に設定してください。いくつかのペアをスキップしたい場合、`processCallback`が`false`を返す方がカテゴリ設定よりもシンプルです。

## デバッグ

構築中は、`arcade.debug: true`を有効にすることで、ボディの矩形、静的ボディの輪郭、および速度ベクトルを描画できます。新しいボディの世界規模のデフォルトはアーケード設定(`debugShowBody`, `debugShowStaticBody`, `debugShowVelocity`)に記載され、すべてが`true`でデフォルトです；1つのボディを上書きするには`setDebug`を使用します。

```js
// physics: { arcade: { debug: true, debugShowVelocity: false } }  // default for new bodies
gameObject.setDebug(true, true, 0x00ff00);   // this body: showBody, showVelocity, color
```

リリースビルドではデバッグをオフにする；オーバーレイはフレームごとに実際のコストを消費する
