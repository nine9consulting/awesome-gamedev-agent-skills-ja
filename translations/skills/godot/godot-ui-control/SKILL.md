<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot UI / コントロールノード（4.x）

レスポンシブにレイアウトする UI を `Control` アンカーノードと `Container` ノードで構成し、`Theme` でスタイルを設定し、キーボードおよびゲームパッドでナビゲート可能にし、複数の画面サイズでレイアウトが保持されることを確認。ターゲットは **Godot 4.7**（バージョンノートを参照）。良い HUD またはメニューが必要な設計ルールは `game-ui-ux` に記載；エンジン UI の開発に両方を読み込む

## 使いどころ

- HUD、メニュー、インベントリ、ダイアログボックスまたは設定画面が`Control`ノードから構成されているもの；UIがウィンドウサイズに適応する必要があるもの；テーマ設定；コントロール/キーボードによるフォーカスナビゲーション

***否定* を使用する場合：** インワールドの `Node2D`/スプライト → `godot-nodes-scenes`；UI テイーン → `godot-animation`；再バインド → `input-systems`；カードハンドおよびVNテキストボックス → `card-game` / `visual-novel`

## コアワークフロー

1. **まずはストレッチ設定を確認してください。** `project.godot` `[display]` は `window/size/viewport_width`/`viewport_height`（ベースサイズ、デフォルト1152x648）、`window/stretch/mode`（`canvas_items` は UI に重きを置くゲームの通常の選択）および `window/stretch/aspect`（`expand` は UI が追加の幅または高さを使用できるようにする）を保持する。他の画面でのレイアウトバグはここから始まる。
2. **`Control`ノードを使用するためのUI**、そうではない `Node2D`そして、HUDを下に置くこと  `CanvasLayer`つまり、ゲームカメラはそれらを動かさない。
3. **トップレベルのパネルをアンカーポイントに固定し、コンテナが子要素を配置する** コンテナ外では、プリセット(`set_anchors_and_offsets_preset()`)でアンカーを設定する。`VBoxContainer`、`HBoxContainer`、`GridContainer`、または`MarginContainer`内では、コンテナが位置とサイズを所有する。これを`size_flags_*`で制御する。`.tscn`内では、フルレクトパネルが表示する内容は：

   ```ini
   [node name="PauseMenu" type="Control"]
   anchors_preset = 15
   anchor_right = 1.0
   anchor_bottom = 1.0
   grow_horizontal = 2
   grow_vertical = 2
   ```

   `layout_mode`行のGodotが書いた内容をそのまま保持してください。これはアンカーノードまたは親コンテナがノードを制御しているかを記録しています
4. **1つの`Theme`でスタイルを設定**プロジェクト全体のテーマを設定する  `gui/theme/custom="res://ui/theme.tres"`で `project.godot`または割り当てる  `theme`最上位のコントロールで、子どもたちがそれを相続する。 ノードあたりの使用  `add_theme_*_override`例外のみのため。
5. **フォーカスを接続する**メニューが開いたときに最初のボタンフォーカスを表示してください(`grab_focus()`)、保つ  `focus_mode = FOCUS_ALL`ゲームパッドが到達し、設定しなければならないものすべてについて  `focus_neighbor_*`自動幾何学的推測が間違っている場所だけ。
6. **シグナルを接続する** (`pressed`, `toggled`, `text_submitted`, `value_changed`).
7. **終了前に確認する必要があります**
   - レイアウトテスト（パターン4）をヘッドレスで実行：`godot --headless --path . --script res://tests/test_ui_layout.gd`を実行し、終了コードを読み取ります。これは各サイズで画面外に押し出されたコントロールやフォーカスがなさそうなメニューを検出します
   - `godot-nodes-scenes`スキルの`scripts/check_godot_project.py <project-dir>`を実行してください。`.tscn`/`.tres`ファイル（テーマ、StyleBoxes、フォント）を編集した場合。
   - 画像の場合、GPU（`--headless`ではない）のマシンでフレームをキャプチャし、それらを確認してください：`godot --path . --resolution 2560x1080 --write-movie $OUT/menu.png --quit-after 3 --scene res://ui/main_menu.tscn`はそのパスの隣に番号付きPNGファイルを書き出します。1280x720で繰り返してください。
   - Godotバイナリがない（`godot`、`godot4`、`$GODOT_BIN`）場合、ユーザーにこれらの実行を依頼し、出力またはスクリーンショットを貼り付けてください。ユーザーにゲームパッドでメニューを使用してもらい、届かないボタンを報告してもらいましょう。

## パターン

### 1. コードからフル矩形（アンカーの *および* オフセット）

```gdscript
extends Control

func _ready() -> void:
    # Setting only anchors (or `anchors_preset`) keeps the old offsets, so the rect
    # would not snap to the preset. This moves anchors AND resets offsets.
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
```

### 2. コンテナからなるメニューで初期フォーカスを設定

```gdscript
extends VBoxContainer    # children stack vertically, auto-sized

func _ready() -> void:
    for child in get_children():
        if child is Button:
            child.pressed.connect(_on_button_pressed.bind(child.name))
    # Give the first button focus so a gamepad can navigate immediately.
    if get_child_count() > 0:
        (get_child(0) as Control).grab_focus()

func _on_button_pressed(which: StringName) -> void:
    match which:
        "PlayButton":  get_tree().change_scene_to_file("res://game.tscn")
        "QuitButton":  get_tree().quit()
```

### 3. 1つの子要素が残りのスペースを取得する

```gdscript
func _ready() -> void:
    $Label.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
    $Spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL   # grows to fill
```

### 4. ヘッドレスレイアウトテストを複数のサイズで実行

```gdscript
# res://tests/test_ui_layout.gd
extends SceneTree

# The sizes the UI really gets. With stretch mode canvas_items and aspect "expand",
# a 2560x1080 window on a 1152x648 base gives the UI 1536x648, not 2560x1080.
const SIZES: Array[Vector2i] = [Vector2i(1152, 648), Vector2i(1536, 648), Vector2i(1152, 864)]

func _initialize() -> void:
    var failed := 0
    for size in SIZES:
        var vp := SubViewport.new()
        vp.size = size
        root.add_child(vp)
        var ui: Control = load("res://ui/main_menu.tscn").instantiate()
        vp.add_child(ui)
        await process_frame
        await process_frame                      # containers re-sort a frame later
        var screen := Rect2(Vector2.ZERO, Vector2(size))
        for node in ui.find_children("*", "Control", true, false):
            var c := node as Control
            if c.is_visible_in_tree() and not screen.encloses(c.get_global_rect()):
                failed += 1
                push_error("%s off-screen at %s: %s" % [ui.get_path_to(c), size, c.get_global_rect()])
        if vp.gui_get_focus_owner() == null:
            failed += 1
            push_error("nothing has focus at %s, so a gamepad cannot navigate" % size)
        vp.free()
    print("Results: %d failed" % failed)
    quit(1 if failed > 0 else 0)
```

`ScrollContainer`の子要素は、それらを越えて拡張されるべきです。メニューがスクロールする場合、それらをスキップ（またはコンテナのみをチェック）してください。

## 注意事項

- **手動位置とコンテナを混在させる** コンテナの子要素は自身の位置やアンカーを維持できない。コンテナは常にその順番を上書きする。ある要素（hover pop）をずらす、回転する、またはスケーリングする場合、`offset_transform_enabled = true` を設定し、`offset_transform_position`/`_rotation`/`_scale` を使用する。コンテナはこれらを無視する。
- **アンカーポイントとオフセットの違い** アンカーは親の分数であり、オフセットはアンカー点からのピクセル数である。アンカーが 0 の場合、UI はウィンドウサイズを無視する。
- **UIの下に`Node2D`** はテーマ設定、アンカー、またはフォーカスを正しく処理していない。UI を `Control` のサブツリーに保ち、HUD用には `CanvasLayer` の下に配置する。
- **ゲームパッドは一切反応しない** → フォーカスが一切ない。画面が開いたときに `grab_focus()` を呼び出す。シンプルな `Control` はデフォルトで `FOCUS_NONE` になるが、`FOCUS_CLICK` はマウス専用であり、`grab_focus()` が `FOCUS_NONE` コントロールに設定された場合、警告のみが表示される。
- **見えないフル矩形パネルがクリックを吸収する** → その `mouse_filter` は `STOP` である。装飾パネルに `MOUSE_FILTER_IGNORE` を設定し、ルートに HUD を設定する。
- **エディタで正しく表示されますが、ウルトラワイドや4:3のディスプレイでは狭くまたは画面外にずれています**→ ストレッチ  `aspect`です  `keep`(黒いバー)またはパネルは、後に続くはずの端ではなく、角に固定されている。 サイズをテストしてください  UI実際に(パターン4)が得られる。
- **テーマと上書きの違い**一角あたり  `add_theme_*_override`コールズは継承された相手を破った `Theme`多くの者が中心テーマを打ち破り、再燃を緩やかにする。
- **`rect_*`のプロパティ名が変更されました。** Godot3の`rect_size`/`rect_position`/`rect_min_size`は現在の`size`/`position`/`custom_minimum_size`に変更されています。

## 参考資料

- `references/layout-and-theming.md`が必要な場合、アンカー/オフセットの計算、すべてのコンテナタイプ、サイズフラグの値、テーマの構築、StyleBoxのコード内の処理、フォーカスネイバーの接続、オフセット変換、組み込みの`VirtualJoystick`、または一般的なコントロール信号の処理時に読み込みます。

## 関連 Skills

- `game-ui-ux`によるエンジンに依存しないルール：スケーリング、安全エリア、フォーカスフロー、スクリーンスタック。
- `godot-animation`によるTweenベースのUIトランジション。
- `godot-signals-groups`によるUIイベントとゲームロジックの接続。
- `input-systems` による再バインド可能な入力とマルチデバイスフォーカスの実装
- `card-game` / `visual-novel` による UI フォーカス型テンプレート

## バージョンに関する注意

最終確認日: 2026-11-11、Godot 4.7.2-stable (2026-08-18 発行) に対して

- `Control.offset_transform_*` および `VirtualJoystick` ノードは 4.7 で新規に追加
- デフォルトのベースサイズは 1152x64-8 で、デフォルトのスケッチモードは `disabled`、アスペクト比は `keep`
- `--write-movie` に `.png` パスを指定することで画像シーケンスを出力；`--resolution` はウィンドウサイズを要求

出典: [制御 @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/doc/classes/Control.xml), [ProjectSettings @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/doc/classes/ProjectSettings.xml), [main.cpp @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/main/main.cpp), [複数の解像度](https://docs.godotengine.org/en/stable/tutorials/rendering/multiple_resolutions.html), [Godot 4.7 リリース](https://godotengine.org/releases/4.7).
