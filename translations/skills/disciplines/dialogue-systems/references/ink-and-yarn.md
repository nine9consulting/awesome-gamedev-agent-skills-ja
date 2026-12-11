<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# インクとヤーンスパインナー：構文チェックシート

コンテンツ：
1. 並べ替え構文表
2. インクエッセンシャル（インクルード、スタイク選択、ガット、読み込み回数、代替案、関数）
3. ヤーンスパインナーエッセンシャル（宣言、オプション、コマンド、ヤーン3の追加機能）
4. 統合ノート（実行ループ、プレゼンター、ローカライゼーション、変数の橋渡し）

プロセスを優先する、枝分かれの強い文章作成に **Ink** を選択し、明示的なエンジンコマンドを用いたノードグラフ対話に **Yarn Spinner** を選択する。このシートは、頻繁に使用する構文をカバーしている。詳細は公式ドキュメントを参照のこと。

## 並べ替え

| 概念 | インク（inkle） | Yarn Spinner 3.x |
|---|---|---|
| コンテンツの単位 | **knot** `=== name ===` (サブユニット = ステッチ `= name`) | **node** に `title:` ヘッダー、`---` と `===` の間にあるボディ |
| シンプルな線 | 純粋なテキスト | 純粋なテキスト、オプションの`Speaker:`プレフィックス |
| 選択肢／オプション | `*`が一度のみ、`+`がスタイック | `->`オプション、インデントされた本文 |
| フローの移動 | `-> name`を分岐、`-> END`または`-> DONE`で終了 | `<<jump NodeName>>` |
| 変数の宣言 | `VAR gold = 0`（グローバル）、`~ temp x = 0` | `<<declare $gold = 0>>` |
| 変数の設定 | `~ gold = gold - 5` | `<<set $gold = $gold - 5>>` |
| 変数を表示 | `{gold}` | `{$gold}` |
| 選択の条件 | `* {gold >= 50} [Bribe] ...` | `-> Bribe <<if $gold >= 50>>` |
| 条件付きテキスト | `{flag: yes text\|no text}` | `<<if $flag>>...<<else>>...<<endif>>` |
| 定数 | `CONST MAX = 3` | (宣言された変数を使用) |
| コメント | `// line` と `/* block */` | `// line` |

## インクの基本機能

```ink
INCLUDE characters.ink              // split content across files (top of file)
VAR gold = 60                       // global variables
VAR met_guard = false
CONST GATE_COST = 50

-> tavern                           // content outside a knot runs first; divert in

=== tavern ===
The tavern is warm and loud.
+ [Talk to the guard] -> guard      // sticky: still offered when you come back
* [Leave] -> END

=== guard ===
{ met_guard: "You again." | "Who are you?" }   // conditional text: read the flag first
~ met_guard = true                  // '~' marks a logic line (assignment / call)
+ {gold >= GATE_COST} [Pay {GATE_COST} gold]    // sticky choice, gated, interpolated
    ~ gold = gold - GATE_COST
    -> END
+ [Never mind] -> tavern            // sticky so the menu can loop
```

インクで便利な動作:

- **選択内の角括弧** はプレイヤーが見ることと表示されることを分ける: `* "Yes[."]," I said.` は `"Yes."` のオプションを提供し、`"Yes," I said.` を表示
- **収集** (`-`) は節を名前を付けずに再結合 — 「ウェイブ」の核
- **読み込み回数**: 条件に使われる結び目／ステッチの名前は、その節が訪問された回数 (`{seen_clue > 2}`) であり、フラグはしばしば不要
- **代替案** は再訪時のテキストを変化させる: `{a|b|c}` シーケンス、`{&a|b}` サイクル、`{!a|b}` 1回のみ、`{~a|b}` シャッフル
- **ランダム性**: `RANDOM(1, 6)` (包含)；`SEED_RANDOM(n)` は繰り返しテスト用
- **関数**: `=== function name(args) ===` と `~ return value`

## Yarn Spinner の基本機能

```yarn
title: Tavern
---
<<declare $gold = 60>>
<<declare $met_guard = false>>
The tavern is warm and loud.
-> Talk to the guard
    <<jump Guard>>
-> Leave
    Narrator: You step back into the night.
===

title: Guard
---
<<if $met_guard>>
    Guard: You again.
<<else>>
    Guard: Who are you?
<<endif>>
<<set $met_guard to true>>
-> Pay 50 gold <<if $gold >= 50>>
    <<set $gold = $gold - 50>>
    Guard: ...go on through. You have {$gold} left.
-> Never mind
    <<jump Tavern>>
===
```

便利な Yarn の動作：

- **変数** は `$` から始まり、数値／文字列／ブール型を保持し、その型を維持しなければならない。`<<declare>>` を事前に処理（しばしばセットアップノードで）する
- **演算子**キーワードと記号の形式があります。 `is`/`==`, `and`/`&&`, `or`/`||`, `not`/`!`プラス `<`, `>`, `<=`, `>=`.
- **コマンド** (`<<...>>`) は、組み込み機能ではないものは、あなたのゲームコードに送信される e.g。`<<playSound door_open>>` は登録されたコマンドハンドラーを呼び出す。
- **関数** (`visited("Node")`, カスタム登録関数) は `<<if>>` および `{ }` の補間で使用可能な値を返す
- **Yarn Spinner 3 の追加機能**（Yarn ライブラリバージョン 3 が必要；古いプロジェクトでは「バージョン 3 以上が必要」とエラー）：`<<once>>` … `<<endonce>>` は最初だけブロックを実行する；`<<detour Node>>` はノードを訪問し、返り値を返すが、`<<jump>>` は戻らない；複数のノードが一つの `title:` と `when:` ヘッダーでグループ化され、ランナーは条件を満たすノードの一つを選択する（バーカとストーリーレットの場合）。

## 統合に関する注記

- **Ink**コンパイル  `.ink`へ JSON次に、ランタイムをステップアップします:ループ  `Continue()`しかし `canContinue`・ショー `currentChoices`電話してください `ChooseChoiceIndex(i)`そして、その後  `Continue()`繰り返しますが、選択したブランチは印刷するまで印刷しません。 統合:  Unity(公式、インクル)、ウェブ(inkjs)、  Godot(コミュニティ)  C#そして  GDScriptポート) ザ  UnityIntegration 2.0 は、もう 1 つを記述しません  `.json`それぞれの横に `.ink`: インポートします  `InkFile`アセットなので、ストーリーを構築しましょう  `new Story(inkFile.storyJson)`(1.xプロジェクトは生成されたものを参照した) `TextAsset`)
- **Yarn Spinner** (3.x)：`DialogueRunner` が `.yarn` ノードを進めて、線と選択肢を **ダイアログプレゼンター** に渡し（`DialoguePresenterBase` サブクラス；3.0 で 2.x の Dialogue Views が置き換え）、コマンドは登録されたハンドラーに送られる。公式統合が Unity、Godot（C# および GDScript エディション）および Unreal に存在する。ただし、Unity のみが安定リリース（各エンジンの状況はスキルのバージョンノートに記載）。
- **ローカライズ**：各行に `#line:` ID を付与し、ロケールごとに文字列テーブルをエクスポートする。Ink には行IDによるローカライズ機能が内蔵されていないため、すべての `.ink` ファイルをロケールごとに翻訳するか、行 (`#id:guard_01`) をタグ付けし、自作のテーブルでタグからテキストを検索する必要がある。いずれにせよ、スクリプトを編集するのではなく、ロケールごとのデータを配布する。
- **変数の橋渡し**：ゲーム状態（金、フラグ、クエストステージなど）をスクリプトに露出し、変数ストレージや外部関数を用いて対話がプレイに反応し、その状態を `save-systems` で保持する。

オリジナル性の注記：上記のスニペットは各構造を説明するための最小限のオリジナルコードであり、公式のInkおよびYarn Spinnerドキュメントと検証されています。
