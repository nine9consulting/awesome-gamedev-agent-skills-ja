<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# ビジュアルノベル

ブランチ構造の形状とプレイヤーが期待する読みやすさを所有する。スクリプトランタイム（Ren'Py、Ink、Yarn Spinner）がステップを進めるが、このスキルはルート、フラグ、セーブ、読者向けシステムを決定し、それらをチェックする。

## 使いどころ

- ゲームは主にテキスト、キャラクター画像、背景、選択肢の読み込みで構成されている。
- ルートやエンディングの計画、感情システム、セーブ行動、バックログ、スキップや自動機能、またはすべてのエンディングが到達可能であることを確認する。

**使用しない場合：** で NPC の会話が別のジャンル内で使用可能（`dialogue-systems` でクエストを含む、`rpg` でクエストを管理）；Ink または Yarn の統合コード（`dialogue-systems`）；テキストボックスおよび選択メニューのウィジェット（`godot-ui-control`、`game-ui-ux`）。

## 作業手順

1. **エンジンを検索する。**レンパイ()`game/*.rpy`)、エンジンはすでにどこでもセーブ、ロールバック、履歴、スキップ、自動前進、テキスト速度を設定しており、画面や好みを再設定し、ルートや旗に手間をかける。 他の場所では、これらのシステムを §4-5 から構築してください。
2. **ルートマップを描画する** 以前の作成：共通ルート、ロックインポイント（通常は約1/3の位置）、各ルートの終着点、および、必要に応じて他のルートを終了させることでゲートされた真の終着点。各終着点に必要なフラグと閾値を記載する。
3. **スクリプトのサイズを調整する** の読者平均は約200～250語/分であり、1,000語は約4～5分、2時間のVNは約25,000～30,000語に相当する。読む5～15分ごとに意味のある選択や反応を提供し、重要な選択に対して少なくとも1行がその選択に反応するようにする。
4. **状態を追跡する** は一時的な決定や感情のカウンターとしてブール値を使用する。各ルートについて、選択が与える最大感情値を合計し、その閾値を下回るように設定する。ただし、選択をミスした場合の余裕を確保する。
5. **保存時に再開すると、正確なラインが表示される** すべてのフラグと、読んだテキストデータはすべてのセーブに共有される永続ストレージに保存（§4を参照）。
6. **確認する。** が適用される処理を実行し、出力を報告：
   - Ren'Py: `./renpy.sh <project> lint --error-code`（リンターバイのエラー時に終了1、スクリプトテストケースについては`./renpy.sh <project> test`（8.6.2以降は終了時に終了コード1を返し、失敗時には終了コード1を返す。旧バージョンは入力待ちになるが、`teardown`が`exit`を実行した場合を除く））
   - Ink: `inklecate -o story.json story.ink`（コンパイルエラー時に終了コード1を返す。単語数の計算については`inklecate -s story.ink`を別途実行する。この実行ではJSONを出力せず、破損したストーリーでも終了コード0を返す）その後、inkjsによる幅優先探索を実行：`Continue()`を`canContinue`で実行し、各選択肢で`state.ToJson()`を保存し、各分岐に対して`LoadJson()`と`ChooseChoiceIndex(i)`を実行し、各終了点で`currentTags`を収集する。終了行にタグを付ける（例：`# ending:      alice_good`）し、すべての計画された終了が現れるかを確認する。大きなスクリプトでは深さを制限し、状態を重複を削除する。
   - すべてのエンジン：保存、終了、読み込み時に、同じラインと選択肢が表示され、新規プロファイルではスキップを有効にし、初めて見ぬラインに停止するよう確認する。

## リーダー系システム

| システム | 既定値 | 補足 |
|--------|---------|-------|
| テキスト速度 | デフォルトで即時または高速、スライダーで調整可能 | Ren'Pyのデフォルト設定は即時実行（`preferences.text_cps = 0`） |
| スキップ | テキストのみを読み込み；選択肢や未表示行に到達するまで停止 | Ren'及：`preferences.skip_unseen = False` |
| 自動進捗 | 行の長さに応じて遅延が調整され、選択肢に停止 | Ren'及：`preferences.afm_time = 15` |
| 未読リスト | 100～200行、音声再生付き | Ren'Py：標準の`history`画面（`_history_list`、`config.history_length = 250`がデフォルトの`gui.rpy`において） |
| 保存 | 複数のセーブスロットがあり、サムネイル、日付、章番号、および即時保存が含まれる | 章開始時および選択肢前で自動保存 |
| ギャラリー | CG、音楽、終幕リストがすべてのセーブから解放される | Ren'Pyの`persistent`データ |

## パターン1: タイプライター風の表示がジャンプしない

```python
# Set the full text once, then reveal by visible-character count.
def show_line(speaker, text):
    name_label.text = speaker
    body.text = text                         # wrapping decided once, on the full text
    shown = 0.0
    while shown < visible_length(body) and not advance_pressed():
        shown += cps * frame_dt()
        body.visible_characters = int(shown)
        wait_frame()
    body.visible_characters = -1             # first press completes the line
    backlog.append((speaker, text)); seen.add(line_id)
    wait_for_advance()                       # second press moves on
```

Godot 4.7: `RichTextLabel.visible_characters` で `visible_characters_behavior = TextServer.VC_CHARS_AFTER_SHAPING`（デフォルトでは隠されたテキストを改行処理から除外しているため、単語が飛び出す）。Unity 6.3: `TMP_Text.maxVisibleCharacters`

## 注意事項

- **シーンの開始部からロードが再開される** → 保存時にのみチェックポイントまたはノード名が保存される。Inkは正確な位置を保存する`state.ToJson()`；Yarn Spinnerはノードのみ（参照§4）を復元する。
- **古いセーブデータがアップデート後に破損する** → 保存時にラインが移動または編集された。ラインに安定したIDを割り当て、リリースされたラベルを維持し、前のバージョンの保存ファイルを読み込むテストを行う。
- **Ren'Pyのフラグがロード時に保存されず、リセットされない** → `define` で宣言（定数用）に代わり、`default` を使う。ストーリー状態は `default` を使用する。
- **新しいテキストをスキップするとテキストが通過する** → 保存ごとにseen-textを保存するか、すべてをスキップする設定にする。すべてのセーブで共有される持続可能なデータに見られた行IDを保存する。
- **終盤が到達できない** → 選択肢が与える最大値を超える閾値、または一つの枝でフラグを設定し、別の枝で読み取る場合。reachability walk（ステップ6）を実行する。
- **選択肢が偽に感じられる** → 分岐は直ちにマージされ、反応が発生しない。各選択肢に対して、その後の行、スプライト、またはオプションのいずれかに少なくとも1つを支払う必要がある。
- **テキストが行間を飛び跳ねたり、原始的なタグが表示される** → レイアウトが文字列を切断する（パターン1）。
- **ブランチが爆発する** → 各選択肢ごとに完全に分離した木を構築する。分岐とマージを行い、行に変化をもたらすフラグを用意し、大きな決定に対して完全なルートを確保する。
- **テキストがコードや画像に組み込まれる** → トランスレーションパスがない。スクリプトや行IDをキーにしたテーブルに文字列を保持し、30% が長くなる可能性のあるテキストを残す。

## 参考資料

- `references/script-and-flow.md`：スクリプトデータモデルの設計、ルート構造の選定、フラグから終了論理を決定、保存可能なデータ（Ink、Yarn SpinnerおよびRen'Pyの詳細）、バックログ、スキップおよび自動動作、ステージング規則、ローカライズの実装時に読む。

関連：`dialogue-systems`（InkおよびYarnの実行環境）、`save-systems`（スロット、バージョン管理）、`game-ui-ux`と`godot-ui-control`（テキストボックス、選択肢、バックログ画面）、`audio-design`（音楽、声）、`prototype-fast`（まずテキスト形式で分岐マップをテストする）

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- Ren'Py 8.6.2 は現在の安定版（2026-11-26；8.6 は SDL3 に移動し、iOS、macOS およびモバイル GPU の最小要件を引き上げました）：https://www.renpy.org/latest.html。プレファレンスのデフォルト値（`text_cps = 0`、`afm_time = 15`、`skip_unseen = False`）：https://www.renpy.org/doc/html/preferences.html。`lint --error-code` および `test`：https://www.renpy.org/doc/html/cli.html；テスト終了ステータス：
  https://www.renpy.org/doc/html/testcases.html.
- inklecate はコンパイルエラー時に終了コード 1 を返します；`-s` はストーリーステータスのみを出力（JSON は出力せず、エラー時でも終了コード 0 を返す）（inklecate/CommandLineTool.cs で https://github.com/inkle/ink、ink 1.2.1）。
- inkjs 2.4.0 のタイプ定義：`Continue()`、`canContinue`、`currentChoices`、`currentTags`、`ChooseChoiceIndex()`、`state.ToJson()`、`state.LoadJson()`。
- Yarn Spinner for Unity 3.3.2 が最新リリース（2026-11-17、
  https://github.com/YarnSpinnerTool/YarnSpinner-Unity/releases/tag/v3.3.2);
  `DialogueRunner.Dialogue.CurrentNode`（参照 §4）はその中でも存在しています。
- 読み込み速度や単語/時間の数字は設計時の概算値です。
