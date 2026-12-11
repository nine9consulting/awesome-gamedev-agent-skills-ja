<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# ブループリンツの通信：キャスト vs インターフェース vs イベントディスパターファン（UE 5.8）

`unreal-blueprints`の深さ。Blueprintsが互いにどのように関わっているか、それぞれの使い方、および注意点。BlueprintsのVisual ScriptingおよびBlueprint Communicationsドキュメントと照合済み。

## 決定ガイド

| メソッド | 方向 | 結合度 | 使用する場合 |
|--------|-----------|----------|----------|
| **直接 + キャストへ** | 呼び出し元 → 既知のターゲット | ハード（そのクラスをロード） | 参照があり、その正確なタイプに真に依存しています(e.gプレイヤーは所有する特定のドアを呼び出します) |
| **ブループリンツインターフェース** | 呼び出し元 → 任意の実装者 | ゆるい (ハードリファレンスなし) | 多くの関連のない型が同じ動詞（Interact、Damage、Save）を共有し、呼び出し元が具体的な型を知らなければならない |
| **イベントディスパッチャー** | ソース → 複数のリスナー | ゆるい (リスナーがソースを検索) | 1つのイベントに対して複数の反応（HPが変化 → HUD + 音声 + 成就） |

ルール：**キャストダウン、ブロードキャストアップ．** マネージャーは所有するものをキャストできる。低レベルアクターは所有者に直接アクセスするのではなく、ディスパッチャーをブロードキャストすべきである。

## キャスト — コスト

`Cast To BP_X` はこのBlueprintのロード参照に `BP_X`（およびその依存関係）を追加します。キャストの網がメモリとロード時間に影響を与え、"なぜ私の小さなBlueprintがゲームの半分を引きずっているのか"という問題の主な原因となります。実際の依存関係がある場所では使用し、それ以外ではインターフェースを好むべきです

```text
Some Actor ref -> Cast To BP_Enemy
   Cast Failed (exec) -> skip          // always handle failure; a wrong-type ref returns invalid
   As BP_Enemy (success) -> call enemy-specific function
```

## ブループリントインターフェース — 分離された動詞

1. コンテンツブラウザ → ブリーフィング → **ブループリンツインターフェース** (e.g. `BPI_Interactable`).
2. 関数署名を追加、e.g. `Interact(AActor* Instigator)`.（インターフェースは署名のみを宣言し、インターフェースアセットにノード実装は一切ありません）
3. 各実装者（BP_Door、BP_Chest）において：クラス設定 → **実装されたインターフェース** → `BPI_Interactable` を追加し、そのイベントグラフで `Interact` イベントを実装する。
4. 呼び出し元が `AActor` の参照を持っている場合：

```text
-> Does Object Implement Interface (BPI_Interactable)?   // optional guard
   True -> Interact (Message)  [Target = the actor]      // 'Message' node is safe even if not implemented
```

"Message"コールノードは、インターフェースを実装していないアクターに対して何もしないため、エラーが発生しない。一方、Castは失敗する。

## イベントディスパッチャー — 1対複数

ソースBlueprint (e.g. `BP_Player`) に宣言：私のBlueprintパネル → イベントディスパッチャー → `OnHealthChanged` を追加し、`float NewHealth` 入力を持つ

状態が変化する場所で発信する

```text
ApplyDamage -> Set Health (clamp >= 0) -> Call 'OnHealthChanged' (NewHealth = Health)
```

ソースに参照を持つすべてのリスナーからバインドする

```text
WBP_HUD :: Event Construct
  -> Get Player Pawn -> Cast To BP_Player
  -> Bind Event to 'OnHealthChanged'  [Event = custom 'HandleHealth(NewHealth)']

HandleHealth(NewHealth) -> Set Progress Bar Percent = NewHealth / MaxHealth
```

- 複数のリスナーが同じディスパッチャーにバインドできる。発信時にすべてのリスナーが呼び出される。
- **アンバインド** (`Unbind Event from ...`) がリスナーが破壊または非表示になったときに古いバインディングを回避するために使用される
- ディスパッチャーはBlueprintにおけるC++マルチキャストデリゲート (`DECLARE_DYNAMIC_MULTICAST_DELEGATE`) に相当するため、同じアクターのイベントはC++からもバインドできます

## 注意事項

- `Event Construct`/`BeginPlay` 内でバインドする場合、ソースがすでに存在する必要があります；スポーン順の問題がある場合は、ソースをスポーンした後にバインドするか、またはリスナーが確定した時点でソースが初期値をブロードキャストするようにする
- リターン値を持つインターフェース関数は、実装側に関数として実装され、純粋なインターフェース呼び出しにはexecピンが存在しない。
- ソフトリファレンスは、そのアセットがロードされるまで None に解決される。**アセットのブロッキングロード** は同期的にロードし、遅延を引き起こす。**アセットの非同期ロード** を好むべきであり、Completed ピンから継続する
