<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# GDScript アノテーションと型の参照 (Godot 4.7)

`godot-gdscript` との深さ付き補助。すべてのアノテーションは `@` で始まり、GDScript 2.0 で定義されています。

## 共通のエクスポートアノテーション

```gdscript
@export var title: String = "Level 1"
@export var enabled := true
@export_range(0, 100, 1) var percent: int = 50          # min, max, step
@export_range(0.0, 1.0, 0.01, "or_greater") var gain := 1.0
@export_enum("Idle", "Walk", "Run") var state: int       # int-backed dropdown
@export_enum("Sword", "Bow") var weapon: String          # string-backed dropdown
@export_flags("Fire", "Water", "Earth") var resist: int  # bitmask
@export_file("*.json") var data_path: String             # file picker
@export_dir var folder: String
@export_multiline var description: String                 # multi-line text box
@export_color_no_alpha var tint: Color
@export_node_path("Camera2D") var cam_path: NodePath
@export_group("Movement")                                 # groups Inspector fields
@export var speed := 200.0
@export_subgroup("Air")
@export var air_control := 0.4
```

また、`@export_category`、`@export_placeholder`、`@export_exp_easing`、`@export_global_file`/`@export_global_dir`、`@export_file_path`、`@export_flags_2d_physics`（およびその他のレイヤーフラグバリエーション）、`@export_custom` が利用可能です。

タイプ付きリソースの配列をエクスポート（データ駆動設計に最適）：

```gdscript
@export var waves: Array[PackedScene] = []
@export var loot: Array[ItemResource] = []
```

## その他のアノテーション

- `@onready var x = $Child` — `_ready()` に割り当てられる（`_enter_tree()` ではまだ null）。
- `@tool` — エディタ内でスクリプトを実行（ファイルの上部）。エディタ専用コードは `if Engine.is_editor_hint():` で保護する。
- `@icon("res://icon.svg")` — `class_name` タイプのためのカスタムインスペクタアイコン。
- `@rpc("any_peer", "call_local", "reliable")` — ネットワークメソッドをマーク（`godot-multiplayer` を参照）。
- `@warning_ignore("unused_variable")` — 特定のパーサー警告を無効にする。
- `@static_unload` — スクリプトの静的変数がアンロードできるようにする。
- `@export_tool_button("Rebuild") var rebuild_action := rebuild` — `Callable` を呼び出すインスペクタボタン（4.4以降；スクリプト自体も `@tool` でなければならない）。
- `@export_storage var cache: Array` — シーン／リソースに保存され、インスペクタから非表示。
- `@abstract` (4.5+) — クラス上（`class_name` 以前）に設置されるとインスタンス化できない；ヘッドレスメソッドでは、すべての具体化されたサブクラスがそれを実装しなければならない。

## 静的型の詳細

```gdscript
var a: int = 3                 # explicit type
var b := 3                     # inferred int via :=
var c: float                   # typed, defaults to 0.0
var nodes: Array[Node2D] = []  # typed array (element type enforced)
var scores: Dictionary[String, int] = {}  # typed dictionary (Godot 4.4+)
var any_data: Dictionary = {}  # untyped: keys and values can be anything

func clamp_hp(hp: int) -> int:
    return clampi(hp, 0, 100)  # clampi/clampf are typed variants

func best_score(name: String) -> int:
    var s: int = scores.get(name, 0)  # get() returns Variant even on a typed dictionary,
    return s                          # so `var s := scores.get(...)` fails to parse
```

タイプ付きコードは、VMが実行時型チェックをスキップできるため速くなり、エディタが自動補完や不一致を事前に検出できるため、実行前に問題を発見できます。

## ライフサイクルコールバック（順序）

1. `_init()` — オブジェクトが構築された（ツリーなし、子要素が解決されていない）。
2. `_enter_tree()` — シーンツリーにノードが追加された (子ノードは準備完了していない可能性がある)。
3. `_ready()` — ノードおよびすべての子ノードがシーンツリーに存在する (1回実行)。`@onready` 変数はこの実行前に割り当てられる。
4. `_physics_process(delta)` — すべての物理演算の固定ターン (デフォルト 60 Hz); 1フレーム内でそのターンが実行される前に `_process` が実行される。
5. `_process(delta)` — 1フレームごとの描画フレームごとに実行 (`set_process(false)` でスキップ)。
6. `_exit_tree()` — シーンツリーからノードが削除された。
7. `_notification(what)` — 低レベルのキャッチアリ (e.g. `NOTIFICATION_WM_CLOSE_REQUEST`).

## 慣習

- ノードが解放された可能性がある場合、`is_instance_valid(node)` を優先してアクセスする。
- ノードをフレーム中に安全に削除する場合、`queue_free()` (遅延) を `free()` に優先する。
- `match` は GDScript のスイッチ: 値、配列 `[1, var x]`、および `_` のデフォルトをサポート。
- 文字列フォーマット: `"%s scored %d" % [name, score]`.
- 使用  `assert(cond, "msg")`デバッグのみの不変性(リリースビルドでストリップ)用。
