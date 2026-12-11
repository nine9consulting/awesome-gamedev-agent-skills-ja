<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Roblox Studio MCP サーバー: ツールマップ

Studio MCP のツールがセッション中に利用可能（たとえば `list_roblox_studios` または `execute_luau`）である場合、またはそのツールをワークフローに組み込む計画がある場合にこの内容を参照してください。ツール名はStudioのリリースごとに変更されます。このリストは2026-11-11に確認されました。クライアントが表示しているツールと異なる場合は、クライアントの情報に頼ってください。

## 接続情報

- サーバーはスタジオに組み込まれており、MCP を stdio で使用する．ユーザーはアシスタント（… → マネージ MCP サーバー、または設定 → MCP サーバー）で *StudioをMCPサーバーとして有効化* を使用してサーバーをオンにする．クイックコネクトは Claude Code、Claude Desktop、Codex CLI、Cursor、Gemini CLI、VS Code および Antigravity をカバーする．
- Robloxの公式エージェントプラグイン(`Roblox/roblox-studio-agent-plugin`)は`roblox-get-started`スキルを提供しており、そのスキルによりStudioがインストールされ、接続されます。このプラグインがインストールされた場合、手動設定、サインイン、および「ツールが不足」の問題はこのプラグインに依頼してください。そうでない場合は、上記の手動手順をユーザーに提供してください。
- 各呼び出しには`studio_id`が必要です。まず`list_roblox_studios`を呼び出し、名前と場所IDで場所を選択してください。空リストはStudioが閉じられている、場所が開いていない、または設定がオフであることを意味します。
- 接続されたクライアントは、すべての開かれた場所を読み取り・編集できます。大きな編集を行う前に、ユーザーに保存またはバージョン公開を確認してもらう必要があります。スタジオから元に戻すことが可能な変更はすべてではありません。
- 外部クライアントは、ユーザーが変更できる1ゲームごとの **MCPの権限** に従って動作する（Studioの右下の **MCP** → **MCPの権限**、またはアシスタント → … → 設定）．外部クライアントは、公開されたゲームの場所を必要とし、`open_cloud_invoke` スコープ、アップロードフォルダ、DataStore/MemoryStore 呼び出し（`execute_luau` から）、**データの保存と読み込み** および HTTP 要求をゲートする必要がある．呼び出しを拒否された場合、欠落した権限を名前をつけてユーザーに伝える．その状況を補うことは決してしない．

## ラダーステップツール

| ラダーステップ | ツール |
|---|---|
| インベントリ | `search_game_tree`, `inspect_instance`, `script_search`, `script_grep`, `script_read` |
| 編集 | `multi_edit`（パスが新しい場合にスクリプトを作成）、`execute_luau`を`Edit`にインスタンス変更用に設定 |
| 実行 | `get_studio_state`, `start_stop_play`, `execute_luau` (`datamodel_type` `Edit`, `Client` または `Server`) |
| 証拠 | `get_console_output`, `screen_capture` |
| プレイヤー試験入力 | `character_navigation`, `user_keyboard_input`, `user_mouse_input`, `subagent`（タイプ`explore`, `playtest`) |
| アセット | `search_asset`, `insert_asset`, `generate_*` ツール plus `wait_job_finished` |
| ドキュメントと知識 | `http_get` (Roblox ドキュメントのみ)、`skill` (スタジオの内蔵スキル) |
| セーブ | `save_place` (File → Save と同じ、ダイアログなし) |

プラグインのREADMEはドキュメントページよりも多くのツールを提供しています（たとえば `list_skills`, `open_cloud_invoke`, `create_skill`）。クライアントが公開しているものを使う。

## スタジオ内蔵スキルの利用

これらは`skill`ツールを通じてアクセス可能です。スタジオのアップデートに合わせて更新されるため、ライブエディタ作業では優先し、このリポジトリのスキルは作成すべきものとカバーすべきものの判断に使う。

| 内蔵スキル | 使用用途 |
|---|---|
| `rbx-debug` | ブレークポイント、呼び出しスタック、ローカル変数を使用してプリントデバッグを代替 |
| `rbx-unit-test` | running ModuleScript テスト（Jest-LuaまたはTestEZを検出、フォールバックハーネスあり） |
| `rbx-device-simulator-lua` | デバイスプリセットの切り替えとUIをフォームファクターごとにキャプチャ |
| `rbx-perf-profiling`, `rbx-scene-analysis` | 実際のMicroProfilerおよびシーンコストデータ |
| `rbx-docs-search` | 現在のエンジンAPIページ |
| `rbx-configs-experimentation`, `rbx-instrument-analytics` | リアルタイム設定、A/Bテスト、分析イベント |

## 計画に考慮すべき制限

- `start_stop_play`は1つのソロクライアントを開始します。マルチクライアントチェックにはサーバーとクライアント（ユーザー）または`StudioTestService`プラグインハーネスが必要です。
- `multi_edit` と `execute_luau` は場所を直接変更する。手動作業と同じ規則を守る：真実のソース（スタジオで編集された Rojo シンクされたスクリプト）は、次の同期で上書きされるため、そのソースを編集し、作成されたインスタンスが見やすいようにし、実験を整理する。
- 挿入されたクリエイターストアモデルは独自のスクリプトを保持できる。その子孫を確認し、第三者コードと同様に保持する前に検証する。
- スタジオ・アシスタントのスキルは単一のマーカードファイルである。このリポジトリのスキルは `references/` を使用した外部エージェントに接続され、スタジオで動作するが、アシスタントに貼り付けることはできない。

## ソース

- `https://create.roblox.com/docs/studio/mcp`
- `https://create.roblox.com/docs/studio/mcp-open-cloud`
- `https://create.roblox.com/docs/assistant/skills`
- `https://github.com/Roblox/roblox-studio-agent-plugin`
