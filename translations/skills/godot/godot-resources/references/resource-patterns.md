<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# リソースパターンの参照(Godot 4.7)

`godot-resources`の深さ補助。

## ファイルフォーマット

- `.tres` — テキストリソース。人間が読みやすく、バージョン管理でのマージ/差分が可能。手作業で作成されたデータのデフォルト。
- `.res` — 二進データリソース。サイズが小さく、読み込みが速いため、大量または生成されたデータに使用する。
- 望ましい拡張子に変換するには、`ResourceSaver.save` を再保存する方法を使用する。

## スレッドによる（バックグラウンド）ロード

大きなシーン/アセットのロード時にフレームのジャイアントを回避：

```gdscript
const PATH := "res://levels/big_level.tscn"

func begin_load() -> void:
    ResourceLoader.load_threaded_request(PATH)

func _process(_delta: float) -> void:
    var progress := []
    match ResourceLoader.load_threaded_get_status(PATH, progress):
        ResourceLoader.THREAD_LOAD_IN_PROGRESS:
            update_bar(progress[0])           # 0.0–1.0
        ResourceLoader.THREAD_LOAD_LOADED:
            set_process(false)                # after load_threaded_get the status
            var res := ResourceLoader.load_threaded_get(PATH)  # turns INVALID_RESOURCE
            _on_loaded(res)
        ResourceLoader.THREAD_LOAD_FAILED, ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
            set_process(false)
            push_error("Load failed")
```

## resource_local_to_scene

デフォルトでは、すべてのシーンが `.tres` を共有します。**シーンに局所的に** をチェック（または `resource_local_to_scene = true` を設定）することで、各シーンインスタンスが読み込み時に独自のコピーを取得できます — マテリアルや状態のインスタンスごとの設定に便利で、手動の `duplicate()` が不要になります。

## @tool リソース

Resource スクリプトに `@tool` を追加し、エディタ内でセットアップを実行（e.g。フィールドの検証、値の導出）。必要に応じて `Engine.is_editor_hint()` で保護する。`@export_tool_button`（4.4以降）またはカスタムインスペクタプラグインと組み合わせることで、エディタ操作を実現する。

## カスタム ResourceFormatLoader / サーバー

非Godotファイル形式をリソースとして読み込む（e.g。カスタム`.deck`テキスト形式）には、`ResourceFormatLoader`（およびオプションの`ResourceFormatSaver`) を登録し、`ResourceLoader.add_resource_format_loader(loader)` で追加する。`_get_recognized_extensions`、`_handles_type`、`_get_resource_type`、`_load` を上書きする。これにより、`load("res://x.deck")` が自社のリソースタイプを返すようになる。

## リソースUID

Godotは各リソースに安定したUID（`uid://...`）を割り当てる。シーンはUIDで参照できるため、ファイルの移動やリネームによるリンクの破損を防げる。`ResourceUID`で取得する。インポートされたアセットはUIDを`.import`ファイルに保持し、4.4以降、スクリプトとシェーダーは側面ファイル`<file>.uid`（e.g）を持つ。`player.gd.uid`。**`.uid` ファイルのコミット**（`*.uid`を`.gitignore`に追加しない）および、ファイルをエディタ外に移動する際にはファイルと共に移動する。エディタがUIDを管理することを好む；`.uid`ファイルを手動で編集しない。

## データ駆動設計のヒント

- **純データ**のリソースを保持する；アクセスする行為はノードやシステムに移す。これによりデータはホットスワップ可能であり、テスト可能になる。
- `StringName` (`&"id"`) を識別子／キーとして使用する — `String` よりも高速な比較が可能。
- すべてのアイテム、すべての敵をモデル登録として、自動読み込みを実行する `Array[YourResource]` または起動時に読み込まれる `.tres` ファイルのディレクトリを使用する。
- 型付きエクスポート配列 (`@export var loot: Array[ItemResource]`) は、インスペクタ内で要素の型を強制し、誤ったリソースタイプをドラッグすることを防ぐ。

## 一般的な API

```gdscript
res.duplicate(deep := false)      # copy; deep copies arrays/dicts + embedded sub-resources
res.duplicate_deep(Resource.DEEP_DUPLICATE_ALL)  # also copies sub-resources saved to files
res.take_over_path("res://x.tres")
res.resource_path                 # where it loaded from ("" if in-memory)
ResourceLoader.exists(path, type_hint := "")
ResourceLoader.load(path, type_hint := "", cache_mode := CACHE_MODE_REUSE)
ResourceSaver.save(res, path, flags := 0)   # FLAG_COMPRESS, FLAG_BUNDLE_RESOURCES, ...
```
