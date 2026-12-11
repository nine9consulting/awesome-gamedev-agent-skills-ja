<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# レイアウト、スケーリング、フロー

コンテンツ：
1. 各エンジンごとのスケーリングモード
2. 安全エリアの数学処理
3. フォーカスナビゲーション（完全パターン、モーダルフォーカストラップ）
4. スクリーン／メニューのスタック
5. ダイエティックと非ダイエティック UI
6. アクセシビリティ
7. ローカライズ可能なレイアウト

スニペットはGodot 4.7およびUnity 6.3 LTSをターゲットとしている

## 1. 各エンジンごとのスケーリングモード

**Godot 4.7** (プロジェクト設定 → 表示 → ウィンドウ → ストレッチ):

| 設定 | 選択 | 効果 |
|---------|--------|--------|
| モード | `canvas_items` | UIはウィンドウサイズに応じてスケーリングされ（`viewport` = ピクセル精度、`disabled` = なし）、 |
| アスペクト | `expand` | 奇数比率では世界空間やUI空間をより表示できる；`keep`は縦横を埋める（letterbox） |
| スケール | `1.0`+ | グローバルUIスケーリング係数 |
| スケールモード | `fractional` / `integer` | `integer`はピクセルアートのUIをピクセル精度で保持し、整数ステップでスケーリングする |

Anchor HUDの角を設定することで、`expand`が追加スペースを望む場所に配置できる。`keep_width`/`keep_height`は16:9の設計に必要な場合、1軸をピン留めする。

**Unity 6.3 LTS** (`CanvasScaler` それぞれの Canvas に):

- `UI Scale Mode = Scale With Screen Size`.
- `Reference Resolution = 1920×1080`（またはアートの設計サイズ）
- `Screen Match Mode = Match Width Or Height`、`Match = 0.5`（ブレンド）。垂直レイアウトが常にクリップしない場合に`1.0`を使用し、水平レイアウトがクリップしない場合に`0.0`を使用する
- `Reference Pixels Per Unit = 100`を用いたスプライトベースのUI

## 2. セーフエリア数学

オペレーティングシステムが画面内に安全な矩形を報告（ノッチ、丸み、テレビの場合のオーバースキャン領域を除く）。インセットはのみ **クリティカル** UI（HP、タイマー、プロンプト）に限定；装飾的なアートは画面の端まで外れることも可能。

```text
# Normalized anchors from a pixel safe rect (engine-neutral):
anchorMin = (safe.x / screenW,                 safe.y / screenH)
anchorMax = ((safe.x + safe.w) / screenW,       (safe.y + safe.h) / screenH)
# Re-apply on resolution change / orientation change, not once at startup.
```

- **Godot:** `DisplayServer.get_display_safe_area()` → `Rect2i` ピクセル単位に変換；`size_changed` に再適用。Android および iOS が実装しているが、それ以外ではタスクバーを除いた使用可能なスクリーン領域を返すため、`OS.has_feature("mobile")` の場合にのみ適用する。
- **Unity:** `Screen.safeArea` → `Rect` ピクセル単位に変換；`Screen.width/height` または `Screen.orientation` が変更されたら再計算（前回適用した領域をキャッシュして、フレームごとの処理を回避）。

## 3. フォーカスナビゲーション（フルパターン）

コントローラー／キーボード使用に必要な要件：

1. すべての画面を開いたとき、**初期フォーカス** が `grab_focus()` / `EventSystem.SetSelectedGameObject` に発生。
2. **明示的な隣接要素** による予測可能な移動（Godot `focus_neighbor_*`；Unity `Navigation` = 上/下/左/右の明示的な方向、またはシンプルなグリッド用の自動移動）。
3. **可視フォーカススタイル** はホバー（テーマのフォーカススタイルボックス / Unity 可選のトランジション）とは別。色だけに頼らない（アクセシビリティの観点を参照）。
4. **Wrapsまたは停止** を意図的に端に配置し、モーダルダイアログ内でのフォーカスを閉じ込める。
5. **デバイス共存:** でマウスを動かすと選択が更新され、ゲームパッドの押下は現在フォーカスされているコントロールに反応する。マウスの移動時にフォーカスをクリアしない。

```gdscript
# Godot 4.7: trap focus inside a modal so the stick can't escape to the menu behind it.
var _prev_focus: Control

func open_modal() -> void:
    _prev_focus = get_viewport().gui_get_focus_owner()
    $Menu.focus_behavior_recursive = Control.FOCUS_BEHAVIOR_DISABLED   # Godot 4.5+
    $Menu.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_DISABLED
    $Modal.show()
    $Modal/OK.grab_focus()

func close_modal() -> void:
    $Modal.hide()
    $Menu.focus_behavior_recursive = Control.FOCUS_BEHAVIOR_INHERITED
    $Menu.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_INHERITED
    if is_instance_valid(_prev_focus): _prev_focus.grab_focus()
```

モーダルを表示し、そのボタンにフォーカスを与えることは、それ自体で罠ではない：Godotの隣接検索は、モーダルの後方にある可視コントロールにも到達する。この2つの`*_behavior_recursive`は、ボタンを操作することなく、全体のサブツリーを無効化する。

## 4. スクリーン／メニュースタック

スクリーンをUI状態のスタックとしてモデル化；トップの状態が入力を受け取り、可視である。オーバーレイはPushで、戻るはPopで実現する。これは一時停止、設定オーバーパス、確認ダイアログを一般化する。

```gdscript
# Godot 4.7 sketch: screens are Controls under one CanvasLayer; only the top one is interactive.
# Each screen scene marks its default control with the unique name %DefaultFocus.
var _stack: Array[Control] = []

func push(screen: Control) -> void:
    if not _stack.is_empty():
        _set_interactive(_stack.back(), false)
    _stack.append(screen)
    add_child(screen)
    screen.get_node("%DefaultFocus").grab_focus()

func pop() -> void:
    var top: Control = _stack.pop_back()
    top.queue_free()
    if not _stack.is_empty():
        var below: Control = _stack.back()
        _set_interactive(below, true)
        below.get_node("%DefaultFocus").grab_focus()

func _set_interactive(screen: Control, on: bool) -> void:
    # Godot 4.5+. set_process_input(false) would not do this: buttons get GUI input, not _input.
    screen.focus_behavior_recursive = Control.FOCUS_BEHAVIOR_INHERITED if on else Control.FOCUS_BEHAVIOR_DISABLED
    screen.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_INHERITED if on else Control.MOUSE_BEHAVIOR_DISABLED
# Pause overlay: get_tree().paused = true and set the overlay's process_mode = PROCESS_MODE_ALWAYS.
```

## ダイエティックと非ダイエティック UI

- **非世界内:** は画面平面上に描かれており、フィクションの外（ほとんどのHUD）。最も簡単で明瞭。
- **世界内:** UI が世界に存在するもの（銃の弾薬カウンター、スーツのHPなど）。より没入感があり、作業量も増えるが、読みやすさを損なう可能性がある。重要な要素に使用し、非フィクションのバックアップを常に保持。
- **空間／ワールドスペース:** の浮遊するHPバー、ダメージ数値 — 世界座標にアンカーし、画面外にある場合は画面端にクリップし、距離に応じてスケーリング（3D）する。

## 6. アクセシビリティ（組み込み、追加不要）

- **テキストサイズオプション**小さなフォントを決してハードコードせず、基準の高さを1パーセンテージまで大きさで表現できる。 Xboxアクセシビリティガイドライン 101階数:  26 px1080pにて( 52 px4K) コンソール/テレビにて、  18 pxPC版1080pで、プレイヤーがスケールアップ  200%切り抜きや意味が失われることなく。
- **コントラストおよび色の独立性:** がゲームプレイ情報を伝えるテキストは、背景とのコントラストが少なくとも4.5:1でなければならない。大きなテキストおよび重要な視覚要素は少なくとも3:等（Xbox アクセシビリティガイドライン102）。色だけに状態をエンコードしない——アイコン／形状／テキストを追加する。色覚に配慮したパレットを提供する。
- **スケーラブルなヒットターゲット** 用のタッチ対応（≥ ~9 mm）；小さなボタンの周囲にパディングを設ける。
- **動画の動きを減らす / フラッシュを減らす**のトグル（`game-feel`と連携）。
- **フルキーボード + ゲームパッド**の達成可能性（第3節）；マウスのみによる操作を制限しない。

## 7. ローカライズ可能なレイアウト

- 外部化された文字列 (Godot `tr()` + 翻訳 CSV/PO; Unity ローカライズパッケージ)。レイアウトロジックに表示テキストを焼き込み切らない。
- コンテナが**コンテンツに合わせたサイズ**できるようにし、長めの翻訳（ドイツ語は約30%長）が切り詰められないようにする。固定幅のボタンを英語に合わせてサイズを設定しない。
- RTL のミラーリングや異なる数字/日付フォーマットに余白を確保する。
- アイコンをテキストから分離し、文字列のみを翻訳するようにする

## 主要なソース

- [Godot 4.7: 複数解像度](https://docs.godotengine.org/en/4.7/tutorials/rendering/multiple_resolutions.html)
- [Unity Input System: UI のサポート](https://docs.unity3d.com/Packages/com.unity.inputsystem@1.19/manual/UISupport.html)
- [Xbox アクセシビリティガイドライン 101: テキストの表示](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/101)
- [Xbox アクセシビリティガイドライン 102: 対比](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/102)
- [ゲームアクセシビリティガイドライン](https://gameaccessibilityguidelines.com/)
