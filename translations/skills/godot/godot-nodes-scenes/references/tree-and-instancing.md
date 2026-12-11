<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# シーンツリーとインスタンス参照 (Godot 4.7)

`godot-nodes-scenes`の深さ補助。

## ノードパス

- `$Child`, `$Child/Grandchild` — `get_node(...)`への相対パスのショートカット：
- `$"Node With Spaces"` — スペースを含むパスまたは数字で始まるパスを含む場合の引用：
- `%UniqueName` — シーンに一意に存在するノード。編集器でノードを「アクセスとして一意名」とマークすると、同じシーン／オーナー内の階層変更にも耐えられる。ただし、ノード名が変更された場合は参照も更新する必要がある：
- `get_node("../Sibling")` — `..`が親ノードへと上昇する：
- `get_tree().root` — `Window`の最上層；現在のシーンは`get_tree().current_scene`：

## ロードとインスタンス化

```gdscript
const SCENE := preload("res://enemy.tscn")   # constant path, loaded with the script
var dynamic := load(path_variable)            # runtime path, may be a variable

var e := SCENE.instantiate()                  # PackedScene -> Node
add_child(e)                                  # enters tree, _ready() fires
# To instance with the editor state of exported sub-resources, instantiate() is enough.
```

`instantiate()`フラグ：`PackedScene.GEN_EDIT_STATE_DISABLED`（デフォルト、実行時）対`GEN_EDIT_STATE_INSTANCE`／`GEN_EDIT_STATE_MAIN`（編集ツールのみ）：

## コードからシーンを保存する際の所有権

コードでシーンを構築し、それを保存する場合、シリアル化したいすべてのノードに対して`owner`をシーンルートに設定する必要がある：

```gdscript
func save_built_scene() -> void:
    var root := Node2D.new()
    var child := Sprite2D.new()
    root.add_child(child)
    child.owner = root                 # without this, child is NOT saved
    var packed := PackedScene.new()
    packed.pack(root)
    ResourceSaver.save(packed, "res://generated.tscn")
```

## シーンの継承

編集器において、「ベース`.tscn`から継承した新しいシーン」を作成すると、ベースのノードを継承し、プロパティを上書きまたはノードを追加できる子シーンが生成される。変種敵が共通のベースを共有する場合などに有効。ベースの変更は継承されたシーンに反映される。

## グループとユニーク名と自動ロード

- **ユニークな名前 (`%`)** — 特定のノード *同じシーン内* を参照する：
- **グループ** — 複数のノードにタグを付けて、すべてに対して動作します。詳細は `godot-signals-groups` を参照。
- **自動ロード** — すべてのシーンでアクセス可能な名前ベースのグローバルインスタンスです。サービスやシーン間の状態に使用し、レベルごとのノードには使用しないでください。

## 解放と有効性

```gdscript
node.queue_free()                 # safe: deletes at end of current frame
if is_instance_valid(node):       # guard against use-after-free
    node.do_something()
node.free()                       # immediate; only when you control the timing
```

`get_child_count()`, `get_children()`, `move_child(node, idx)`, および `reparent(new_parent)` (4.x) は実行時におけるツリー構造を管理する。`reparent` はデフォルトでグローバル変換を保持する。

## 遅延呼び出し

物理ボディの追加／削除が発生する際やシグナルハンドラ内でノードを追加／削除する場合、フラッシュクエリエラーを回避するために遅延処理を行うこと：

```gdscript
add_child.call_deferred(instance)
node.queue_free()                 # already deferred
```
