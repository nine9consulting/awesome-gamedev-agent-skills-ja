<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# コントロールレイアウトとテーマリファレンス (Godot 4.7)

`godot-ui-control`の深さ補助。

コンテンツ：アンカーポイントとオフセット · コンテナタイプ · サイズフラグ · テーマとStyleBox · フォーカスナビゲーション · オフセット変換 (4.7+) · タッチジョイスティック (4.7+) · ゲーム上のHUD · 共通シグナル

## アンカーポイントとオフセット

`Control` は4つのアンカーポイント (`anchor_left/top/right/bottom`) を持ち、それぞれが親の矩形の分数 `0.0–1.0` を表し、4つのオフセット (`offset_left/top/right/bottom`) はアンカーポイントからのピクセル単位の距離を示す。

- アンカーポイントが `(0,0,0,0)` に設定されている場合 → コントロールの各辺が親の左上隅に追随し、サイズはオフセットによって完全に制御される（固定ピクセルサイズ、左上隅に揃えられる）。
- アンカーポイントが `(0,0,1,1)`（フル矩形）に設定されている場合 → 各辺がそれぞれのコーナーに追随し、コントロールは親のサイズに合わせて拡大・縮小する。オフセットはマージンとして機能する。
- センター設定はアンカーポイントを `0.5` に設定し、中心からのオフセットを用いる。

編集ツールバーのレイアウト機能を使用するか、コード内で `set_anchors_and_offsets_preset(Control.PRESET_*)` (CENTER, FULL_RECT, TOP_WIDE, BOTTOM_RIGHT, ...) を呼び出すことで、アンカーポイントとオフセットを一括で設定できる。`anchor_*` または `anchors_preset` を単独で指定すると、既存のオフセットが保持され、矩形がプリセットにスナップしない。

## コンテナタイプ

| コンテナ | 子要素を配置 |
|-----------|-------------------|
| `VBoxContainer` / `HBoxContainer` | 縦に／横にスタック |
| `GridContainer` | グリッド設定で `columns` を使用 |
| `MarginContainer` | マージンを追加（テーマ定数 `margin_*`） |
| `CenterContainer` | 最小サイズ時に1つの子要素を中央に配置 |
| `PanelContainer` | 1つの子要素の後方へパネルスタイルボックスを描画 |
| `ScrollContainer` | 内容が大きすぎる場合にスクロール |
| `TabContainer` | タブ付きページ |
| `AspectRatioContainer` | 子要素のアスペクト比を維持 |
| `SplitContainer` (H/V) | 2つの子要素間のドラッグ可能なスプリッター |
| `FlowContainer` (H/V) | 子要素をテキストのようにラップ |

コンテナは子要素のアンカーポジションを無視し、代わりに**サイズフラグ**を使用する

## サイズフラグ

```gdscript
size_flags_horizontal / size_flags_vertical:
  SIZE_FILL            # fill assigned space
  SIZE_EXPAND          # claim extra space (combine with FILL: SIZE_EXPAND_FILL)
  SIZE_SHRINK_BEGIN    # shrink to min, align to start
  SIZE_SHRINK_CENTER   # shrink to min, centered
  SIZE_SHRINK_END      # shrink to min, align to end
size_flags_stretch_ratio = 2.0   # relative share of expand space among siblings
```

## テーマとStyleBox

`Theme`リソースは（コントロールタイプ、プロパティ名）→値のマップを表す。プロパティの種類：`color`、`constant`、`font`、`font_size`、`icon`、`stylebox`。

```gdscript
var theme := Theme.new()
theme.set_color("font_color", "Button", Color.WHITE)
theme.set_font_size("font_size", "Button", 18)
var sb := StyleBoxFlat.new()
sb.bg_color = Color(0.1, 0.1, 0.15)
sb.set_corner_radius_all(8)
sb.set_content_margin_all(12)
theme.set_stylebox("normal", "Button", sb)
control.theme = theme        # inherited by the whole subtree
```

ノードごとのオーバーライド（継承されたテーマを上書き）

```gdscript
add_theme_color_override("font_color", Color.RED)
add_theme_font_size_override("font_size", 24)
add_theme_stylebox_override("panel", my_stylebox)
add_theme_constant_override("separation", 16)   # e.g. VBox spacing
remove_theme_color_override("font_color")
```

`StyleBoxFlat`（単色、ボーダー、コーナー、シャドウ）、`StyleBoxTexture`（9パッチテクスチャ）、および`StyleBoxEmpty`はほとんどのニーズを満たす。

## フォーカスナビゲーション（キーボード／ゲームパッド）

```gdscript
control.focus_mode = Control.FOCUS_ALL        # also FOCUS_NONE, FOCUS_CLICK (mouse only),
                                              # FOCUS_ACCESSIBILITY (screen readers only)
control.grab_focus()
# Explicit neighbors (NodePaths) override automatic geometry-based neighbor finding:
control.focus_neighbor_bottom = next_button.get_path()
control.focus_next = other.get_path()         # Tab order
```

デフォルトのUI入力操作(`ui_up/down/left/right/accept/cancel/focus_next`)はフォーカスの移動を制御し、アーティファクトキー、Enter、およびゲームパッドのDパッド／フェイスボタンにデフォルトでマッピングされる。

## オフセット変換（4.7以降）

コンテナは子どものものを上書きする `position`,  `rotation`そして  `scale`すべてのリゾートで。 コンテナ内のアニメーション用に、有効化してください  `offset_transform_enabled`そしてトゥイーン  `offset_transform_position`/  `_rotation`/  `_scale`(ピボット: `offset_transform_pivot_ratio`デフォルトでは、中央部です。 と  `offset_transform_visual_only = true`(デフォルト)入力は、まだ変更されていない ect にヒットします。

## タッチジョイスティック（4.7以降）

`VirtualJoystick`はタッチスクリーン用の組み込み`Control`である。`joystick_mode`（`JOYSTICK_FIXED`、`JOYSTICK_DYNAMIC`、`JOYSTICK_FOLLOWING`）を設定し、その`action_left/right/up/down`入力操作を押下し、ゲームパッドのように移動を`Input.get_vector()`で取得する。

## ゲーム上のHUDの上に表示

置く   HUDUI下に  `CanvasLayer`つまり、動くゲームカメラから独立してレンダリングされる。 A  `Control`内部にフルリセットに設定  CanvasLayerワールドスクロールに関わらず、ビューポートを埋めます。

## 共通シグナル

- `Button.pressed`, `Button.toggled(toggled_on)`, `Button.button_down/up`.
- `LineEdit.text_submitted(text)`, `text_changed(text)`.
- `Slider/SpinBox.value_changed(value)`.
- `ItemList.item_selected(index)`, `OptionButton.item_selected(index)`.
- `Control.gui_input(event)`によるカスタムクリック／ドラッグ処理。
