<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Roblox UI

実行時に入力される編集可能なRobloxインターフェースを構築し、体験の視覚言語を維持し、すべてのサポートデバイスで動作する。このスキルはRobloxインスタンスとAPIを所有し、`game-ui-ux`は設計ルールを所有するため、メニューおよびHUDの作成に両方を読み込む。

## 作業手順

1. **設計前に確認する.**在庫が存在する `ScreenGui`s,  UIモジュール、フォント、色、アイコンファミリー、間隔、コーナー、ストローク、アニメーションのタイミング、名前、およびあらゆる機能 `StyleSheet`/ `StyleLink`トークン。 2つのビューポートをキャプチャする( `screen_capture`スタジオオーバー MCPまたは、ユーザーにスクリーンショットを尋ねてください。 その言語を拡張してください。
2. **所有権とライフサイクルを定義する.** `StarterGui` は作成されたテンプレートであり、Roblox がそれぞれの `PlayerGui` にそれをクローンします。それぞれの `ScreenGui` で、再生成（`ResetOnSpawn = false`）後に生き残るかどうかを決定し、破壊されたクローンへの参照を保持しないでください。
3. **読みやすい階層構造を記述する.** 名前付きで編集可能なインスタンスと小さな動作モジュール。画面はエクスプローラで意味を成すようにし、プロシージャル生成はデータ駆動の繰り返しにのみ使用します。
4. **反応性のある構造を構築する.** `UDim2` のスケールで配置し、コンポーネントの境界付きオフセット、`AnchorPoint` の一致、レイアウト、パディング、サイズ制約を設定します。デスクトップパネルを縮小するのではなく、明確な狭い配置を設計してください。
5. **障害物を処理する。**インタラクティブ性を保つ  UI内側  `CoreUISafeInsets`(ザ  `ScreenInsets`デフォルト)でタッチ操作やジャンプコントロールから離れ、テレビのオーバースキャンが可能。
6. **ワイヤーステートと入力の状態** 小さなビュー状態からレンダリングします。`Activated` をボタンに使用し、選択状態を明示し、ゲームパッドへのアクセス経路を確保します。画面アクションは、その画面が所有している間のみバインドします。
7. **慎重に調整する** ホバー、押下、選択、無効。状態変化をアニメートし、`GuiService.ReducedMotionEnabled` を尊重し、閉じたときにTweenおよび接続をキャンセルします。
8. **報告する前に確認する。**ビルドレベル:  `rojo build <project>.project.json -o out.rbxlx`成功しなければならない  Rojoプロジェクト。 スタジオでライブ配信  MCPサーバー接続:再生を開始、画面を開く  `execute_luau`オン・ザ  `Client`データモデル、印刷  `GuiService.SelectedObject`そして  `AbsoluteSize`ルートとスクロールキャンバスのその後 `screen_capture`; スタジオの内蔵  `rbx-device-simulator-lua`スキル(以下を通じて)  `skill`ツール)ビューポートマトリックス用のデバイスプリセットを切り替えます。 なし MCPユーザーに行列の確認を依頼してください  `references/responsive-layout.md`デバイスシミュレーターおよびコントローラーエミュレータを使用して、クリップ、オーバーラップ、フォーカスパス、およびリスポーンの動作を報告します。

## 生産構造

```text
StarterGui
└── InventoryGui (ScreenGui; ResetOnSpawn = false)
    ├── Root (Frame)
    │   ├── Header
    │   ├── Content
    │   │   ├── CategoryList
    │   │   ├── ItemGrid (ScrollingFrame)
    │   │   └── DetailsPanel
    │   └── Footer
    └── InventoryController (LocalScript)
ReplicatedStorage
└── UI
    ├── Components
    └── Theme
```

名前は役割を表すものであり、色や位置を表すものではない。繰り返し出現するセルはテンプレートまたはコンポーネントであり、シェルはエクスプローラーで常に表示される。

## パターン

### コンテンツやビューポートの変更に耐えるレイアウト

```lua
-- Authored on ItemGrid (ScrollingFrame):
--   AutomaticCanvasSize = Enum.AutomaticSize.Y, CanvasSize = UDim2.fromOffset(0, 0)
-- Children: UIPadding + UIGridLayout
local grid = itemGrid.UIGridLayout
local projectBreakpoint = 700 -- where this composition stops being usable, not a device name

local function applyComposition()
    local narrow = root.AbsoluteSize.X < projectBreakpoint
    categoryList.UIListLayout.FillDirection = if narrow
        then Enum.FillDirection.Horizontal
        else Enum.FillDirection.Vertical
    categoryList.Size = if narrow then UDim2.new(1, 0, 0, 40) else UDim2.new(0, 148, 1, 0)
    itemGrid.Position = if narrow then UDim2.fromOffset(0, 52) else UDim2.fromOffset(164, 0)
    itemGrid.Size = if narrow then UDim2.new(1, 0, 1, -52) else UDim2.new(0.58, -164, 1, 0)
    detailsPanel.Visible = not narrow -- narrow screens open details as a separate state

    local width = itemGrid.AbsoluteSize.X
    local columns = if width < 520 then 2 elseif width < 820 then 3 else 4
    local gap = 12
    local usable = width - itemGrid.UIPadding.PaddingLeft.Offset
        - itemGrid.UIPadding.PaddingRight.Offset - gap * (columns - 1)
    grid.CellSize = UDim2.fromOffset(math.floor(usable / columns), 112)
    grid.CellPadding = UDim2.fromOffset(gap, gap)
end

root:GetPropertyChangedSignal("AbsoluteSize"):Connect(applyComposition)
applyComposition()
```

`UIListLayout`は1次元のフロー（共有領域にはflexを使用）に適し、`UIGridLayout`は一貫したセルに適し、`UITableLayout`は実際のテーブルにのみ適する。`AutomaticSize`はコンテンツにフィットし、`AutomaticCanvasSize`はスクロールコンテンツにフィットする。極端な範囲は`UISizeConstraint`、`UIAspectRatioConstraint`または`UITextSizeConstraint`で束縛し、1つのグローバル`UIScale`を使用しない。スタイル化されたプロジェクトでは、`StyleQuery`はサイズブレークポイントでルールを切り替えることができるが、リサイズスクリプトは不要である。

### 1つのアクティベーションパスと明示的なゲームパッド入力

```lua
local GuiService = game:GetService("GuiService")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local function usesDirectionalFocus(): boolean
    local preferred = UserInputService.PreferredInput
    return preferred == Enum.PreferredInput.Gamepad
        or preferred == Enum.PreferredInput.MicroGamepad
end

local function focusFirstItem()
    task.spawn(function()
        RunService.PreRender:Wait() -- the target must be rendered and selectable
        if root.Visible and usesDirectionalFocus() then
            GuiService.SelectedObject = firstItemButton
        end
    end)
end

local function openInventory()
    root.Visible = true
    focusFirstItem()
end

local function closeInventory()
    GuiService.SelectedObject = nil
    root.Visible = false
end

-- Owned by the screen lifecycle; disconnect on teardown.
local inputConnection = UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(function()
    if root.Visible and GuiService.SelectedObject == nil then focusFirstItem() end
end)

firstItemButton.Activated:Connect(function()
    selectItem(firstItemButton:GetAttribute("ItemId"))
end)
```

UIを`UserInputService.PreferredInput`から選択し、プレイヤーのメインデバイスに従って入力に依存するものを決定する。`TouchEnabled`および`GamepadEnabled`は機能（タッチラップトップはタッチを報告）であり、`GetLastInputType()`は異常な入力ごとに切り替わる。`NextSelection*`は自動ナビゲーションが曖昧な場面（グリッド、サイドバー、モーダル）で設定する。モーダルは`SelectionGroup = true`でフォーカスを閉じて、`SelectionBehavior*`を`Stop`に設定し、閉じた際に意味のある選択を復元する。デフォルトの選択アドオーナメントがデザインを押し出しすぎる場合は、プロジェクト独自の`SelectionImageObject`を提供する。フォーカスフィードバックを削除しない。

### アニメーションのノイズのないステート遷移

```lua
local TweenService = game:GetService("TweenService")
local GuiService = game:GetService("GuiService")
local fade = TweenInfo.new(0.14, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
local activeTween: Tween? = nil

local function setPanelVisible(visible: boolean)
    if activeTween then activeTween:Cancel(); activeTween = nil end
    local target = if visible then 0 else 1
    panel.Visible = true -- panel is a CanvasGroup
    if GuiService.ReducedMotionEnabled then
        panel.GroupTransparency = target
        panel.Visible = visible
        return
    end
    local tween = TweenService:Create(panel, fade, { GroupTransparency = target })
    activeTween = tween
    tween.Completed:Once(function(state)
        if state == Enum.PlaybackState.Completed and not visible then panel.Visible = false end
    end)
    tween:Play()
end
```

パネルを1回だけアニメーションし、すべての子要素に適用せず、前のTweenをキャンセルすることで、高速開閉がパネルを非表示にせず、インタラクティブな状態を維持できるようにする。

スタイル化されたプロジェクトにおいて、タグまたは`GuiState`によって引き起こされる状態変更は、Tweenではなく`StyleRule`トランジションを使用できる。トランジションは、スタイルシステムによって変更された場合のみ発火する。

## 視覚品質のゲート

- デコレーションを行う前に、サイズ、重量、コントラスト、グループ化、ワイドスペースを構造的に整える。小さなスペーススケールを使用し、それに合わせて配置する。
- ゲームのフォント、パレット、アイコン、半径、ストロークを維持する。スタイル化されたプロジェクトでは、トークンと`StyleRule`を変更し、個別インスタンスのプロパティを変更しない。システムが存在しない場合は、コンパクトなトークンセット（トークン`StyleSheet`またはモジュール）を定義し、コンポーネントごとに即興的に作成しない。
- フォームが要求する角を設けるが、すべてのネストされた`Frame`に角を設けない。カード上のカードシェル、普遍的なピル、任意のグラデーション、光、ネオンアウトライン、重い透過やブラー、大きすぎるヘッダー、意味のないアイコン、および巨大な空のパネルを避ける。
- 重要度の異なるボタンは、異なる外観を持つ：主要、補助、静的、破壊的、選択中、押下、ホバー、無効状態のみ必要に応じて表示。
- Motionは開閉、フォーカス、確認、または空間的な関係を説明する。短く、中断可能なようにし、永続的な動きを避ける。
- タッチ時、下部の操作項目は移動およびジャンプコントロールから離れて明確にし、現在の`PreferredInput`についてのみヒントを表示する。

## 注意事項

| 症状 | 可能性のある原因 | 対策 |
|---|---|---|
| UIがリスポーン後に消滅または複製される | 誤った`ResetOnSpawn`ポリシーまたは古いクローン | ポリシーを選択し、`PlayerGui`から再取得し、古いバインディングをクリーンする |
| スマホレイアウトが切り取られる | デスクトップのオフセットまたは1つのグローバルスケールがレイアウトに使用される | 狭いコンポジション、レイアウト、境界、デバイスシミュレーターのチェック |
| トップバーまたはノッチの下にあるコンテンツ | インセットが無視されたり、`ScreenInsets = None`が無視される | インタラクティブUIに`CoreUISafeInsets`; ブリードは装飾に限る |
| スクロールが早期に終了する | `CanvasSize` を固定 | `AutomaticCanvasSize` またはレイアウトの `AbsoluteContentSize` |
| コントローラーがモーダルからついていられないか、または脱出する | 選択のないエントリまたは不適切な隣接グラフ | `SelectedObject` を設定；境界を定義；`SelectionGroup` と `Stop` を使用 |
| パネルが見えないが、クリックをブロックする | Tween が中断された左 `Visible = true` | 前の Tween をキャンセル；`Completed` で非表示 |
| UI が生成された | デコレーションが階層に代わる | 効果を削除し、並び、ネストを減らし、密度と役割を修正 |
| エクスプローラーが1つのスクリプトを表示 | 全体のインターフェースが実行時に入力される | 名前付きインスタンスとしてシェルを作者化 |
| 接続やTweenの数が増加し続ける | 画面の再バインドがクリーンアップされない | 各画面ごとに接続を持ち、破棄時に接続を解除およびキャンセル |

## リソース

- スクリーンが複数のビュー通路で適応またはレイアウトの欠陥が発生する場合、`references/responsive-layout.md` を読み込む：レイアウトの基本要素、フレックス、インセツ、密度、および必要となるビュー通路マトリクス
- ゲームパッドまたはタッチフォーカス、モーダル、スクリーンアクション用の入力アクションシステムバインディング、または動きの好みの実装時に `references/input-navigation.md` を読み込む
- ビルド  `assets/inventory-quality-test.project.json`と  Rojoレイアウトレビュー用に編集可能なインスタンスフィフィスを必要とする場合:  `rojo build assets/inventory-quality-test.project.json -o inventory-test.rbxlx`スキルディレクトリから。 これはテストのベースラインであり、出荷するスタイルではない。

## 関連 Skills

- `game-ui-ux`：情報の階層、スクリーンフロー、アクセシビリティ、および設計規則
- `input-systems`ゲームプレイアクションマッピングとデバイス切り替え。
- `roblox-networking`サーバーによる権限要求は、 UI.
- `roblox-studio-workflow`エクスプローラーファーストの編集およびスタジオ検証。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- `StyleQuery`2026年5月に強化されたスタイリングがフルリリースされ、スタイリングのトランジュイションも完全にリリースされます。
- `Enum.PreferredInput`値: `KeyboardAndMouse`, `Gamepad`, `Touch`,  `MicroGamepad`(テレビリモコンなど、指紋認証なしのゲームパッド)。
- `GuiBase2d.SelectionGroup`そして  `SelectionBehaviorUp/Down/Left/Right`ナビゲーションを封じ込めるプロパティベースの方法ですか。 `GuiService:AddSelectionParent()`,  `AddSelectionTuple()`そして  `RemoveSelectionGroup()`非推奨です。新しい作業で使用しません。
- Rojo7.7.1 バンドルされた固定具を作成する。
- 再確認するには API: 追加  `.md`クリエイターハブへ URLまたは、まずは `https://create.roblox.com/docs/llms.txt`.

出典: `https://create.roblox.com/docs/ui/on-screen-containers`, `https://create.roblox.com/docs/ui/position-and-size`, `https://create.roblox.com/docs/ui/size-modifiers`, `https://create.roblox.com/docs/reference/engine/enums/PreferredInput`, `https://create.roblox.com/docs/reference/engine/classes/GuiService`,  `https://create.roblox.com/docs/assistant/skills`(内蔵スタジオスキル) `https://devforum.roblox.com/t/full-release-stylequery-more-styling-features/4566519`, `https://create.roblox.com/docs/reference/engine/deprecated`, `https://create.roblox.com/docs/reference/engine/classes/ContextActionService`.
