<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# レンダリング

API ベースライン: Ebitengine v2.10.6。スニペットは個別のパターンを示しているが、プロジェクトに必要なインポート、初期化、検証を追加する必要がある。

## コンテンツ

- [画像は GPU リソース](#images-are-gpu-resources)
- [変換](#transforms)
- [スプライトシートとアニメーション](#sprite-sheets-and-animation)
- [色とブレンド](#colour-and-blending)
- [形状](#shapes)
- [カメラ](#camera)
- [タイルマップ](#tilemaps)
- [レイヤーとオフスクリーン](#layers-and-offscreens)
- [スクリーンサイズ、スケーリングおよび HiDPI](#screen-size-scaling-and-hidpi)
- [パフォーマンスチェックリスト](#performance-checklist)

## 画像は GPU リソース

- ロード時またはレベル開始時に再利用可能な画像を作成する。繰り返しの `NewImage`、`NewImageFromImage` およびホットパスでのデコードは、割り当ておよびアップロードコストを引き起こす可能性があるため、スローダウンがそれらに帰因される前にプロファイリングを行うこと。
- Ebitengine は小さな画像を共有アタラスに自動的にまとめる。自前でアタラスを作成する必要はない。1つの画像としてスプライトシートを保持し、`SubImage` でフレームを切り抜くこと。
- ピクセルを読み戻す (`At`, `ReadPixels`) は GPU を待つ。スクリーンショットやテストにのみ使用する。`ReadPixels` は `RunGame` が開始される前に実行できない。
- 画面を別の画像に描画しない。AをBに、BをAに描画しない。また、同じフレーム内で画像をソースとして使用した後にその画像のピクセルを変更しない。こうした操作は、追加の処理を強制する。

### 埋め込まれたPNGを1回だけデコードする。

```go
//go:embed assets/*.png
var assetsFS embed.FS

func loadImage(path string) (*ebiten.Image, error) {
	b, err := assetsFS.ReadFile(path)
	if err != nil {
		return nil, err
	}
	img, _, err := image.Decode(bytes.NewReader(b)) // import _ "image/png"
	if err != nil {
		return nil, err
	}
	return ebiten.NewImageFromImage(img), nil
}
```

## 変換

`GeoM` オペレーションは呼び出された順番に適用される。スプライトの中心を原点に移動し、拡大、回転、その後位置を設定するようにする。

```go
func drawSprite(dst, img *ebiten.Image, x, y, angle, scale float64) {
	w, h := img.Bounds().Dx(), img.Bounds().Dy()
	op := &ebiten.DrawImageOptions{}
	op.GeoM.Translate(-float64(w)/2, -float64(h)/2) // 1. pivot to origin
	op.GeoM.Scale(scale, scale)                     // 2. scale
	op.GeoM.Rotate(angle)                           // 3. rotate (radians)
	op.GeoM.Translate(x, y)                         // 4. place in the world
	dst.DrawImage(img, op)
}
```

オプションはループ内で再利用可能であり、各スプライトごとに変化するフィールド（包括 `GeoM` および `ColorScale`）をすべてリセットする。ローカルオプション値はスタック上に残ることが多く、描画ごとに1つを作成するだけでもヒープ割り当てを証明するわけではない。

## スプライトシートとアニメーション

```go
type Anim struct {
	frames        []*ebiten.Image
	ticksPerFrame int
}

func NewAnim(sheet *ebiten.Image, frameW, frameH, count, ticksPerFrame int) *Anim {
	a := &Anim{ticksPerFrame: ticksPerFrame}
	for i := 0; i < count; i++ {
		x := i * frameW
		// SubImage shares the sheet's pixels; frames batch together when drawn.
		a.frames = append(a.frames, sheet.SubImage(image.Rect(x, 0, x+frameW, frameH)).(*ebiten.Image))
	}
	return a
}

// Frame picks the frame for a tick counted in Update; Draw only reads it.
func (a *Anim) Frame(tick int) *ebiten.Image {
	return a.frames[(tick/a.ticksPerFrame)%len(a.frames)]
}
```

`FilterLinear` を使用または非整数スケールで描画する場合、シート内のフレーム間には少なくとも1つの透過ピクセルを残す必要がある。そうでなければ、隣接するフレームがエッジでブレインする。ロード時にフレームのサイズ、数、フレームごとのターン数を検証する。`Anim.Frame` は空フレームや正のターン期間を持つフレームを前提としている。

## 色とブレンド

`ColorScale` はプリマルチplied色を乗算する：`ScaleAlpha(a)` は全体のスプライトをフェードさせる。`Blend` は合成方法（`ebiten.BlendLighter` は加算光）を選択する。`DrawImageOptions.ColorM` および `CompositeMode` は v2.5 以降で廃止されている。完全な色行列を実現するためには `ColorScale`、`Blend`、または `colorm` パッケージを使用する。

```go
func drawGlow(dst, img *ebiten.Image, x, y float64, alpha float32) {
	op := &ebiten.DrawImageOptions{}
	op.GeoM.Translate(x, y)
	op.ColorScale.Scale(1, 0.8, 0.4, 1) // warm tint
	op.ColorScale.ScaleAlpha(alpha)     // fade (premultiplied: scales RGB too)
	op.Blend = ebiten.BlendLighter      // additive
	dst.DrawImage(img, op)
}
```

## 形状

`vector.FillRect`, `StrokeRect`, `StrokeLine`, `FillCircle`, `StrokeCircle` は `float32` 坐標、色および `antialias` フラグを取る；`Stroke*` 関数はさらに色の前に `float32` `strokeWidth` を取る。`true` を使用して滑らかな幾何学を実現；意図的なピクセルアートのエッジは `false` を使用する。（v2.9 で `DrawFilledRect`/`DrawFilledCircle` が `FillRect`/`FillCircle` にリネームされた）。他の形状については、`vector.Path` を構築する。

```go
func drawStar(dst *ebiten.Image, cx, cy, r float32) {
	var p vector.Path
	for i := 0; i < 10; i++ {
		rad := r
		if i%2 == 1 {
			rad = r * 0.45
		}
		a := float64(i)*math.Pi/5 - math.Pi/2
		x, y := cx+rad*float32(math.Cos(a)), cy+rad*float32(math.Sin(a))
		if i == 0 {
			p.MoveTo(x, y)
		} else {
			p.LineTo(x, y)
		}
	}
	p.Close()
	op := &vector.DrawPathOptions{AntiAlias: true}
	op.ColorScale.Scale(1, 0.85, 0.2, 1)
	vector.FillPath(dst, &p, nil, op)
}
```

変化しない形状は、読み込み時に画像に一度描画し、その後スプライトとして描画するだけで済む

## カメラ

ゲームオブジェクトは世界座標で保持され、`Draw` で変換される。

```go
type Camera struct {
	X, Y float64 // world point at the screen centre
	Zoom float64 // initialize to 1; must stay positive for inverse mapping
}

func (c Camera) Apply(geo *ebiten.GeoM, screenW, screenH float64) {
	geo.Translate(-c.X, -c.Y)
	geo.Scale(c.Zoom, c.Zoom)
	geo.Translate(math.Round(screenW/2), math.Round(screenH/2))
}

// ScreenToWorld converts a cursor position (already in logical pixels).
func (c Camera) ScreenToWorld(sx, sy, screenW, screenH float64) (float64, float64) {
	var g ebiten.GeoM
	c.Apply(&g, screenW, screenH)
	g.Invert()
	return g.Apply(sx, sy)
}
```

1つのスプライトごとに `op.GeoM.Reset()` を取得し、スプライトの世界位置に変換した後、`op.GeoM.Concat(cameraGeoM)` を適用する。ピクセルアートでズームがなければ、フレームごとにカメラ位置を丸め、整数スプライト位置に加算することで、すべてが1ピクセルずつ動くようにする；各スプライトを個別に丸めると、それらが互いにジャッジングするようになる。

滑らかなフォロイングは `Update` に属する（1ターンごとに一定の距離の分だけ移動し、レベルの範囲内に収まるように制限する）；スターターの `playScene` に従う。

## タイルマップ

カメラから見えるセル範囲を計算し、その範囲内のセルだけを描画する；空のセルはスキップする。1つのタイルセット画像からすべてのタイルを1つのループで描画することで、バッチ処理を行う。静的なレイヤーについては、見えるサイズのチャンクをキャッシュするのも検討する。全マップ画像は、追加の GPU コストを含めても幅×高さ×4バイトで使用され、デバイステクスチャの制限を超える可能性があるため、そのサイズと読み込みコストが許容される場合にのみ使用する。

## レイヤーとオフスクリーン

オフスクリーンは、  `ebiten.NewImage(w, h)`あなた  `Clear()`各フレームに描画し、画面に描画します(照明用、ミニマップ用、滑らかな下にピクセル化されたレイヤー用) UI) 一度作成してください。サイズを変更しなければならない場合にのみ再作成してください。

## スクリーンサイズ、スケーリングおよび HiDPI

`Layout` が論理的なスクリーンを決定する。3つの一般的な選択肢は：

| 目的 | `Layout` は返す | 補足 |
| --- | --- | --- |
| ピクセルアート | 固定された小さなサイズ、e.g。320×18及 | 以下のビュー/サンプリングポリシーを選択 |
| サイズが一定の設計でスムーズにスケーリング | 固定されたサイズ、e.g。1280×720 | letterboxed; `FilterLinear` によるアート |
| UI がすべての領域を活用するもの | 外側のサイズ | レイアウトコードは任意のサイズに対応する必要がある |

デフォルトの最終画面レンダラーからスタートする。v2.10.6 では、整数スケールでは最も近いサンプリング、`FilterPixelated` で分数拡大、縮小では線形フィルタリングを使用する。これはエンジンの一致する入力変換を維持する。実際にサポートするウィンドウサイズとデバイススケールファクターを確認する。

厳密な整数拡大には意図的なビューポートポリシーが必要である。`FinalScreenDrawer` を使用する場合、提供されたデフォルトマトリクス **D** を保持し、自作のプレゼンテーションマトリクス **P** を使用する。Ebitengine によって返されたカーソルおよびタッチ位置は D を使用しているため、ヒットテスト前に `P⁻¹(D(position))` で変換し、レターボックスバー内のポイントは拒否する。サイズ変更後および HiDPI ディスプレイでのクリックテストを行う。物理的なウィンドウが論理スクリーンより小さい場合の振る舞いを定義する：スケールを1以上に強制することでゲームがカットされるのではなく、フィットされるべきである。入力駆動型ゲームに独自の描画のみのスケーリング関数を貼り付けるべきではない。

HiDPI ディスプレイでの鋭いテキストおよびベクターを実現するには、`LayoutF` を実装し、デバイススケールファクターを乗算して、その同じ要因で座標をスケーリングした上で描画する：

```go
func (g *Game) LayoutF(outsideW, outsideH float64) (float64, float64) {
	s := ebiten.Monitor().DeviceScaleFactor()
	return outsideW * s, outsideH * s
}
```

`ebiten.DeviceScaleFactor()` は v2.6 以降で廃止されている；`ebiten.Monitor().DeviceScaleFactor()` を使用する。

## パフォーマンスチェックリスト

1. 描画コマンドの数をカウント：`-tags=ebitenginedebug` を使用して構築し、ログを読み取る。1フレームあたり多くのコマンドは、インターレイドされたソース画像、ブレンドやフィルタ、テクスチャアタスの境界を意味する。重複や透過性を維持するように、描画の順序が保たれる場合のみ、互換性のある描画をグループ化する。
2. 開発中に `ebiten.ActualFPS()` と `ebiten.ActualTPS()` を `ebitenutil.DebugPrint` で表示する。
3. ホットパススライス (`buf[:0]`), 画像、および測定された割り当て量の多いリソースを再利用する。フレーム時間／割り当て予算をプロファイリングから選択するのではなく、どこでもゼロ割り当てを強制しない。
4. スクリプト実行前に CPU を `runtime/pprof` でプロファイリングする。
5. `ebiten.SetVsyncEnabled(false)` は未制限のレンダリングコストを測定するのに役立つ；リリース時には意図的なフレームペースポリシーを維持する。

選択したターゲットに対して、フレームタイムの予算を設定し、代表的な高密度コンテンツ、トランジション、および応急なアセット/グリフ負荷を行使して設定する。 スローフレームや負荷スパイク、および平均を追跡する FPS. A  60 Hzプレゼンテーション間隔は約です 16.67 ms; それは普遍的な要件ではなく、選ばれた対象である。  CPU期間  `Draw`ありませんか  GPU完了時刻および無被上限の隠し捕獲は、ペーシングテストではない。

プロファイリングにより、非必須かつコストの高いAI／パスクエリが特定された場合、それらを固定シミュレーションターンにわたって分散し、安定したエンティティベースのフェーズで処理することを検討してください。衝突判定に必須な移動をスキップしないでください。ルール更新は`Draw`に紐づけ、オフスクリーンレンダリングのカリングがゲームプレイを停止させないよう注意してください。これらは[ゲーム開発者のパフォーマンスガイド](https://github.com/Jeffallan/claude-skills/blob/02b05028ba6c93f7aed45314b15c0dd5abead9d6/skills/game-developer/references/performance-optimization.md)の条件付き適用であり、プーリング、LOD、またはECSを追加する必要があるという要件ではありません。エンジンに依存しないプロファイリングおよび予算計画を行うには、`performance-optimization`を併用してください。

アートセット／スプライト登録チェックについては、アセットとアニメーションの参照を参照。Kageに関しては、ピン留めされたエンジンのシェーダドキュメントまたはその `writing-kage-shaders` スキルを確認する。

ソース契約：[デフォルトの最終画面レンダラー](https://github.com/hajimehoshi/ebiten/blob/v2.10.6/gameforui.go)、[入力座標の変換](https://github.com/hajimehoshi/ebiten/blob/v2.10.6/internal/ui/context.go)、[パフォーマンスガイド](https://ebitengine.org/en/documents/performancetips.html)。
