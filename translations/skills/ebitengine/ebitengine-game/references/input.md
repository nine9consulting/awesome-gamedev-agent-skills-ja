<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 入力

API ベースライン：Ebitengine v2.10.6。スニペットはプロジェクトのインポート、初期化、検証と組み合わせて使用されるパターンである。

## コンテンツ

- [ルール](#rules)
- [アクションではなくキーによる操作](#actions-instead-of-keys)
- [メニュー：キーの繰り返し動作](#menus-key-repeat)
- [ゲームパッド](#gamepads)
- [マウスとシンプルなボタン](#mouse-and-simple-buttons)
- [タッチ](#touch)
- [テキスト入力](#text-entry)
- [デバイスのプロンプトとキャンセル](#device-prompts-and-cancellation)
- [ブラウザ](#browsers)

## ルール

- `Update` から入力データを1ターンごとに読み取る。`inpututil` は1ターンごとに押下およびリリースエッジを追跡し、`Draw` から呼び出されないでください。
- 保持状態：`ebiten.IsKeyPressed`、`IsMouseButtonPressed`、`IsStandardGamepadButtonPressed`。エッジ：`inpututil.IsKeyJustPressed`、`IsKeyJustReleased`、`IsMouseButtonJustPressed`、`IsStandardGamepadButtonJustPressed`、`AppendJustPressedTouchIDs`。
- 複数キー定数（`ebiten.KeyShift`）は`IsKeyPressed`と組み合わせて使用可能だが、「初めて押された」というイベントは報告されない。エッジのイベントは`KeyShiftLeft`または`KeyShiftRight`を使用する。
- `Append*`関数で取得したIDを再利用可能なスライスに格納する：`pads = ebiten.AppendGamepadIDs(pads[:0])`。スライスを返す形（`GamepadIDs`、`TouchIDs`、`inpututil.PressedKeys`）は廃止されています。
- `ebiten.CursorPosition`、`CursorPositionF`、`TouchPosition`から取得した位置はエンジンのデフォルトマッピングにより`Layout`座標に変換される。カスタム`DrawFinalScreen`変換も入力変換（レンダリング参照）に一致させる必要がある。

## アクションではなくキーによる操作

デバイスを1つに翻訳する  `Actions`最上部の価値  `Update`ゲームコードにはアクションのみを読み取ります。 これにより、キーボード、ゲームパッド、タッチが同等に保たれ、スクリプト入力(テスト、デモ、リプレイ)がごくわずかになります。デバイスリーダーを置き換えます。 スターターの  `input.go`完全な例である。

### 再設定可能なバインディング

```go
type Action int

const (
	ActLeft Action = iota
	ActRight
	ActJump
	actCount
)

type Bindings struct {
	Keys    [actCount][]ebiten.Key
	Buttons [actCount][]ebiten.StandardGamepadButton
}

func DefaultBindings() Bindings {
	var b Bindings
	b.Keys[ActLeft] = []ebiten.Key{ebiten.KeyArrowLeft, ebiten.KeyA}
	b.Keys[ActRight] = []ebiten.Key{ebiten.KeyArrowRight, ebiten.KeyD}
	b.Keys[ActJump] = []ebiten.Key{ebiten.KeySpace, ebiten.KeyZ}
	b.Buttons[ActLeft] = []ebiten.StandardGamepadButton{ebiten.StandardGamepadButtonLeftLeft}
	b.Buttons[ActRight] = []ebiten.StandardGamepadButton{ebiten.StandardGamepadButtonLeftRight}
	b.Buttons[ActJump] = []ebiten.StandardGamepadButton{ebiten.StandardGamepadButtonRightBottom}
	return b
}

// Held aggregates all bindings before deriving the action's press edge.
func (b *Bindings) Held(a Action, pads []ebiten.GamepadID) bool {
	for _, k := range b.Keys[a] {
		if ebiten.IsKeyPressed(k) {
			return true
		}
	}
	for _, id := range pads {
		if !ebiten.IsStandardGamepadLayoutAvailable(id) {
			continue
		}
		for _, btn := range b.Buttons[a] {
			if ebiten.IsStandardGamepadButtonPressed(id, btn) {
				return true
			}
		}
	}
	return false
}

type ActionState struct {
	Held, Pressed [actCount]bool
}

// Sample runs once at the top of each Update, including while menus are open.
func (s *ActionState) Sample(b *Bindings, pads []ebiten.GamepadID) {
	for a := Action(0); a < actCount; a++ {
		held := b.Held(a, pads)
		s.Pressed[a] = held && !s.Held[a]
		s.Held[a] = held
	}
}

// Rebind waits for the next key press and assigns it to the action.
// Call it from Update while a "press a key" prompt is shown.
func (b *Bindings) Rebind(a Action, buf []ebiten.Key) (done bool) {
	buf = inpututil.AppendJustPressedKeys(buf[:0])
	if len(buf) == 0 {
		return false
	}
	b.Keys[a] = []ebiten.Key{buf[0]}
	return true
}
```

この設定により、すべてのバインディングにおいて「上→下」というアクションエッジが定義される：最初のジャンプキーが押されているときに、2つ目のジャンプキーを押すとジャンプが再びトリガーされない。ゲームが各物理的な押下に対して1回ずつトリガーしたい場合、集約バインディングエッジを使用し、その選択を明確に記述する。軸バインディングにはデッドゾーンが必要であり、デジタルアクションには閾値が必要である。

保存データでバインディングをパーシストします(アーキテクチャとテストのリファレンスを参照)。 リバインドプロンプトを開いた入力を無視し、キャンセル/リセットおよび競合処理を提供し、拘束状態が変更されたときに再サンプリングします。 キー名を表示してください `ebiten.KeyName(key)`; 名前付き印刷可能なキーのレイアウトを反映していますが、空文字列を返す場合があります。 矢印、修飾子、およびサポートされていないプラットフォーム用のサプライラベル(たとえば、テーブル付き)  `key.String()`最後のフォールバックとして)。 エンジンニュートラルなリバインディングおよびリマッピング用 UX見てください `input-systems`.

## メニュー：キーの繰り返し動作

メニュー内で方向を保持している場合、一度だけ移動し、一時停止した後、繰り返す。`inpututil.KeyPressDuration`はキーが保持されているターン数を返す。

```go
func repeating(key ebiten.Key) bool {
	d := inpututil.KeyPressDuration(key) // ticks held, 0 if up
	return d == 1 || (d >= 20 && (d-20)%4 == 0)
}
```

`StandardGamepadButtonPressDuration`はパッドについても同じように動作する。

## ゲームパッド

- 標準レイアウト（W3C「標準ゲームパッド」）を優先する：まず`ebiten.IsStandardGamepadLayoutAvailable(id)`を確認し、次に`StandardGamepadButton*`を使用する（`RightBottom`はボトムフェイスボタン：XboxではA、PlayStationではクロス；`CenterRight`はスタート／オプション）および`StandardGamepadAxisValue`（−1…1；−1は左／上）を使用する。
- 標準マッピングを持たないパッドは、各デバイスごとに異なる`GamepadButton`／`GamepadAxisValue`インデックスを暴露するため、推測ではなく再バインドを提供する。
- スタックに死ゾーンを適用する：

```go
func stickX(id ebiten.GamepadID) float64 {
	v := ebiten.StandardGamepadAxisValue(id, ebiten.StandardGamepadAxisLeftStickHorizontal)
	const dead = 0.2
	switch {
	case v > dead:
		return (v - dead) / (1 - dead)
	case v < -dead:
		return (v + dead) / (1 - dead)
	}
	return 0
}
```

- ホットプラグ：`inpututil.AppendJustConnectedGamepadIDs`および`inpututil.IsGamepadJustDisconnected(id)`；アクティブプレイヤーのパッドが切断された場合、ゲームを一時停止する。ゲーム開始前にIDは報告されない。

## マウスとシンプルなボタン

```go
type Button struct {
	X, Y, W, H int
	armed      bool
}

func (b Button) Hover() bool {
	x, y := ebiten.CursorPosition() // already in Layout's coordinates
	return x >= b.X && x < b.X+b.W && y >= b.Y && y < b.Y+b.H
}

// Update activates only when the press began here and the release is inside.
func (b *Button) Update() bool {
	if inpututil.IsMouseButtonJustPressed(ebiten.MouseButtonLeft) {
		b.armed = b.Hover()
	}
	if inpututil.IsMouseButtonJustReleased(ebiten.MouseButtonLeft) {
		clicked := b.armed && b.Hover()
		b.armed = false
		return clicked
	}
	return false
}
```

UIがフォーカスを失ったり閉じられた場合、`armed`をリセットする。重複するウィジェットは1つの入力所有者を必要とする；タッチは特定のTouchIDに紐づけられた同じ押下元ルールを必要とする。キーボードまたはゲームパッドの確認はフォーカスされているウィジェットをアクティブにする。

カメラがある場合、逆カメラ変換（レンダリング参照）を使ってカーソルを変換する。`ebiten.Wheel()`はこのターンのスクロールオフセットを返す。`ebiten.SetCursorMode(ebiten.CursorModeCaptured)`はマウスリックをロックする。

## タッチ

`ebiten.AppendTouchIDs` には現在のタッチのリストが、`TouchPosition(id)` にはその位置が記載されています；`inpututil.AppendJustPressedTouchIDs` と `IsTouchJustReleased` はエッジ情報を提供し、`TouchPressDuration` はタップとホールドを区別します。デスクトップ版ではタッチは報告されず、モバイルアプリでは `CursorPosition` は常に (0, 0) なので、どちらの環境でもサポートする必要があります。タッチターゲットは、期待されるスケールで少なくとも約44デバイス独立ピクセル（DIP）を確保してください；小さな論理ビュー内で44ゲームピクセルのターゲットは実際には非常に大きくなることがあります。ターゲットをターゲットデバイスで確認してください。

## テキスト入力

- ラテン文字の短い入力（名前、コード）：各ターンごとに `ebiten.AppendInputChars(buf[:0])` を追加し、Backspace を `repeating(ebiten.KeyBackspace)` で処理します。
- 日本語やその他の IME 入力：`github.com/hajimehoshi/ebiten/v2/exp/textinput` は組み立て（composition）をサポートしていますが、これは実験的であり、その API は変更されています（v2.10 では `Field` が `Composer` に置き換えられ、廃止されます）。`examples/textinput` を参照してください（ピン留めバージョン）。

## デバイスのプロンプトとキャンセル

ゲームが複数のデバイスをサポートする場合、現在のバインディングと意味のある最近の入力からプロンプトを派生させ、ハードコーディングされたデフォルトキー名を使わないこと。死ゾーンと安定性ポリシーを活用し、ステッカーのずれや偶然のマウス移動によるプロンプトセットの継続的な切り替えを防ぐ。適切なフォーカス、ディスコンネクト、シーン境界において保持中のアクションをキャンセルする。入力所有者が消滅しても、タッチやキャプチャを保持しないこと。これは一時的な保持/保持/キャプチャ状態をクリーンアップし、意味論的な選択とは別に、意図的に選択されたカードやインベントリアイテムは設定モーダル中に選択を維持できる。戻り時に保持中のコントロールを整合性を保つようにし、閉じる操作がゲームプレイに漏れることを防ぐ。これは[game-ui-design](https://github.com/omer-metin/skills-for-antigravity/blob/e8dcf4e8737921a10088bd5c9eb65e81f74c051f/skills/game-ui-design/references/patterns.md)におけるプロンプト/状態の教訓を適用している
および [Three.js タッチ UI](https://github.com/majidmanzarpour/threejs-game-skills/blob/8286774b22a2566bf894dbc825825c16921866af/skills/threejs-game-ui-designer/references/ui-patterns.md)。ブラウザのポインターイベント名は、直接 Ebitengine API に変換できません。

## ブラウザ

キーボードイベントは、ゲームのキャンバスまたはiframeがフォーカスされているときだけゲームに到達します。プレイヤーにまずゲームをクリックまたはタップしてもらう（タイトル画面では自然にこれを行います）、ブラウザショートカット（Ctrl+W、F5）を避けてください。

ソース契約：[input APIs](https://github.com/hajimehoshi/ebiten/blob/v2.10.6/input.go) と [tickベースのエッジヘルパー](https://github.com/hajimehoshi/ebiten/blob/v2.10.6/inpututil/inpututil.go)。
