<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# プロトタイプ・ファスト

プレイ可能なメカニズムを迅速に提供し、その開発価値を確認します。出力は、リポジトリに記録された**decision**（保持、殺去、または調整）であり、製品ではありません。エージェントは要件を書く、最小限の実装を行う、それをインストルメント化し、ユーザーにプレイを依頼し、ユーザーの報告が決定します。

## 使いどころ

- 1つのメカニズムや「もし何だったら」という仮説を検証する、あるいは1つの相互作用を短いスライスで確認する、実際の時間を使う前にアイデアをリスクを軽減する。

**対象外：**：期限と提出（`game-jam`）；レベルレイアウトおよびブローカスト（`level-design`）；配信（`steam-publish`、`itch-publish`）；検証された機能（エンジンまたはジャンルスキル）のプロダクションビルド

## 作業手順

1. **まず簡潔な要約を書く** から `prototypes/<idea>/BRIEF.md` (パターン1) までを確認し、ユーザーに1つの質問、核心動詞、保持と殺しのシグナル、時間制限を提示する。2つの質問は2つのプロトタイプを意味し、すべてをテストしたプロトタイプは結局何も決まらない。
2. **デフォルトは一時的なものにする。** 値をハードコードし、1ファイルで十分、アーキテクチャは不要。ユーザーがコードが成長すると言った場合に限り「保持」構造を選択する。プロトタイプが生産コードを装っていると腐敗し、最終コードベースに混入する。
3. **それを閉じ込める。** `prototypes/<idea>/` に組み込む（メインゲームがインポートしない別プロジェクトまたはフォルダ）または、一時的なブランチ上で構築する。
4. **すべての要素をグレイボックス化するが、動詞だけを除く。** ボックス、円、カプセル、エンジンのデフォルトフォント、音声は一切なく、1つのデバッグブイだけ。質問に依存しない部分については一切費やさない。
5. **問いをインストルメント化する。** ジャンプ高、スピード、タイミングウィンドウ、最初の成功までの時間といった評価値をもつデバッグHUDを描き、ファイルのトップにチューニング値を名前付き定数として公開し、再チューニングは1行の変更で完了する。
6. **まず自分自身で実行する** (検証) した後、**ユーザーにプレイしてもらう** を無説明で実行し、報告する：核心動詞を促されずに実行できたか、何分かかって、再プレイしたか、どこが違和感があったか。誰かが実際にプレイできる場合、ユーザーにその人を観察させ、同じように報告を求める。
7. **要約に反して判断を行う** を`BRIEF.md`に追加する：保持（本番プロジェクトでリライトをスケジュール）、殺し（学んだことの1行）、または再チューニング（1つの定数を変更し、再プレイ）。

## パターン

### 1. `BRIEF.md`

```text
QUESTION:   The one thing this must prove, ideally yes/no.
CORE VERB:  The single action the player repeats.
THROWAWAY:  yes (default) | no, because ...
TIMEBOX:    e.g. 60 min; stop when it ends, even if unfinished.
KEEP IF:    observable signal (see Pattern 3).
KILL IF:    observable signal.
RESULT:     <date> keep | kill | retune - evidence from the playtest
```

### 2. 動詞だけが現実（エンジンに依存しない擬似コード）

```text
const RUN_SPEED = 8.0, JUMP_VELOCITY = 12.0, GRAB_WINDOW = 0.15   # tune here

on update(dt):
    read_input()
    apply_core_mechanic(dt)                  # the only thing being tested
    draw_box(player)                         # a box, not a sprite
    draw_debug_hud(speed, airtime, window_hits, time_to_first_success)
    # enemies, menus, saves, audio, art: stubbed or absent
```

### 3. 保持、削除、または再調整

```text
KEEP when, with placeholder art:
  - a fresh player does the core verb on purpose within about 30 s, unprompted, and
  - they replay the loop without being asked.
KILL when:
  - the verb only feels good after it is explained, or
  - making it fun needs systems far beyond the prototype, or
  - art or levels are being added to avoid admitting the verb is flat.
RETUNE when one value is clearly off (too slow, window too tight): change it, play again.
```

## 確認

プロトタイプをユーザーに渡す前に、自分でこれらを実行してください：

1. コマンドラインから起動（エンジンの実行またはヘッドレスコマンド、または`127.0.0.1`上のローカルWebサーバー）し、ログやコンソールにエラーがない。
2. ループは完了する：開始、動詞を実行、成功または失敗、再開始。スクリプトによる入力またはエンジンが許容する短い自動実行で駆動してください。それ以外は1回だけプレイしてください。
3. デバッグHUDは概要に記載された値を表示し、予想通りに変化している
4. `git status`（またはインポート検索）では、`prototypes/<idea>/`以外の変更が見られず、メインゲームにインポートされていない
5. `BRIEF.md`には、ユーザーのプレイヤーテスト後にRESULT行が追加されている

## 注意事項

- **過度に早期に洗練する。** アート、メニュー、音声がフラットな動作を完成させ、審査を遅らせる。
- **殺しの基準がない。** 「kill if」が書かれていない限り、すべてのプロトタイプは「潜在能力がある」とされ、何一つ削除されない。コードに誰かが接続される前に、そのシグナルを決定する。
- **メカニクスではなくシステムを構築する。** インベントリ、セーブデータ、設定は問題ではない。それらをスタブとして作成する。
- **スパイクが最終製品になる。** 保持（keep）が実プロジェクトのリライトを許可し、プロトタイプコードやその前提条件のコピー＆ペーストは許可されない。
- **実際のコードベース内でプロトタイピングを行う。** それは実験と配信システムを絡め、削除するのに高コストを課す。
- **テストを行うのは作者だけ。** 作者はコントロールと意図を理解している。一人の未指導プレイヤーが2分で示す情報は、1時間の自発的なプレイより多いので、常にユーザーに報告を求めるべきである。

## 関連 Skills

- `game-jam`：期限内でのスコープの統制と提出の同じスコープ規則
- `level-design`：レベルのレイアウトに関する質問の場合に限る
- `game-feel`：ジュース（juice）は、動詞が証明された後にのみ
- エンジンコア（`godot-gdscript`、`phaser-core`、`love2d-core`、`unity-csharp-scripting`、...）：グレイボックス自体およびリライト後の保持バージョン
