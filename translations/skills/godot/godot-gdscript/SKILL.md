<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot GDScript (4.x)

プロジェクトの Godot バージョンでパース可能なタイプ付き GDScript を記述し、エンジンがスケジュールするように動作させる。すべてのスクリプトがコンパイルされることを確認。ターゲットは **Godot 4.7**；`config/features` を `project.godot` で読み込み、古いプロジェクトは独自のバージョンで保持。

## 作業手順

1. **プロジェクトのバージョンおよび設定を一致させる。** を`config/features`および`debug/gdscript/warnings/*`の項目を`project.godot`にチェック：警告レベルがエラー（2）に設定されている場合、パースに失敗し、`inference_on_variant`はデフォルトでエラーとなります。
2. **デフォルトでタイプを指定。** メンバー、パラメータ、リターン値をアノテート；右辺に静的型がある場合にのみ `:=` を使用（詳細は「注意点」を参照）。型付きコードはパース時に誤りを検出し、実行速度も速くなる.
3. **適切なコールバックにコードを配置。** `_init()`: 子要素がない、子要素なし。`_ready()`: 子要素の後に、ノードがツリーに初めて入ったとき（`request_ready()` で再起動）。`_physics_process()`: 移動と物理。`_process()`: ビジュアルと UI.
4. **コルーチンを防御的に記述。** `await` の後に続くすべての処理は、フレーム遅延または実行されない可能性がある。
5. **フィニッシュ前に確認する**（パスはこのスキルフォルダに対して相対的）：
   - 新規チェックアウト時にまずインポートする: `godot --headless --path <project> --import`.
   - `godot --headless --path <project> --script <this skill>/assets/check_scripts_compile.gd`を実行する。すべての`.gd`が自動ロードされ、`class_name`タイプが登録され、終了コード1はエンジンのパースエラーとその行を各`BROKEN`ファイルにリストアップする。まずファイル内の最初のエラーを修正し、その後のエラーはしばしばその結果である。
   - メインシーンを短く実行し、ログを確認する。なぜならGodotは実行中にエラーが発生した後、`godot --headless --path <project> --quit-after 300 > run.log 2>&1`、その後`grep -nE "SCRIPT ERROR|^ERROR:" run.log`を終了する。
   - 行動については、テストを書いて `godot-gdscript-headless-testing`. もし  `godot-nodes-scenes`インストールされています。  `python3 ../godot-nodes-scenes/scripts/check_godot_project.py <project>`割れた捕ら `preload()`/ `load()`第小道。

## パターン

### 1. 型付きノードスクリプト

```gdscript
class_name Spinner
extends Node2D

@export var speed_deg: float = 90.0
@export_range(0.0, 10.0, 0.5) var wobble := 2.0
@onready var sprite: Sprite2D = $Sprite2D   # resolved just before _ready()

func _ready() -> void:
    sprite.modulate = Color.AQUA

func _process(delta: float) -> void:
    rotation_degrees += speed_deg * delta
```

### 2. Variantとして返される値をタイプする

```gdscript
var scores: Dictionary[String, int] = {}      # typed dictionary, 4.4+

func best(name: String) -> int:
    var s: int = scores.get(name, 0)          # get() returns Variant: annotate, don't :=
    return s

func label_text() -> String:
    var label := get_node_or_null("UI/Score") as Label   # returns Node: cast to type it
    return label.text if label else ""
```

### 3. ノードが解放された後も実行されるコルーチン

```gdscript
func flash() -> void:
    modulate = Color.RED
    await get_tree().create_timer(0.2).timeout
    if not is_inside_tree():
        return          # removed while we waited (a freed node never gets here at all)
    modulate = Color.WHITE
```

## 注意事項

- **`Cannot infer the type of "x" variable because the value doesn't have a set type`** → `:=` は Variant として取得される：未型付け関数の返り値、未型付け `Dictionary`/`Array` のインデックスアクセス、またはベースクラスとして型付けされた値のメンバー（`get_node("X").position` から `get_node()` が `Node` を返す）。タイプ (`var p: Vector2 = ...`) を指定するか、`as` でキャストする。
- **`The variable type is being inferred from a Variant value`**→ `max()`, `min()`,  `clamp()`そして  `abs()`戻り バリア 。この警告はデフォルトでエラーです。 使用 `maxi`, `maxf`, `clampf`,  `absf`そして友達。
- **`await`以降のコードは実行されず、エラーも発生しない** → シグナルを発行したオブジェクトが最初に解放された（`Timer` ノード、敵）または待機中のノード自体が解放された。コルーチンは静かに削除され、その後に実行されるクリーンアップおよび `quit()` が行われない。遅延を待つ `SceneTreeTimer` を待ち、覚醒後に有効性を確認する（パターン3）。
- **`Identifier "X" not declared in the current scope` が新規クローンまたは CI において動作する** → `.godot/` 内の `class_name` キャッシュがまだ存在していない。`--import` を1回実行する。
- **`--check-only` が `Identifier not found: SomeAutoload` を報告する** → `--check-only` が1つのファイルをパースするが、自動ロードを登録していないため、自動ロードを名前で指定したスクリプトが失敗する。バンドルされたコンパイルチェックを使用する。
- **`Not all code paths return a value` が 4.7 にアップグレード後に発生する** → オーバーライドが親メソッドの返り値型を継承するようになった（明示的に宣言していない場合も）。すべてのパスで返り値を返す。
- **4.7にアップグレードした後に停止したセッター** → パッケージ配列プロパティの1つの要素 (`points[0] = v`) を代入する操作が、そのプロパティのセッターを呼び出すことなく、再代入される。
- **`@onready` 変数が null である** → ノードパスが間違っている、またはコードが `_ready()` が実行される前に実行された（たとえば `_init()` やシーンロード時のセッターから）。深層ノードの場合は `%UniqueName` を使用する。
- **`5 / 2 == 2`** → 整数除算は切り捨て；`5 / 2.0` または `float(a) / b` を使用。
- **3.xスクリプトがパースされない** → `export`, `onready`, `tool` および `yield(obj, "sig")` が `@export`, `@onready`, `@tool` および `await obj.sig` に変更された。`setget` は `set`／`get` ブロックに変更された。シグナル `connect()` の変更は `godot-signals-groups` に記載されている。

## 参考資料

- `references/annotations-and-typing.md` を参照して、一般的な `@export_*` バリアント、他のアノテーション (`@tool`, `@icon`, `@rpc`, `@warning_ignore`, `@export_tool_button`, `@export_storage`, `@abstract`), 型付きコレクション、および完全なライフサイクル順序を確認してください
- `assets/check_scripts_compile.gd` はステップ5で使用されるコンパイルチェックである

## 関連 Skills

- `godot-signals-groups`：シグナル、コールラブルおよびグループ
- `godot-nodes-scenes`：シーンツリー、インスタンス化、自動ロードおよびノードパス
- `godot-resources`：カスタム `Resource` クラスと `class_name`
- `godot-gdscript-headless-testing`：テストランナーおよび CI
- `godot-csharp`: C# を通じて同じエンジンを使用。

## バージョンに関する注意

最終確認日: 2026-11-30。Godot 4.7.2 リファレンス、4.7 マイグレーションガイド、および 4.7.2 ヘッドレス実行による確認。

- Godot 4.7.2（2026年8月）が現在の安定版であり、4.8はリリース候補（RC1、2026年11月27日）。
- タイプ付き辞書は 4.4 から存在；`@abstract` クラスおよびメソッドは 4.5 から存在。
- 4.7の動作変更: 戻り値型の継承を上書きし、パッケージ配列の要素書き込みがプロパティセッターを呼び止める
- ソース：[Godotのリリース](https://github.com/godotengine/godot/releases)、[Godot 4.7 へのアップグレード](https://docs.godotengine.org/en/stable/tutorials/migrating/upgrading_to_godot_4.7.html)、[GDScript における静的型付け](https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/static_typing.html)、[GDScript の警告設定](https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/warning_system.html)。
