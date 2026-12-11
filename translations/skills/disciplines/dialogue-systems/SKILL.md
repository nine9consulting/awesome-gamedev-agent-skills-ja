<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# ダイアログシステム

モデルをグラフとして表現：ノードは文を保持し、選択肢は枝分かれし、条件は選択肢をゲートにし、変数ストアはプレイヤーが行った行動を記憶します。最初の決定は「構築」か「採用」です。作家がリアルなフロー制御が必要な場合はInkまたはYarn Spinner、文、選択肢、フラグが十分な場合は小さなデータ駆動型ランナーを使用します。新しいスクリプト言語を作成しないでください。

## 使いどころ

- 分岐対話、選択メニュー、またはその後に表示されるナラティブ状態を設計する
- インク、Yarn Spinner、カスタムJSON/リソースグラフの選択.
- ダイアログランタイムをゲームループに接続する：進行、選択を表示、コマンドを実行、保存する

**このスキルではない：** VNのプレゼンテーションとフロー（`visual-novel`）、クエスト論理（`rpg`）、ウィジェットコード（`godot-ui-control`、`roblox-ui`）およびUIのレイアウトルール（`game-ui-ux`）、セッション間の変数の保持（`save-systems`）。

## コアワークフロー

1. **プロジェクトを確認**：既存の `.ink`/`.yarn`/`.yarnproject` ファイル、インテグレーションのインストール（ink-unity-integration、inkjs、Yarn Spinner for Unity または Godot）、または JSON グラフ。既存のものを維持する。
2. **ツールを選択する**
   - **Ink**: プローズファースト型。流れを編み、集約し、読み込みは無料フラグとして扱われる。対話中心や選択肢をもつ物語に最適。
   - **Yarn Spinner**: ノードベース型。明示的に `<<commands>>` がゲームコードに送信され、ローカライズ用のインラインIDが内蔵されている。エンジンとの接続が多数ある対話型ゲームに最適。
   - **カスタムランナー**: JSON グラフに加えて約100行のインタープリターが含まれる。完全な制御や依存関係のない場合に最適。
3. **ノード契約を定義する**: ノードは1行（話者＋行番号）、選択セット、コマンド、または終了/ジャンプを生成する。実行者が行と選択を UI に渡し、それらを待つ。
4. **UIの外側に変数を保持する** 1店舎において対話の読み書きが行われ、したがってカットシーン、テスト、セーブも同じ状態を確認する。
5. **最初からラインIDを作者する**; 表示テキストは、ローカリゼーションごとに分類された文字列テーブルから取得される。
6. **遷移にコストを適用する** (選択肢) は、プレイヤーが再訪できるノードに存在しない。
7. **選択肢を返す前に検証する：**
   - インク：`inklecate -o story.json story.ink`がコンパイルエラー時に1を返す.
   - Yarn：`ysc compile story.yarn`がエラー（未宣言変数など）時に1を返す（警告は0を返す）。`ysc run --auto-advance --start-node GuardIntro story.yarn`はそれを再生し、stdinから各選択を読み込む（入力がないと永遠に待機する）；`--start-node`がない場合、タイトルが`Start`であるノードを探し、見つからない場合は0を返し、よって`run`はCIゲートではない（`ysc`バージョンのバージョンノートを参照）
   - カスタムグラフ：`validate_graph()` を `references/runner.md` から実行する。返り値に問題がないこと（ターゲットの欠落、出口を持たないノード、未宣言変数、到達不可能なノード）を確認する必要がある。
   - その後、選択肢を順番に選ぶスクリプトで各経路を1回ずつ実行する。

## パターン

### 1. エンジンに依存しない対話グラフ（データ、コードではない）

```json
{
  "start": "guard_intro",
  "vars": { "gold": 0, "gate_open": false },
  "nodes": {
    "guard_intro": {
      "speaker": "Guard", "line": "DLG_GUARD_001",
      "choices": [
        { "text": "DLG_OPT_BRIBE", "to": "bribe", "if": "gold >= 50",
          "set": { "gold": "gold - 50" } },
        { "text": "DLG_OPT_LEAVE", "to": "end" }
      ]
    },
    "bribe": {
      "speaker": "Guard", "line": "DLG_GUARD_BRIBED",
      "set": { "gate_open": true },
      "next": "end"
    },
    "end": { "end": true }
  }
}
```

`line`/`text` は **string-table IDs** (ローカライズ) であり、文字列そのものではない。`if` は選択肢を制御し、`set` は変数ストアを変更する。ゴールコストは *choice* に配置されているため、選択ごとに1回だけ支払われる。`bribe` ノードが再訪されても、コストは1回だけ支払われる。このため、`gate_open` はノードにイデマルト的に記録される。文字列 `set` 値は式として扱われるため、文字列リテラルには内側の引用符が必要：`"mood": "'angry'"`。このグラフを走査する完全なインタープリターは `references/runner.md` に存在する。その変数ストアは `vars` から開始され、実際の会話開始時にプレイヤーの保存された物語状態で初期化する。参照されるすべての変数を宣言するようにし、不明な名前が作成された場合に著作者のミスを暴露できる。

### 2. ランナーステップ（グラフ上の状態機械）

```gdscript
# Godot 4.7. The runner holds the current node and a variable store. Every line
# waits for the player: the UI calls choose() or the continue callback.
func goto(id: String) -> void:
    current = graph.nodes[id]
    apply_set(current.get("set", {}))
    if current.get("end", false):
        ui.close()
        return
    if current.has("line"):
        ui.show_line(current.get("speaker", ""), localize(current.line))
    if current.has("choices"):
        var shown = current.choices.filter(func(c): return eval_cond(c.get("if", "")))
        ui.show_choices(shown)            # only choices whose condition passes
    elif current.has("next"):
        var next_id: String = current.next
        ui.show_continue(func(): goto(next_id))   # advance when the player continues

func choose(choice: Dictionary) -> void:   # called when the player picks a choice
    apply_set(choice.get("set", {}))       # write on the transition (revisit-safe)
    goto(choice.to)
```

### 3. Ink — ノード、選択肢、変数による分岐（inkle）

```ink
// Ink: '*' = once-only choice, '+' = sticky. [bracketed] text shows only in the
// choice, not the printed result. '->' diverts; '-> END' stops the flow.
VAR gold = 60
-> guard_intro                    // the story starts at the top: divert into a knot

=== guard_intro ===
The guard blocks the gate.
* {gold >= 50} [Offer 50 gold]   "Here, take it."
    ~ gold = gold - 50
    The guard pockets it and steps aside. -> END
* [Leave]   You turn back. -> END
```

インクは各ノードが何回見られたかを記録しているため、`{visited_knot}` は組み込み条件である。変数はグローバル (`VAR`) または一時的 (`~ temp`) である。

### 4. Yarn Spinner — ノード、オプション、コマンド（Yarn-Spinner 3.x）

```yarn
title: GuardIntro
---
<<declare $gold = 60>>
<<declare $gate_open = false>>
Guard: You can't pass.
-> Offer 50 gold <<if $gold >= 50>>
    <<set $gold = $gold - 50>>
    Guard: ...fine. Go on through.
    <<set $gate_open to true>>
-> Leave
    Guard: Good choice.
===
```

ヤーンラインは `Speaker:` で開始可能であり、オプションは `->` を使用する。`<<set>>`/`<<declare>>` が `$variables` を管理し、`<<if>>` がオプションを制御し、`<<jump NodeName>>` がノード間を移動する。テキスト内での値の補間は `{$gold}` で行う。すべての変数は最初の使用前に宣言する必要がある。未宣言変数はコンパイルは可能だが、タイプ推論により初期値がゼロ／偽／空として設定され、警告が表示される。これは Yarn Spinner 2.x と同様の構文である。

## 注意事項

- **スクリプト内の表示文字列** に代わり、行番号を用いることでローカライズがリライトされる。Yarn は行に `#line:` ID をタグ付けする (`ysc tag` が追加する)。Ink は行番号を持たないため、自分でタグ付け (`#id:guard_01`) またはファイル全体を翻訳する必要がある。
- **再訪問可能なノードへのコスト** (`gold - 50` が `bribe` に存在) は、訪問ごとに再度支払われる。選択肢に配置するか、seenフラグで制御する。
- **Ink \`*` versus `+`.** `*` choices vanish after one use, so a looping hub menu built from `*` empties itself. Hub menus use sticky `+`.
- **インクの選択テキストが2回表示されたり、まったく表示されなかったりする.** `[brackets]` 内のテキストは選択肢にのみ表示される；それ以前のテキストは両方に表示され、それ以降のテキストは出力にのみ表示される。
- **インクの実行ループが選択後に停止する.** `ChooseChoiceIndex(i)` 関数呼び出し後、`Continue()`（または`ContinueMaximally()`）を再度呼び出す；選択されたブランチは、その呼び出しを実行するまで何も出力しない。
- **Yarn で宣言されていない変数は警告のみでコンパイルされる** および 0、false または "" で初期化され、タイポを隠す。`<<declare>>` すべてを処理する。
- **Yarn 2プロジェクトにYarn 3の構文を使用する** (`<<once>>`, `<<detour>>`, `when:`) ノードグループは "バージョン3以降が必要" というエラーを発生させる。`.yarnproject` ランタイムバージョンを確認する。
- **インク Unity インテグレーション 2.0** `.ink` を`InkFile`アセットとしてインポートする；過去に生成された`.json` `TextAsset`をロードしたコードは`new Story(inkFile.storyJson)`に変更する必要がある。
- **行き詰まり（Dead ends）** (次のノード、選択肢、終了ノードを持たないノード) は会話の進行を静かに停止させる。検証ステップがそれらをキャッチする。
- **ダイアログ表現に `eval()` を適用** データファイルおよびモードから任意のコードを実行する。白リスト評価器（ランナーの`evaluate`）を使用する。

## 参考資料

- `references/ink-and-yarn.md`：`.ink` または `.yarn` を読み書きまたはレビューする際に使用（並列構文、インクのウェブ機能、Yarn 3 の追加機能、実行時統合、ローカライズ）。
- `references/runner.md`：カスタムランナーの構築または修正時に使用（スキーマ、sandboxed `evaluate`、`DialogueRunner`、ローカライズ検索、`validate_graph`）。

## 関連 Skills

- `save-systems`：ナラティブ変数および見られたフラグを保持する。
- `godot-resources`, `unity-scriptableobjects`：ダイアログをエンジンデータとして保存する。
- `godot-ui-control`, `game-ui-ux`テキストボックス、ポートレート、および選択ボタン。
- `visual-novel`, `rpg`: このスキルを構成するジャンル。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- Ink 1.2.1 (2026年5月) および ink-unity-integration 2.0.0 (2026年7月)；`inklecate` がコンパイルエラー時にコード1で終了し、出力はデフォルトで`<name>.ink.json`に設定される（https://github.com/inkle/ink/releases、inklecate `CommandLineTool.cs`）。
- Yarn Spinner 3.3 (2026年11月)：コンパイラ3.3.2、Yarn Spinner for Unity 3.3.2、`ysc` 3.3.4 で `compile`、`run`、`tag` および `extract` を使用；3.3.0 から 3.3.4 まで `ysc run` が "Responder is null!" でクラッシュするが、`ysc` 3.2.2（.NET 9 ランタイムが必要）はスクリプトを正常に再生する。3.3以降、コンパイラに宣言が存在しない関数はコンパイルエラー（かつ古いバージョンの`.yarnproject`で警告）となる。カスタムディアログプレゼンターは必要なメソッドのみを上書きする（https://github.com/YarnSpinnerTool/YarnSpinner/releases）
  https://github.com/YarnSpinnerTool/YarnSpinner-Console,
  https://www.nuget.org/packages/YarnSpinner.Console).
- Yarn Spinnerエンジンの状況：Unity ステートブル；Godot GDScript エディション3.3.3、Early Access 3.3（Godot 4.6以降、標準または.NETビルド）；Godot C# エディションは作業中であり、公式サポートなし；UnrealはUE 5.7以降のプレリリースとしてリストされている（https://yarnspinner.dev, https://yarnspinner.dev/docs/changelog/godot-gdscript/）
  https://github.com/YarnSpinnerTool/YarnSpinner-Godot-GDScript,
  https://github.com/YarnSpinnerTool/YarnSpinner-Godot).
