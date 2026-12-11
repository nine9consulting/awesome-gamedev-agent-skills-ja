<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Defold コア

Defold ゲームの構造、ワイヤー、および検証：エディターリソースファイル、Lua スクリプトのライフサイクル、アドレッシングおよびメッセージ、実行時のスポーンおよびワールドロード、およびボブによるビルドおよび実行チェック。例は **Defold 1.14.1** をターゲットとしており、ボブ 1.14.1 でビルドされ、1.14.1 ヘッドレスエンジンで実行された。既存プロジェクトはその Defold バージョンを維持する（参照 [バージョン](#version)）。

## 使いどころ

- ゲームオブジェクト、コレクション、スクリプト、入力、メッセージ、スポーン、レベルロードの追加や修正時に使用する。Defold プロジェクト（ルートの`game.project`、`.collection`、`.go`、`.script`、`.gui_script`ファイル）において使用する場合や、ボブがリソースを欠落していると報告した場合。

***否定* を使用する場合：** プレーンな Lua や LÖVE プロジェクト（`love2d-core`）；GUI レイアウト、スプライト、タイルマップおよび物理的深さが参照例のポインタを超える；関連スキルで扱われるエンジンに依存しない設計。

## 作業手順

1. **最初に確認する.** `game.project` (`[bootstrap] main_collection`, `[input]    game_binding`, `[project] dependencies`) を読み、メインコレクションおよびリクエストに近いスクリプトを確認する。プロジェクトのフォルダ構成、ID名前、メッセージ名に従い、再構成しない。使用している Defold/Bob バージョン CI またはチームの設定を確認する。
2. **正しいファイルタイプを編集する.** ゲームオブジェクト (`.go`) はコンポーネントを保持し、コレクション (`.collection`) はゲームオブジェクトおよび他のコレクションを配置する。論理は `.script`（ゲームオブジェクト）、`.gui_script` (GUI) または共有 `.lua` モジュールに配置される。エディタファイルはプロトブローフテキスト：構造を維持し、`references/file-formats.md` の形状をコピーしてフィールドを予測しない。
3. **参照を確認する.** ラン `python scripts/check_defold_project.py <project-dir>` (このスキルフォルダに対して相対パス；Python 3.10+、Defold のインストール不要)。すべての `ERROR` を修正（欠落または誤ったケースの `/paths`、`game.project` パスにコンパイル済み `c` のサフィックスが含まれていない、`require` が存在しないファイル）。「警告」はまだ使用されていないファイル、未取得のライブラリ依存関係、実行時に読み込まれたファイルをカバー。終了コードが 0 になるまで繰り返す。
4. **ボブでビルドする.** `java -jar bob.jar --root . --variant headless --archive resolve    build` は JDK 25 およびプロジェクトの Defold バージョンに一致する `bob.jar` を必要とする。終了コードが 1 で `ERROR:` 行が表示された場合、参照が破損しているか Lua の文法エラー（ファイルと行番号）である。`references/file-formats.md` は生成ファイルを名前で特定するためのトレース方法を示す。
5. **実行する.** ビルドはゲームが正常に動作することを証明しない。タイムアウト (`references/build-and-run.md`) でヘッドレスバンドルを実行し、ログを読み取る：`ERROR:SCRIPT:` 行は Lua 実行時エラー、`ERROR:GAMEOBJECT:` 行は不正なアドレスまたはソケットの衝突。テストが終了したときに表示する行を必要とする；終了コードだけでは何一つ証明できない。ヘッドレスエンジンにはキーボード、マウス、画面がないため、入力、レンダリング、レイアウトの変更に関しては、ユーザーがゲームを実行（エディタ **プロジェクト ▸ ビルド** または参照から得られるデスクトップバンドル）し、見た内容を報告し、確認できなかった点を述べてもらう必要がある。

## パターン

### プロジェクトおよびリソースの参照

`game.project` はプロジェクトルートにある INI ファイルである。すべてのリソースパスはルート絶対パス (`/main/player.go`) である。`game.project` では **コンパイル済み** ファイルを名前付けしているため、ソースパスには `c` が付加される。

```ini
[bootstrap]
main_collection = /main/main.collectionc

[input]
game_binding = /input/game.input_bindingc
```

ボブは`game.project`から到達可能な部分のみを構築する。`/builtins/...` はエンジンとともに提供される。

### コレクション、ゲームオブジェクト、コンポーネント

コレクションはインスタンスを配置し、各インスタンスごとにスクリプトプロパティを上書きできる。ゲームオブジェクトはファイルコンポーネントおよび埋め込みコンポーネント（エスケープされた`data:`文字列）をリストアップする。完全に検証されたファイルは`references/file-formats.md`に存在する。

```text
# main.collection (excerpt): place player.go and override its script's speed
instances {
  id: "player"
  prototype: "/main/player.go"
  component_properties {
    id: "player"
    properties { id: "speed" value: "250.0" type: PROPERTY_TYPE_NUMBER }
  }
}
```

### スクリプトライフサイクル、`self`およびプロパティ

```lua
go.property("speed", 200)                   -- top level only, literal default; editable per instance

local LEFT = hash("left")                   -- hash ids once, not every frame
local RIGHT = hash("right")
local FIRE = hash("fire")

function init(self)
	msg.post(".", "acquire_input_focus")    -- no focus, no on_input calls
	self.held = {}                          -- per-instance state lives on self
end

function update(self, dt)
	local dir = (self.held[RIGHT] and 1 or 0) - (self.held[LEFT] and 1 or 0)
	if dir ~= 0 then
		local pos = go.get_position()
		pos.x = pos.x + dir * self.speed * dt    -- dt-scaled: same speed at any frame rate
		go.set_position(pos)
	end
end

function on_input(self, action_id, action)
	if action_id == LEFT or action_id == RIGHT then
		if action.pressed then self.held[action_id] = true
		elseif action.released then self.held[action_id] = nil end
		return true                         -- consumed: listeners lower on the stack skip it
	elseif action_id == FIRE and action.pressed then
		factory.create("#bulletfactory", go.get_position(), nil,
			{ velocity = vmath.vector3(0, 600, 0) })
		return true
	end
end

function final(self)
	msg.post(".", "release_input_focus")
end
```

コールバック: `init`, `final`, `fixed_update`, `update`,  `late_update`(すべての後で) `update`レンダリング前に、 `on_message`, `on_input`, `on_reload`. ゲームオブジェクト間の更新順序は明記されていません。  `fixed_update`1フレームあたり0.N回を実行します `[engine] fixed_update_frequency`; 設定  `[physics] use_fixed_timestep = 1`物理学も同じペースでステップアップし、そこに物理主導のコードを置いた。  `self`userdata は、フィールドを格納するが、  `pairs(self)`そして  `pprint(self)`機能しないでください。 プロパティ型:数値、ブール値、ハッシュ、 `msg.url`, `vmath.vector3`/`vector4`, `vmath.quat`などのリソース `resource.atlas("/main/main.atlas")`および(1.13.2以降)文字列。

### 入力バインディングと入力スタック

`.input_binding` はデバイスをアクション名にマッピングする (`key_trigger`, `mouse_trigger` および ゲームパッド、タッチ、テキストトリガー)。フォーカスを取得したすべてのコンポーネントが入力スタックに配置され、最後に取得したものが最上位にあり、最初に入力を受け取る。`on_input` から `true` を返すことでそのスタックを停止させ、これはパウスメニューがゲームプレイの入力を受け取らせる仕組みである。キー操作は `pressed` および `released` を報告する；保持中のキーは上記の通り自分で追跡する。1.14.1 以降、`action.source` はハッシュ（`mouse`, `touch`, `keyboard`, `gamepad`, `text`, `accelerometer`）であり、実際のマウスクリックとタッチでシミュレートされたクリックを区別できる。

### アドレスとメッセージ

URL は `[socket:][path][#fragment]` である: `"."` はこのゲームオブジェクト、`"#"` はこのコンポーネント、`"#sprite"` は兄弟コンポーネント、`"enemy#ai"` は相対オブジェクト、`"/manager#controller"` は絶対オブジェクト、`"main:/loader#loader"` は別のワールドにあるオブジェクト。コレクションは名前空間を生成するため、文字列 ID は送信者のコレクションに対して相対的に解決され、プリハッシュされた ID は常に絶対である。

```lua
msg.post("/manager#controller", "enemy_spotted", { id = go.get_id() })

function on_message(self, message_id, message, sender)
	if message_id == hash("enemy_spotted") then
		print("from", sender, "id", message.id)
	end
end
```

メッセージはフレームの後半でキューされ、ディスパッチされる。キューは 2 KB まで制限される。悪いアドレスは `ERROR:GAMEOBJECT: Instance '/x' could not be found when dispatching message` をログ出力する。

### ファクトリーやコレクションファクトリーや

```lua
-- factory component "#bulletfactory" -> one game object; properties override go.property values
local id = factory.create("#bulletfactory", pos, nil, { velocity = vmath.vector3(0, 600, 0) })

-- collectionfactory component "#wavefactory" -> table of collection ids -> new instance ids
local ids = collectionfactory.create("#wavefactory", vmath.vector3(480, 500, 0))
local leader = ids[hash("/leader")]         -- e.g. hash: [/collection0/leader]
go.delete(ids, true)                        -- later: delete them and their children
```

位置と回転はスポーンされたオブジェクトのものにデフォルトする。`go.delete()` はフレーム終了時に効果を発揮する。コレクションファクトリーのインスタンスプロパティは ID でキーを設定する: `{ [hash("/leader")] = { hp = 5 } }`。

### コレクションプロキシ（別の世界を読み込む）

```lua
-- excerpt from the loader script; the collection's "#levelproxy" component is a collectionproxy
function init(self)
	msg.post(".", "acquire_input_focus")        -- else the loaded world gets no input
	msg.post("#levelproxy", "async_load")       -- or "load"
end

function on_message(self, message_id, message, sender)
	if message_id == hash("proxy_loaded") then
		msg.post(sender, "init")
		msg.post(sender, "enable")
	elseif message_id == hash("level_done") then
		msg.post("#levelproxy", "unload")       -- disables and finalizes first
	elseif message_id == hash("proxy_unloaded") then
		-- safe to load the next level here
	end
end
```

読み込まれたワールドのソケットが **読み込んだコレクションファイルの `name:`** であるため、そのスクリプトは `msg.post("main:/loader#loader", ...)` を返し、自身のURLは `level1:/level#level` を読み取る。`set_time_step { factor = 0, mode = 0 }` はプロキシワールドを一時停止する。

## バージョン

`game.project` にはエンジンバージョンキーが存在しない。Defold エディタまたは `bob.jar` でプロジェクトが構築されたバージョン（CI はしばしばリリース sha1 を固定）を使用し、`library.defold_min_version` がプロジェクトがライブラリの場合に使用する。`java -jar bob.jar --version` はバージョンと sha1 を出力する。そのバージョンを維持し、指示がない限り移行しない。

## 注意事項

- **ボブ: `the bootstrap.main_collection '/main/main.collectio' can't be found`** → 設定にコンパイルサフィックスがなく、ボブが最後の文字を削除した。`/main/main.collectionc` を書く（`input.game_binding` → `.input_bindingc` も同様）。
- **ボブ: `ERROR: build/default/_generated_….factory:0: the prototype '/main/x.go' can't be   found`** → ある `.go` に埋め込まれたコンポーネントが存在しないファイルを指している。引用されたパス（`/main/x.go`）をソースコードで検索する。生成された名前ではなく、チェックツールを実行する。
- **`on_input` は決して発火しない** → オブジェクトが `acquire_input_focus` を送信していない。アクション名がバインディングと異なる、`input.game_binding` が別の場所を指している、またはスタック上の上位のリスナーが `true` を返している。
- **プロキシで読み込まれたレベル内の入力が死んでいる** → ゲームオブジェクトがコレクションプロキシを保持しているものの、入力フォーカスを取得していない。
- **`already a socket with the same name` およびプロキシは `proxy_loaded` を送信しない**読み込みされたコレクション  `name:`既に読み込まれた世界に等しい(どちらも往々にしている)  `"main"`または `"default"`) すべてのプロキシされたコレクションにユニークな名前を付けましょう。
- **`fixed_update`は実行されない** → `[engine] fixed_update_frequency`は0（デフォルトは60）です。物理演算でも`[physics] use_fixed_timestep = 1`を設定してください。マニュアルでは両方を設定する必要があるとされています。
- **`module 'modules.util' not found`は実行時においてボブが成功したにもかかわらず実行されない** → 2つのスペルで同じファイルが必要です（1つの場所で`require "modules/util"`、別の場所で`require "modules.util"`）。エンジンは最初に読み込まれた名前でモジュールファイルを登録するため、別のスペルはスクリプトが読み込まれたときに失敗します。プロジェクトルートからのドットパスを使用してください。`require "modules.util"`は`/modules/util.lua`です。
- **HTML5のビルドでは、古いWebGL1デバイスでは黒画面またはシェーダーのエラーが表示され、1.14.1に移行後はその問題が解消される** → 1.14.1 のコンパイルが停止しました GLES 2.0 / WebGL 1 シェーダーがデフォルトで使用されます。ゲームがその環境で動作する必要がある場合、`[shader] exclude_gles_sm100 = 0` を `game.project` に設定してください。
- **ボブはすぐに`UnsupportedClassVersionError … class file version 69.0`で失敗する** → Bob 1.14.x は Java 25 を必要とします；古い JDK が `PATH` に存在します。
- **`tostring(id)`が`hash: [<unknown:…>]`を出力する** → ハッシュはデバッグビルドにおいてのみソーステキストを保持します。ハッシュを比較し、その文字列を比較しないでください。
- **2番目のエンジンが`Failed to initialize Remotery`をログ出力する、またはテスト実行が終了しない** → デバッグエンジンはエンジンサービス（コマンドラインから開始時にポート 8001）、ログサーバー、プロファイラーポートを開き、`sys.exit` が行われない限り永遠に待機します。一度のエンジン実行を実行し、常にタイムアウトを設定してください。

## 参考資料

- 読む  `references/file-formats.md`エディターファイルの手書きや修復を行う前、またはボブのエラーが生成されたファイルに名前を付ける場合:確認済み mミニマル `game.project`, `.collection`, `.go`, `.atlas`,  `.input_binding`スクリプトファイル、およびエラーをソースに追跡する方法。
- 読む  `references/build-and-run.md`ビルド、バンドル、またはスモークテスト時:Java  `bob.jar`ダウンロード、ボブのコマンド、プラットフォーム、バリエーション、タイムアウトやログチェック、ポート、手動ポインタによるヘッドレススモークテスト GUIスプライト、タイルマップ、および衝突オブジェクト。
- リソースファイルを編集した後（ワークフローのステップ3）に`scripts/check_defold_project.py`を実行する；`--help`はすべてのチェックをリストする。

## 関連 Skills

- `input-systems` — Defoldのバインディングに加えて、再バインディング、ゲームパッドサポートおよびバッファリングを提供。
- `game-ui-ux` — HUD とメニュー設計を用いて GUI シーンおよび `.gui_script` を構築する。
- `physics-tuning` — 固定ステップと衝突判定のチューニングを衝突オブジェクトに適用。
- `camera-systems` — フォロー／デッドゾーンロジック、通常は `late_update` に適用される。
- `save-systems` — サーバーフォーマットおよびスロット；Defold の `sys.save`／`sys.load` とペアで使用。
- `game-feel` — `go.animate` とタイマーから構成されたジュース。
- `platformer`、`level-design` — ジャンルおよびレイアウトのガイドラインがこのスキルに紐づく。
- `love2d-core` — このカタログにおける他の Lua エンジン、LÖVE プロジェクト向けに使用。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- Defold 1.14.1 は 2026-11-10 にスタビリティリリース（SHA1 `ee283d4dad9fa451dd6399d83602e1dc25133681`）となった；1.14.0 は 2026-10-12 にリリースされた。
- 1.14.1 でこのスキルに影響を与える変更：GLES 2.0 / WebGL 1 シェーダーがデフォルトで除外（`[shader] exclude_gles_sm100` が 1 に変更）、`action.source` における `on_input`、およびデバッグ・ヘッドレスエンジンは起動時にエンジンサービスに OpenAPI URL を出力する。
- Bob 1.14.1 は OpenJDK 25（クラスバージョンは 69）を必要とする。
- 参照例プロジェクト（プレイヤー、ファクトリー、コレクションファクトリー、プロキシロードされたレベル）における煙のバンドルおよび引用されたビルドおよび実行エラーは、ボブ 1.14.1 で再構築され、Linux x86_64 上の 1.14.1 `dmengine_headless` で実行された。`action.source` は実行されなかった（ヘッドレスエンジンには入力がない）；これはリリースノートから来ている。
- 出典: [stable info.json](https://d.defold.com/stable/info.json), [1.14.1 release](https://github.com/defold/defold/releases/tag/1.14.1), [1.14.1リリースノート（ベータ後）](https://forum.defold.com/t/defold-1-14-1-beta/83389), [GLES 2.0 デフォルト変更（PR #13543）](https://github.com/defold/defold/pull/13543), [Bob manual](https://defold.com/manuals/bob/).
