<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# ゲームプレイシステム：スムーズ遷移、アニメーション、パーティクル、ジュース、Tiledマップ、物理エンジン

APIベースライン:  Ebitenginev2.10.6。 アドバンスステートイン  `Update`そして、それをレンダリングする `Draw`. これらのスニペットは個々のシステムを示し、入力内容を検証し、実際のゲームにおける統合をテストする。 ゲーム設計と品質基準(デザイン・品質基準)に基づいてシステムを選択してください。

内容:  [スムーズ遷移とエイジング](#tweens-and-easing)・  [アニメーション状態](#animation-state)・  [粒子効果](#particles)・  [画面揺れとヒットストップ](#screen-shake-and-hit-stop)・  [Tiledマップ](#tiled-maps)・ [硬質体物理学(Chipmunk2D)](#rigid-body-physics-chipmunk2d)

## スムーズ遷移とエイジング

フレーム数をカウントし、秒数ではなく：スムーズ遷移は、フレームレートやヘッドレス実行においても同一に動作する。

```go
type Ease func(t float64) float64

func Linear(t float64) float64   { return t }
func OutCubic(t float64) float64 { u := 1 - t; return 1 - u*u*u }
func InOutCubic(t float64) float64 {
	if t < 0.5 {
		return 4 * t * t * t
	}
	u := -2*t + 2
	return 1 - u*u*u/2
}
func OutBack(t float64) float64 {
	const c1 = 1.70158
	const c3 = c1 + 1
	u := t - 1
	return 1 + c3*u*u*u + c1*u*u
}

// Tween moves one value from From to To over Ticks updates.
type Tween struct {
	From, To float64
	Ticks    int
	Ease     Ease
	tick     int
}

// Step advances one tick and reports whether the tween has finished.
func (tw *Tween) Step() bool {
	if tw.tick < tw.Ticks {
		tw.tick++
	}
	return tw.tick >= tw.Ticks
}

func (tw *Tween) Value() float64 {
	if tw.Ticks <= 0 {
		return tw.To
	}
	t := float64(tw.tick) / float64(tw.Ticks)
	if tw.Ease != nil {
		t = tw.Ease(t)
	}
	return tw.From + (tw.To-tw.From)*t
}
```

使用  `OutCubic`到着する物(滑り込み)について  `InOutCubic`カメラがポイント間を移動する場合、  `OutBack`ポップアップやスコアカウンターでの小幅なオーバーシュート。 キープ  UI短めのピンセット(8～20ダニ、60) TPS) 複数のプロパティの場合、0→1の進行状況に1つのトゥイーンを使用し、そこからプロパティを導出します。

## アニメーション状態

レンダリングリファレンスは、シートから切り取られたフレームを表示する。個体ごとのアニメーターは、クリップを切り替えながら進行中のアニメーションを再開せず、ワンショットクリップの最後のフレームを保持する。

読み込み時にクリップを認証する:少なくとも1つのフレームと `Hold > 0`; 通話  `Play`アニメーターを照会する前に。 使用中はクリップ構成を不変に保ちましょう。

```go
type Clip struct {
	Frames []*ebiten.Image
	Hold   int  // ticks per frame
	Loop   bool // otherwise stays on the last frame
}

type Animator struct {
	clip *Clip
	tick int
}

// Play switches clips; replaying the current clip does not restart it.
func (a *Animator) Play(c *Clip) {
	if a.clip != c {
		a.clip, a.tick = c, 0
	}
}

func (a *Animator) Update() { a.tick++ }

func (a *Animator) Done() bool {
	return !a.clip.Loop && a.tick >= len(a.clip.Frames)*a.clip.Hold
}

func (a *Animator) Frame() *ebiten.Image {
	i := a.tick / a.clip.Hold
	if a.clip.Loop {
		i %= len(a.clip.Frames)
	} else if i >= len(a.clip.Frames) {
		i = len(a.clip.Frames) - 1
	}
	return a.clip.Frames[i]
}
```

クリップを選択してください  `Update`ルール状態から (`onGround`, `vx`, `hurtTicks`)、電話  `Play`すべてのダニ、そして描画  `Frame()`で `Draw`. 対峙する鏡  `GeoM.Scale(-1, 1)`俳優が選んだ登録ピボットについて:そのピボットを原点に換算し、向きの尺度を適用してから、その俳優を世界に移す。 スプライトセンターは、選択したピボットの場合にのみ使用してください。 資産およびアニメーションの参照はフレーム登録を対象としています。

## 粒子効果

固定容量のプール、独自の乱数生成器（したがってエフェクトがゲームプレイシーケンスを変化させない）、1フレームごとに割り当てをしない：

```go
type Particle struct {
	X, Y, VX, VY float64
	Life, Max    int
	Size         float32
	Color        color.RGBA
}

type Particles struct {
	ps  []Particle
	rng *rand.Rand // cosmetic generator, separate from gameplay
}

func NewParticles(capacity int, seed uint64) *Particles {
	return &Particles{ps: make([]Particle, 0, capacity), rng: rand.New(rand.NewPCG(seed, 1))}
}

// Burst emits n particles; extra particles are dropped when the pool is full.
func (p *Particles) Burst(x, y float64, n int, speed float64, c color.RGBA) {
	for i := 0; i < n && len(p.ps) < cap(p.ps); i++ {
		a := p.rng.Float64() * 2 * math.Pi
		s := speed * (0.3 + 0.7*p.rng.Float64())
		life := 20 + p.rng.IntN(20)
		p.ps = append(p.ps, Particle{X: x, Y: y, VX: math.Cos(a) * s, VY: math.Sin(a) * s,
			Life: life, Max: life, Size: 2 + 2*p.rng.Float32(), Color: c})
	}
}

func (p *Particles) Update() {
	for i := 0; i < len(p.ps); {
		q := &p.ps[i]
		q.X += q.VX
		q.Y += q.VY
		q.VY += 0.15 // gravity
		q.VX *= 0.96 // drag
		q.Life--
		if q.Life <= 0 {
			p.ps[i] = p.ps[len(p.ps)-1]
			p.ps = p.ps[:len(p.ps)-1]
			continue
		}
		i++
	}
}

func (p *Particles) Draw(dst *ebiten.Image, camX, camY float64) {
	for _, q := range p.ps {
		k := float32(q.Life) / float32(q.Max)
		c := q.Color
		c.A = uint8(float32(c.A) * k)
		c.R, c.G, c.B = uint8(float32(c.R)*k), uint8(float32(c.G)*k), uint8(float32(c.B)*k) // premultiplied
		vector.FillRect(dst, float32(q.X-camX)-q.Size/2, float32(q.Y-camY)-q.Size/2, q.Size, q.Size, c, true)
	}
}

func (p *Particles) Len() int { return len(p.ps) }
```

ルールの出来事から突然の火花が散る(`Landed`, `Coin`, `Hit`ルールの内側からではなく。 色はあらかじめ重ね合わせられており、色あせたスケールはR、G、B、Aが一緒に表示されます。 ターゲットデバイスで予想される粒子数をプロファイルします。 個々の図形描画がボトルネックとなる場合は、1つの粒子ごとに予めレンダリングされた小さな画像を描きましょう  `DrawImage`またはバッチジオメトリ付き  `DrawTriangles32`(その  `uint32`インデックスは65,536頂点に上限が設定されていません  `uint16`インデックスの `DrawTriangles`) サンプルは滑らかなジオメトリをアンチエイリアスにする。代わりに、意図的なピクセルアートは一貫したスナップグリッドを必要とする。

## 画面揺れとヒットストップ

イベントの意味と頻度に基づいてフィードバックを選択する。日常的な行動は、まれな決定的な行動に余裕を残すべきであり、静かなパズルには揺れをまったく必要としない。各反応を制限されたエングルフとして扱い、静止に戻る。繰り返しのトリガーは、明確なポリシーに基づいて拡張・置き換え・蓄積するべきであり、それぞれが過去のスケールや停止値を元に戻すスムーズ遷移を開始するべきではない。

受け入れられたルールイベントごとに1回だけフィードバックを発生させ、攻撃が保持されているたびや2つのボディが重なり合う間のすべての`Draw`に対しては発生させない。視覚的なスクラッチ、フラッシュ、カメラオフセットは衝突状態と分離され、ゲームプレイにおけるカウンターバックはルール効果であり、シミュレーション内に属する。ヒットストップ中にUI/入力が進むようにし、意図されたバッファリングアクションを保持する。アセットとアニメーションの参照では、接触マーカー、ヒットボックス、音声の一致を確認する。

この処理は`game-feel`から導入された重要度/減衰原則を適用する。必要なチャンネル数は存在しない。エイジングはUIやポーズの安定化に有効であり、定速の弾、正確なメートル、一部のアート方向は線形で維持すべきである。フィードバックパッケージが大きくなっても、ルールが不明瞭であれば補償できない。

```go
// Juice holds presentation-only timers. Gameplay reads Frozen() to skip
// simulation ticks during hit-stop; Draw reads Offset() for the camera.
type Juice struct {
	trauma float64 // 0..1, decays every tick
	freeze int
	tick   int
}

func (j *Juice) Shake(amount float64) { j.trauma = math.Min(1, j.trauma+amount) }
func (j *Juice) HitStop(ticks int)    { j.freeze = max(j.freeze, ticks) }
func (j *Juice) Frozen() bool         { return j.freeze > 0 }

func (j *Juice) Update() {
	j.tick++
	if j.freeze > 0 {
		j.freeze--
	}
	j.trauma = math.Max(0, j.trauma-1.0/30) // gone after half a second
}

// Offset is smooth noise scaled by trauma², so small hits barely move the
// screen and big ones shake hard. maxPx of 6-8 suits a 320-640 px screen.
func (j *Juice) Offset(maxPx float64) (float64, float64) {
	s := j.trauma * j.trauma * maxPx
	t := float64(j.tick)
	return s * (math.Sin(t*1.7) + math.Sin(t*3.1)) / 2, s * (math.Sin(t*2.3+1) + math.Sin(t*4.3)) / 2
}
```

- `Update` において、サンプル `frozen := juice.Frozen()` **前に** `juice.Update()` を実行します。その後、`frozen` が true であればシミュレーションをスキップし、そうでなければルールを適用し、新たに発生した hit-stop 要求を処理します。これにより、`HitStop(N)` に対してちょうど N 個のシミュレーションターンが凍結されます。N=1 でも含みます。入力のサンプリングとプレゼンテーションの更新を継続し、ゲームが保持すべきアクションをバッファに保存します。
- `Draw`において：カメラ位置に`juice.Offset(8)`を加える。
- 60TPSの初期値例：重いヒットは`HitStop(3–6)`と`Shake(0.4–0.6)`を使用する可能性がある。ゲームのペースとフィードバックの階層に合わせて調整する。多くのジャンルではヒットストップやシェイクを必要としない。
- 「画面シェイクを減らす」オプションを提供し、`maxPx`を0にスケーリングする（テキストおよびUIの参照、アクセシビリティ）。

## Tiledマップ

タイルベースのレベルについては、タイルマップのリファレンス(map-loader サブセットおよび統合ノート)をお読みください。 これは任意です。グリッド、作成されたGoデータ、およびその他のレベル形式は有効です。 レンダリングされたピクセルをクエリするのではなく、ルールレイヤー内に衝突/スポーンデータを保存してください。

## 硬質体物理学(Chipmunk2D)

軸方向に並んだタイル移動の場合は、スタートアップの`world`ソルバーが小さなテスト可能な初期点となる。傾斜、移動プラットフォーム、一方向表面、連続衝突には追加ルールが必要である。スタック、ラッグドール、ロープ、車両、物理パズルには物理エンジンを考慮する。`github.com/jakecoffman/cp/v2`はChipmunk2Dの純粋Go版である。

```go
package game

import (
	"github.com/hajimehoshi/ebiten/v2"
	"github.com/jakecoffman/cp/v2"
)

// Rigid-body physics with Chipmunk2D's Go port. Units are your world
// units (pixels here); y grows downward like the screen, so gravity is +y.

type Physics struct {
	Space       *cp.Space
	StepSeconds float64 // fixed positive simulation step; default assumes 60 TPS
}

func NewPhysics() *Physics {
	s := cp.NewSpace()
	s.SetGravity(cp.Vector{X: 0, Y: 600})
	s.Iterations = 10
	return &Physics{Space: s, StepSeconds: 1.0 / 60}
}

// AddGround adds a static segment (floors, walls, slopes).
func (p *Physics) AddGround(x0, y0, x1, y1 float64) {
	seg := cp.NewSegment(p.Space.StaticBody, cp.Vector{X: x0, Y: y0}, cp.Vector{X: x1, Y: y1}, 2)
	seg.SetFriction(0.8)
	seg.SetElasticity(0.3)
	p.Space.AddShape(seg)
}

func (p *Physics) AddBall(x, y, r, mass float64) *cp.Body {
	b := p.Space.AddBody(cp.NewBody(mass, cp.MomentForCircle(mass, 0, r, cp.Vector{})))
	b.SetPosition(cp.Vector{X: x, Y: y})
	sh := p.Space.AddShape(cp.NewCircle(b, r, cp.Vector{}))
	sh.SetFriction(0.6)
	sh.SetElasticity(0.5)
	return b
}

func (p *Physics) AddBox(x, y, w, h, mass float64) *cp.Body {
	b := p.Space.AddBody(cp.NewBody(mass, cp.MomentForBox(mass, w, h)))
	b.SetPosition(cp.Vector{X: x, Y: y})
	sh := p.Space.AddShape(cp.NewBox(b, w, h, 0))
	sh.SetFriction(0.7)
	return b
}

// Update steps with the fixed tick length. Never pass a measured frame time.
func (p *Physics) Update() {
	p.Space.Step(p.StepSeconds)
}

// DrawBody draws img centred on a body, rotated with it.
func DrawBody(dst, img *ebiten.Image, b *cp.Body, camX, camY float64) {
	w, h := img.Bounds().Dx(), img.Bounds().Dy()
	op := &ebiten.DrawImageOptions{}
	op.GeoM.Translate(-float64(w)/2, -float64(h)/2)
	op.GeoM.Rotate(b.Angle())
	pos := b.Position()
	op.GeoM.Translate(pos.X-camX, pos.Y-camY)
	op.Filter = ebiten.FilterLinear // rotated sprites look better filtered
	dst.DrawImage(img, op)
}
```

- 選定されたシミュレーションレートに応じた正の固定`StepSeconds`を初期化し、シミュレーションターンごとに1回だけステップを行う。この固定ターン積分にレンダリングフレームの測定時間は投入しない。シミュレーションが停止または遅延している場合でも、入力/UIは進むようにする。`SyncWithFPS`は正の固定TPSではない。
- 一貫性のある単位を選択し、許容範囲、重力、タイムステップ、およびソルバー設定を一緒に調整できます。 数値スケールと極端な質量比は安定性に影響を与える。特定のピクセルサイズや質量は普遍的な要件ではない。
- 衝突コールバック(`space.NewCollisionHandler`)は`Step`内で実行され、その場でイベントを記録し、ステップ後に反応する。タイルルールと同じように反応する。
- アート方向に合わせて回転スプライトフィルタリングを選択する。無限のモーメント(`cp.NewBody`と`math.Inf(1)`)はトルクによる角加速度を防ぎ、これはゲームプレイ制約であり、必須のピクセルアート技術ではない。
- `github.com/solarlune/resolv`は動的効果（形状、レーザー、交差テスト）なしの衝突検出の軽量代替案である。

ソース契約：[Chipmunk2D ポート側へ移動](https://github.com/jakecoffman/cp)
