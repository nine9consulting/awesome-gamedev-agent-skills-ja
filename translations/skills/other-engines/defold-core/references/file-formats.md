<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Defold ファイル形式 (1.14.1)

以下のすべてのファイルは、ボブが1.14.1で構築した小さなプロジェクト (`--variant headless`) および1.14.1のヘッドレスエンジンが実行したものである。それは、工場からプレイヤーが移動し弾を撃つもの、コレクション工場をスポーンさせ、コレクションプロキシを通じてレベルをロードするローダーである。編集ファイルを手動で書く必要がある場合は、これらの形状をコピーし、編集器が利用できる場合はそれを生成させてください。

## コンテンツ

- [game.project](#gameproject) と [.input_binding](#input_binding)
- [.collection](#collection): インスタンス、埋め込まれたインスタンス、ネストされたコレクション、子要素、プロキシロードされたコレクション
- [.go](#go): ファイルおよび埋め込まれたコンポーネント、ファクトリ、プロキシ
- [.atlas](#atlas) と [スクリプト](#scripts)
- [ビルドエラーが指し示す場所](#where-build-errors-point): 生成ファイルのエラーをトレース

編集ファイルはprotobufテキスト形式である。表示されていないフィールドはデフォルト値を保持し、`#` はコメントを開始し、編集器が書くフィールド順序はボブにとって無関係である。スキーマは、`*_ddf.proto` ファイルにある Defold エンジンソース内にあるものである。

```text
game.project
input/game.input_binding
main/main.collection      main/player.go   main/player.script
main/main.atlas           main/bullet.go   main/bullet.script
main/loader.go            main/loader.script        main/check.script
main/wave.collection      main/enemy.go
levels/level1.collection  levels/level.script
```

## game.project

INIプロジェクトルートで、正確に名前が付けられているファイル。 `game.project`. パスはコンパイルしたファイルの名前を「トレイリング」と名付けます `c`) なし  `[bootstrap]`鍵  Defold求める `/logic/main.collectionc`;なし  `[input]`使用します `/input/game.input_bindingc`.

```ini
[project]
title = Defold Core Example

[bootstrap]
main_collection = /main/main.collectionc

[input]
game_binding = /input/game.input_bindingc

[physics]
use_fixed_timestep = 1

[engine]
fixed_update_frequency = 60
```

ライブラリ依存関係は `dependencies#0 = https://…/archive.zip`, `dependencies#1 = …` としてリストされている。ボブの `resolve` コマンドがそれらを `.internal/lib/` に取得する。実行時において、任意の設定を `sys.get_config_string("project.title")` で読み取ることができる。

## .input_binding

```text
key_trigger {
  input: KEY_LEFT
  action: "left"
}
key_trigger {
  input: KEY_RIGHT
  action: "right"
}
key_trigger {
  input: KEY_SPACE
  action: "fire"
}
mouse_trigger {
  input: MOUSE_BUTTON_LEFT
  action: "touch"
}
```

`/builtins/input/all.input_binding` は簡易テスト用に存在する。ゲームは自らのバインディングを所有すべきである。

## .collection

ゲームオブジェクトファイルのインスタンス、埋め込みインスタンス、ネストされたコレクション、およびインスタンスごとのスクリプトプロパティオーバーライドがある。コレクションがプロキシを通じてロードされたとき、`name` はソケットとして機能するため、すべてのプロキシされたコレク及にユニークな名前が必要である。

```text
name: "main"
instances {
  id: "player"
  prototype: "/main/player.go"
  position {
    x: 480.0
    y: 120.0
  }
  component_properties {
    id: "player"                 # id of the script component inside player.go
    properties { id: "speed" value: "250.0" type: PROPERTY_TYPE_NUMBER }
  }
}
instances {
  id: "loader"
  prototype: "/main/loader.go"
}
embedded_instances {
  id: "check"                    # a game object defined inline; here it holds one script
  data: "components {\n  id: \"check\"\n  component: \"/main/check.script\"\n}\n"
}
collection_instances {
  id: "decor"
  collection: "/main/wave.collection"
  position {
    x: 100.0
    y: 400.0
  }
}
scale_along_z: 0
```

ネストされたコレクション内のIDはそのIDでプレフィックスされる。`decor` 内の `leader` オブジェクトは `/decor/leader` である。子オブジェクトは親インスタンスに `children: "child_id"` で接続される。

```text
name: "wave"
instances {
  id: "leader"
  prototype: "/main/enemy.go"
  children: "wingman"
}
instances {
  id: "wingman"
  prototype: "/main/enemy.go"
  position {
    x: 64.0
  }
}
scale_along_z: 0
```

プロキシによって読み込まれる埋め込みインスタンスのみを保持するコレクション：

```text
name: "level1"
embedded_instances {
  id: "level"
  data: "components {\n"
  "  id: \"level\"\n"
  "  component: \"/levels/level.script\"\n"
  "}\n"
  ""
}
scale_along_z: 0
```

## .go

`components` リファレンスコンポーネントファイル（ここではスクリプト）；`embedded_components` はコンポーネント自体のファイルをエスケープされた文字列として持ち、隣接した引用符の行に分割されている。

```text
components {
  id: "player"
  component: "/main/player.script"
}
embedded_components {
  id: "sprite"
  type: "sprite"
  data: "default_animation: \"blob\"\n"
  "material: \"/builtins/materials/sprite.material\"\n"
  "textures {\n"
  "  sampler: \"texture_sampler\"\n"
  "  texture: \"/main/main.atlas\"\n"
  "}\n"
  ""
}
embedded_components {
  id: "bulletfactory"
  type: "factory"
  data: "prototype: \"/main/bullet.go\"\n"
  ""
}
```

ローダーオブジェクトは他の2つのスポーンコンポーネントを保持しています。

```text
components {
  id: "loader"
  component: "/main/loader.script"
}
embedded_components {
  id: "levelproxy"
  type: "collectionproxy"
  data: "collection: \"/levels/level1.collection\"\n"
  ""
}
embedded_components {
  id: "wavefactory"
  type: "collectionfactory"
  data: "prototype: \"/main/wave.collection\"\n"
  ""
}
```

古いスプライトデータの使用  `tile_set: "/main/main.atlas"`代わりに  `textures`ブロック;プロジェクトがすでに使用している形式はそのままにしておく。

## .atlas

```text
images {
  image: "/builtins/graphics/particle_blob.png"
}
animations {
  id: "blob"
  images {
    image: "/builtins/graphics/particle_blob.png"
  }
  playback: PLAYBACK_LOOP_FORWARD
  fps: 8
}
```

スプライトの`default_animation`はそのアタス内の画像（拡張子を除いたファイル名）またはアニメーションIDを指定します。

## スクリプト

プレイヤーのファクトリーによって`velocity`オーバーライドされた`bullet.script`でスポーンされます。

```lua
go.property("velocity", vmath.vector3(0, 400, 0))
go.property("lifetime", 1.5)

function update(self, dt)
	go.set_position(go.get_position() + self.velocity * dt)
	self.lifetime = self.lifetime - dt
	if self.lifetime <= 0 then
		go.delete()                         -- deletes this game object at the end of the frame
	end
end
```

プロキシロードされた世界内部にある`level.script`はメイン世界に報告します。

```lua
local LEVEL_DONE = hash("level_done")

function init(self)
	self.time = 0
	print("level init", msg.url())          -- url: [level1:/level#level]
end

function update(self, dt)
	self.time = self.time + dt
	if self.time >= 0.5 and not self.reported then
		self.reported = true
		msg.post("main:/loader#loader", LEVEL_DONE, { seconds = self.time })
	end
end
```

共有コードは`.lua`モジュールに配置され、プロジェクトルートからドットパスで読み込まれます：`local util = require "modules.util"`が`/modules/util.lua`を読み込みます。

実行が順番に表示した結果は、`wave leader hash: [/collection0/leader]`、`level init url: [level1:/level#level]`、`level done after 0.5…`、`level unloaded`です。

## ビルドエラーが指し示す場所

ボブは参照エラーの際にソースファイルと行番号0を名前付けしている:

```text
ERROR: game.project:0: '…the bootstrap.main_collection '/main/main.collectio' can't be found'
ERROR: main/probe.script:0: '…the Lua module '/modules/nothere.lua' can't be found'
ERROR main/main.atlas:0 Resource 'main/images/missing.png' is not created
```

埋め込みコンポーネントの場合、ボブはそのファイルを保持する`.go`ではなく、生成されたファイルを報告します。

```text
ERROR: build/default/_generated_c1d664c47a440ab4.factory:0: '…the prototype '/main/missing.go' can't be found'
```

生成された名前はソースに存在しません。メッセージ内の引用パス（`"/main/missing.go"`、埋め込みデータ内では`\"/main/missing.go\"`と記述）を検索するか、`scripts/check_defold_project.py`を実行し、`.go`ファイルと行を報告します。

欠落したリソースプロパティ（`go.property("art", resource.atlas("/main/nope.atlas"))`）は、`SEVERE`スタックトレース行にのみ表示されます：`Resource '/main/nope.atlas' referenced from script resource property 'art' does not exist`。
