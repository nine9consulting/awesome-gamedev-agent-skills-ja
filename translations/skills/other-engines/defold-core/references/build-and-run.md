<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Bob でビルド・実行（Defold 1.14.1）

ボブ (`bob.jar`) は Defold のコマンドラインビルダー。ここに記載されているすべての処理は、ボブ 1.14.1 (sha1 `ee283d4dad9fa451dd6399d83602e1dc25133681`) と OpenJDK 25 を Linux x86_64 で実行されたものであり、コマンド、フラグ、エラーメッセージはそれらの実行結果または公式 [Bob manual](https://defold.com/manuals/bob/) および [自動テスト手動](https://defold.com/manuals/automated-testing/) から引用されたもの。

## コンテンツ

- [ツールを取得](#get-the-tools): Java, `bob.jar`, バージョンチェック
- [コマンド](#commands)ビルド、バンドル、レポート、プラットフォーム、バリエーション、 `--settings`
- [ランニングゲームをSmokeテストする](#smoke-test-a-running-game): テストブートストラップ、タイムアウトで実行し、ログを評価
- [ポートと並列実行](#ports-and-parallel-runs)
- [コアを超えて](#beyond-the-core): GUI, スプライト、タイルマップ、物理設定マニュアル

## ツールを取得

- **Java:** Bob 1.14.x は OpenJDK 25 を必要とする。Java 21ではすぐに `UnsupportedClassVersionError … class file version 69.0` で失敗する
- **bob.jar:** がプロジェクトで使用される。現在の安定版情報は [d.defold.com/stable/info.json](https://d.defold.com/stable/info.json) にあり（バージョンとsha1）。バージョンからダウンロードは GitHub のリリースアセット（`https://github.com/defold/defold/releases/download/1.14.1/bob.jar`）から、またはsha1から（`https://d.defold.com/archive/stable/<sha1>/bob/bob.jar`）で行う。
- **確認する:** `java -jar bob.jar --version` はバージョン、SHA1、チャンネルを表示する

## コマンド

Bob は次のコマンドを順に実行する：`resolve`（`.internal/lib/` にライブラリ依存関係を取得）、`clean`、`distclean`、`build`、`bundle`

```sh
# Build only: compiles everything reachable from game.project into build/default
java -jar bob.jar --root . --variant headless --archive resolve build

# Desktop bundle (release)
java -jar bob.jar --root . --archive --platform x86_64-linux --variant release \
  --bundle-output ../dist resolve distclean build bundle

# Machine-readable report of what was built
java -jar bob.jar --root . --archive --build-report-json ../report.json resolve build
```

- プラットフォーム：`x86_64-linux`、`arm64-linux`、`x86_64-win32`、`x86_64-macos`、`arm64-macos`、`arm64-ios`、`arm64_sim-ios`、`armv7-android`、`wasm-web`
- バリエーション：`release`（`--variant` が省略されたときのデフォルト）、`debug`、`headless`（グラフィックスデバイスなし）。`--variant debug` を明示的に指定することでデバッグバンドルを生成可能
- `bundle`ニーズ  `--archive`そして `--platform`.  `--bundle-output`必ず  **外部**このプロジェクトは  `build/`フォルダー、またはボブが停止する `Folder '…/build' in the project folder can't   be used for bundling as this folder is reserved for Defold build system`.
- `--settings file.settings` は `game.project` キーを上書き（複数のファイルが左から右へ適用される）。テスト用のブートストラップでは `game.project` を編集するのではなく、この機能を使用する
- バンドルは`project.title`というフォルダ名で作成され、実行ファイル名はタイトル名からスペースを除いた`Defold Core Example/DefoldCoreExample.x86_64`と呼ばれる。
- ビルドエラー時にボブが1を終了する。有用な行は`ERROR`から始まり、Javaスタックトレースは`SEVERE`行続く。生成ファイル名を含むエラーは、`SKILL.md`にリンクされているファイルフォーマットリファレンスで追跡される。

## ランニングゲームをSmokeテストする

ビルドはリソースがコンパイルされたことを証明するだけで、スクリプトが実行されたことを意味しない。プロジェクトにテストブートストラップを用意し、プロキシを介して実際のメインコレクションを読み込み、しばらく実行し、マーカーを出力して終了させる。以下の3つのファイルとコマンドは、示されたように実行された。

`test/smoke.settings`:

```ini
[bootstrap]
main_collection = /test/smoke.collectionc
```

`test/smoke.collection`:

```text
name: "smoke"
embedded_instances {
  id: "smoke"
  data: "components {\n"
  "  id: \"smoke\"\n"
  "  component: \"/test/smoke.script\"\n"
  "}\n"
  "embedded_components {\n"
  "  id: \"game\"\n"
  "  type: \"collectionproxy\"\n"
  "  data: \"collection: \\\"/main/main.collection\\\"\\n\"\n"
  "  \"\"\n"
  "}\n"
  ""
}
scale_along_z: 0
```

`test/smoke.script`:

```lua
-- Smoke-test bootstrap: loads the real main collection, lets it run, then exits.
go.property("seconds", 2)

local PROXY_LOADED = hash("proxy_loaded")

function init(self)
	msg.post(".", "acquire_input_focus")
	msg.post("#game", "load")
	self.time = 0
end

function update(self, dt)
	self.time = self.time + dt
	if self.time >= self.seconds then
		print("SMOKE done")
		sys.exit(0)
	end
end

function on_message(self, message_id, message, sender)
	if message_id == PROXY_LOADED then
		msg.post(sender, "init")
		msg.post(sender, "enable")
	end
end
```

メインコレクションの`name`は`smoke`と異なる必要がある。なぜなら、両世界が同時にロードされるためである。

```sh
java -jar bob.jar --root . --settings test/smoke.settings --platform x86_64-linux \
  --variant headless --archive --bundle-output ../smoke-bundle resolve build bundle
timeout 30 "../smoke-bundle/Defold Core Example/DefoldCoreExample.x86_64" > run.log 2>&1
grep -q "SMOKE done" run.log && ! grep -q "ERROR:" run.log && echo PASS
```

実行結果をログで判断し、終了ステータスだけでは判断しない:

- コールバック内で発生したLuaエラーは `ERROR:SCRIPT: main/x.script:8: attempt to index …` を表示し、トレースとエンジン **継続して実行** を出力する。タイムアウトがない場合、テストは停止し、タイムアウトがある場合、タイムアウトの状態（GNU `timeout` で124）で終了する
- メインコレクションが作成できない場合（たとえば`require`がロード時に失敗する場合）は、`ERROR:GAMEOBJECT: Could not instantiate game object from prototype …`後に1を終了する。
- 悪質なメッセージターゲットやプロキシの衝突は`ERROR:GAMEOBJECT:`行をログに記録するが、ゲームは停止しないので、明示的にチェックする必要がある。
- エラーはstderrに記録され、バッファリングされず、stdoutは1フレームごとにフラッシュされるため、マージされたログでは`ERROR:`行が別の行の途中に開始される可能性がある。`ERROR:`をどこかに検索する必要がある（あるいはstderrを別ファイルに書き出し、そのファイルを確認する）。
- 多くのアサーションに対して、1つの構造化された行を1つの結果ごとに表示し（自動テストマニュアルでは`TEST {json}`のようなプレフィックスを推奨）、最終行が欠落している場合にテストを失敗させる。

バンドルがなければ、ヘッドレスエンジンバイナリはプロジェクトルートからシンプルなビルドを実行できる（`build/default/game.dmanifest`をロードする）。公式マニュアルではこのバイナリが記載されていないが、`bob.jar`の隣に`https://d.defold.com/archive/stable/<sha1>/engine/x86_64-linux/dmengine_headless`として公開されている。ドキュメント化されたパスが必要な場合は、ヘッドレスバンドルを優先する。

## ポートと並列実行

コマンドラインから開始したデバッグまたはヘッドレスエンジンは、ポート8001でエンジンサービスを開く(1.14.1以降、1をログに記録する)  `OpenAPI: http://…:8001/openapi.json`そのサービスを説明する行。エディタで始まるエンジンに動的に割り当てられたポートが割り当てられるので、  `Engine service started on port …`ランダムポート上のログサーバーとリモートプロファイル()`ws://127.0.0.1:17815`) 2台目のエンジンが同時に記録された `ERROR:PROFILER: Failed to initialize Remotery`. テストごとに1つのエンジンを1つ実行し、常にタイムアウトの下で、次の走行前にエンジンが終了していることを確認してください。

## コアを超えて

ヘッドレスエンジンは入力デバイスを持たず、描画も行わないため、入力、描画、レイアウトに関してはユーザーがエディタ(**プロジェクト ▸ ビルド**)またはプラットフォーム用のデバッグバンドル(`--platform x86_64-win32 --variant debug`)を実行し、その結果を報告する必要があります。以降のサブシステムについては、公式マニュアルを参照してください。

- GUI シーンと`.gui_script`: [GUI](https://defold.com/manuals/gui/) — GUI スクリプトは`gui.*`関数を使用し、`go.*`に代わって入力フォーカスを取得します。
- スプライトおよびフィップブック: [スプライト](https://defold.com/manuals/sprite/) および [アタス](https://defold.com/manuals/atlas/); `sprite.play_flipbook("#sprite", "run")` でアニメーションを再生
- タイルマップ: [タイルマップ](https://defold.com/manuals/tilemap/) および [タイルソース](https://defold.com/manuals/tilesource/).
- 衝突オブジェクトおよび物理メッセージ: [物理学](https://defold.com/manuals/physics/); 固定タイムステップで物理処理を行うのは `fixed_update`.
- これらのトピックに関してエンジンに依存しない設計：`SKILL.md`に記載されている関連スキル。
