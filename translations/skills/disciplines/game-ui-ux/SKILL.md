<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# ゲーム UI/UX

すべてのHUDおよびメニューが、スマートフォン、超ワイドモニタ、テレビで、マウスまたはゲームパッドのみで動作するように設計される。このスキルは、レイアウト、スケーリング、フォーカス、画面の流れ、そしてUIがゲーム状態にどのように反応するかを決定する。エンジンUIスキルは、ノード、コンポーネント、スタイルを提供する。

## 使いどころ

- HUDの構築、メニュー、インベントリやショップ画面、または他のオーバーレイの作成
- 他の解像度で動作しないUI、安全領域を無視する、ゲームパッドユーザーを残す、またはフレームごとにゲーム状態を確認する問題を修正する
- スクリーンフロー（タイトル、ゲーム、一時停止、設定、確認）をスタックとして構成する。

**このスキルではない：** ウィジェットAPIおよびテーマ (`godot-ui-control`, `roblox-ui`, Unity UGUI または UI ツールキットを Unity スキルで利用）、視覚的な魅力 (`game-feel`）、会話の流れおよび選択ロジック (`dialogue-systems`）、スクリーンの入力ロジックの再バインド (`input-systems`）、UI アートおよびアイコン (`create-game-assets`).

## 作業手順

1. **プロジェクトのUIを最初に確認する**: ステッチまたはCanvasScaler設定、既存テーマ、フォント、画面切り替えコード、およびゲームが対象とする入力デバイスを含む。
2. **アンカーボックスを使ってレイアウトする。**：端、角、または中心にアンカーを設定し、行、列、グリッドが子要素を配置する。硬コードされた `(x, y)` は特定の解像度でのみ正しい。
3. **UI全体のスケーリングポリシーを1つ設定する**: スケーリングに使用する参照解像度（通常は1920x10-80）と、アスペクト比のルール：`expand` および HUD の角を外側にずらす（デフォルト）、またはデザインが固定フレームを必要とする場合にのみ、レターボックスを適用。
4. **安全エリアにクリティカルなUIを内側に収める**（ヘルス、タイマー、プロンプト）；装飾的なアートが外れてしまう可能性がある。サイズや方向の変更時に再適用する。
5. **すべてのスクリーンをゲームパッドでナビゲートできるようにする。**: 開かれた状態にフォーカスしたコントロール。隣接するノードはエンジンが誤って推測した場所に固定され、ホバーとは異なるフォーカススタイル。モーダル内にフォーカスが閉じ込められる。
6. **モデルスクリーンをスタックとして扱う。** オーバーレイは押し出し、バックはポップする。上層のスクリーンが入力を受け取り、下層のスクリーンはそのフォーカスを再び取得する。
7. **イベントによってHUDを動かす** に `health_changed` および `score_changed` をサブスクライブ；接続時に初期値を一度設定する。シグナルは再実行されないため。
8. **実行可能なチェックで確認し、スクリーンごとに検証を行う。**
   - ヘッドレスフォーカスチェック：各スクリーンを開き、`get_viewport().gui_get_focus_owner()` (Godot) または `EventSystem.current.currentSelectedGameObject` (Unity) がnullの場合に失敗するスクリプトを実行
   - サイズスイープ:1280x720、2560x1080、1080×2340で発売Godot: `--resolution WxH`表示が必要です。 `xvfb-run`ヘッドレスレンダーが何も描画しないため、それぞれにビューポートのスクリーンショットを保存してください。 クリップされた要素や重なり合う要素については、それらを点検してください。
   - ユーザーにマウスを抜き、ゲームパッドを使ってすべてのメニューを操作し、何も選択されていないスクリーンまたはフォーカスが逸脱したスクリーンを報告する。

## パターン

### 1. アンカーボディとコンテナ

```gdscript
# Godot 4.7. Anchor the score to a corner; an HBoxContainer spaces the hearts.
func _ready() -> void:
    $Score.set_anchors_preset(Control.PRESET_TOP_LEFT)
    for i in lives:
        $Hearts.add_child(make_heart())
```

Unity UGUI：`RectTransform`を角にアンカーし、`HorizontalLayoutGroup`を使用する。ピボットを同じ角に設定するか、要素のサイズ変更時にすべての方向に伸びるようになる

### 2. スケーリング設定

```text
Godot 4.7  project.godot [display]:
  window/stretch/mode="canvas_items"   window/stretch/aspect="expand"
  window/size/viewport_width=1920      window/size/viewport_height=1080
Unity 6.3  CanvasScaler: Scale With Screen Size, Reference Resolution 1920x1080,
  Match Width Or Height = 0.5 (1.0 if the layout must never clip vertically)
Unity 6.3  UI Toolkit: the same three settings live on the PanelSettings asset
```

### 3. セーフエリアインセット

```gdscript
# Godot 4.7. Only Android and iOS report a real safe area; elsewhere the call returns the usable
# screen rect (taskbar, menu bar or dock excluded), which would inset a fullscreen HUD.
func _apply_safe_area() -> void:
    if not OS.has_feature("mobile"):
        return
    var safe := Rect2(DisplayServer.get_display_safe_area())           # screen pixels
    var win := Rect2(Rect2i(DisplayServer.window_get_position(), DisplayServer.window_get_size()))
    var inner := safe.intersection(win)
    var to_ui := get_viewport_rect().size / win.size    # window pixels -> UI units under stretch
    $Margin.add_theme_constant_override("margin_left", int((inner.position.x - win.position.x) * to_ui.x))
    $Margin.add_theme_constant_override("margin_top", int((inner.position.y - win.position.y) * to_ui.y))
    $Margin.add_theme_constant_override("margin_right", int((win.end.x - inner.end.x) * to_ui.x))
    $Margin.add_theme_constant_override("margin_bottom", int((win.end.y - inner.end.y) * to_ui.y))
```

Unity：`Screen.safeArea`を読み取り、パネルの`anchorMin`/`anchorMax`を`Screen.width`/`Screen.height`で割った角に設定し、矩形が変更されたときに再計算する。毎フレームではなく

### 4. 開いている状態でのフォーカス

```gdscript
# Godot 4.7. Focus something on open; fix neighbours only where the automatic guess is wrong.
func _on_screen_shown() -> void:
    $PlayButton.grab_focus()
    $PlayButton.focus_neighbor_bottom = $SettingsButton.get_path()
    $SettingsButton.focus_neighbor_top = $PlayButton.get_path()
```

Unity UGUI：`EventSystem.current.SetSelectedGameObject(playButton)`を`OnEnable`に配置し、`Navigation`をAutomaticまたはExplicitに設定する。UIツールキット：最初の要素に対して`Focus()`を呼び出す

### 5. イベント駆動型HUD

```gdscript
# RIGHT: HUD reacts to a signal; it updates only when health actually changes.
func _ready() -> void:
    player.health_changed.connect(_on_health_changed)     # emitted by gameplay
    _on_health_changed(player.hp, player.max_hp)           # signals do not replay initial state
func _on_health_changed(current: int, max_health: int) -> void:
    # ratio maps 0..1 to the bar's configured range (default value range is 0..100).
    $HealthBar.ratio = clampf(float(current) / max_health, 0.0, 1.0) if max_health > 0 else 0.0
# WRONG: func _process(dt): $HealthBar.value = player.hp / player.max_hp  # polls every frame,
# couples UI to the player's internals, and runs work even when nothing changed.
```

## 注意事項

- **開いている状態で何もフォーカスされていない** ゲームパッドプレイヤーが最初のメニューに残ってしまう。各スクリーンが表示された際に1つのコントロールにフォーカスを当て、その上層スクリーンが閉じられた際に再度フォーカスを当てることになる。
- **モーダル内でフォーカスが逸脱する** ダイアログを表示し、そのボタンにフォーカスを当てても、その下のスクリーンの背後にあるボタンに隣接検索が到達する。下層スクリーンのフォーカスとマウスを無効にする（Godot 4.5+ : `focus_behavior_recursive` および `mouse_behavior_recursive`）。
- **`set_process_input(false)`はGodotメニューを無効にしない**：ボタンは GUI 入力を受け取り、`_input` ではない。上記の再帰的フォーカスおよびマウス行動を使用する。
- **Unity UGUI はゲームパッドを無視するか、開始時に例外を投げることにする** がアクティブ入力処理を Input System に切り替わった後：シーンはまだ `StandaloneInputModule` を保持している。それを `InputSystemUIInputModule` に置き換える。UI ツールキットはプロジェクト全体の UI アクションを読み取り、モジュールを必要としない。
- **ピクセルアート UI が分数スケールで表示される** がきらめき、ぼやけている。Godot：`window/stretch/scale_mode="integer"` を設定；Unity：ターゲットディスプレイを均等に割り当てられるようにする参照解像度を選択し、ピクセル正確なキャンバスを使用。
- **TVでテキストが小さすぎる** デフォルトのテキストは、コンソールおよびテレビで1080pの場合に少なくとも26 px、PCで1080pの場合に少なくとも18 pxであり、200％までスケーリングしてもコンテンツが失われないようになる。
- **色が唯一の信号** （赤＝危険）は色覚障害者にとって不適切である。アイコン、形状、ラベルを追加する。ゲームプレイ情報を伝えるテキストには少なくとも4.5:1のコントラストが必要である。
- **英語がハードコードされていて、サイズが合うように調整されている** ドイツ語でオーバーフローする（通常30％程度長い）。文字列テーブル（`tr()`、Unity ローカライズ）とコンテンツに合わせてサイズを調整できるコンテナを使用する。
- **メニューの流れをブール値で表現** (`is_paused`、`in_settings`、`confirm_open`) は3つ目のオーバーレイで破綻する。スクリーンスタックを使用する。
- **pauseが表示されているとき、pauseメニューが凍結される** Godot: `get_tree().paused = true` およびオーバーレイの`process_mode = PROCESS_MODE_ALWAYS`; Unity: メニューアニメーションは、`Time.timeScale = 0`で一時停止した際にスケールを無効にした時間を使って実行する。
- **マウスの移動がゲームパッドのフォーカスを解除する** マウスで選択を動かすが、マウスが停止した後、選択が何もなくなってしまうことはない。

## 参考資料

- `references/layout-and-flow.md`: 各エンジンのスケーリングと拡大設定、安全エリアの計算、フルフォーカストラップおよびスクリーンスタックコード、ダイエティックとワールドスペース UI、アクセシビリティの詳細、ローカライズ対応レイアウトについての設定を読み込む

## 関連 Skills

- `godot-ui-control`, `roblox-ui`: エンジンのウィジェット、テーマ、スタイル設定；このファイルと共に読み込まれる
- `game-feel`: ボタンの反応、トランジションと HUD のエフェクトがこのレイアウトの上に配置される
- `dialogue-systems`: この UI の中に設置された会話と選択の論理
- `input-systems`: デバイスの切り替えと再バインド画面

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- テキストサイズ: Xbox アクセシビリティガイドライン101 では、コンソール用に 26 px 1080p (52 px 4K)、PC用に 18 px 108及 (36 px 4K) とし、スケーリングを200％ (https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/101) に設定する
- コントラスト: Xbox アクセシビリティガイドライン102、4.5:1（テキスト）、3:1（大きなテキストおよびキービジュアル）(https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/102)
- Godot 4.7: `Control.focus_behavior_recursive`/`mouse_behavior_recursive` (4.5で追加)、`DisplayServer.get_display_safe_area()`; スケーリング設定ごとに
  https://docs.godotengine.org/en/4.7/tutorials/rendering/multiple_resolutions.html.
- Unity 6.3 LTS で Input System パッケージを使用（最新リリースは2026年10月の1.20.1）：`InputSystemUIInputModule` は `StandaloneInputModule` を置き換え (https://docs.unity3d.com/Packages/com.unity.inputsystem@1.19/manual/UISupport.html;
  https://packages.unity.com/com.unity.inputsystem).
