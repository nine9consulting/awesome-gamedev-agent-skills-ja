<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# アーキテクチャとテスト

API ベースライン: Ebitengine v2.10.6。スニペットはパターンを示しており、プロダクションプロジェクトではインポート、初期化、検証を提供する必要があります。

## コンテンツ

- [パッケージ構成](#package-layout)
- [シーン](#scenes)
- [リソースおよびコールバックのライフタイム](#resource-and-callback-lifetime)
- [エンティティ](#entities)
- [ランダム性](#randomness)
- [節約](#saving)
- [テスト](#testing)
- [デバッグ](#debugging)

## パッケージ構成

```text
mygame/
├── go.mod
├── main.go          # flags, window setup, ebiten.RunGame
├── game.go          # type Game: Update/Draw/Layout, scene switching
├── input.go         # devices -> actions
├── assets.go        # //go:embed + decoding, done once
├── sound.go         # audio context and players
├── scenes.go        # title, play, results...
├── world/           # rules: no Ebitengine import, unit-tested
└── assets/          # png, ogg, wav, ttf + licence files
```

キーポイント  `main`薄い。 ルール決定  *何が起こるか*(移動、衝突、スコア、ターンの順序、カード効果、AI)は、パッケージ内でテストが簡単です Ebitengine明示的な入力と必要に応じてシミュレーション手順を使用する。 その後、テストが可能です  `go test`どのマシンでも再生され、サーバー上で再利用されます。 スターターの  `world`この分割はパッケージです。

## シーン

シーンは自身の状態を持ち、`Update`および`Draw`を実装する。ターンごとにシーンを切り替えることにより、シーンが上層に重ねられた場合（一時停止、対話、インベントリなど）スタックを保持する。

```go
type Scene interface {
	Update(m *Manager) error
	Draw(screen *ebiten.Image)
}

type Manager struct {
	stack   []Scene // top is active; lower scenes stay drawn (pause overlays)
	next    Scene
	fade    int // ticks left in the current fade
	fadeLen int
}

func (m *Manager) Push(s Scene) { m.stack = append(m.stack, s) }
func (m *Manager) Pop()         { m.stack = m.stack[:len(m.stack)-1] }

// Replace fades out, swaps the whole stack for s, and fades in.
func (m *Manager) Replace(s Scene, ticks int) {
	ticks = max(0, ticks)
	m.next, m.fade, m.fadeLen = s, ticks*2, ticks
}

func (m *Manager) Update() error {
	if m.fade == 0 && m.next != nil { // zero-length transition: next tick
		m.stack, m.next = []Scene{m.next}, nil
	}
	if m.fade > 0 {
		m.fade--
		if m.fade == m.fadeLen && m.next != nil { // midpoint: screen is black
			m.stack, m.next = []Scene{m.next}, nil
		}
		return nil // ignore input while fading
	}
	return m.stack[len(m.stack)-1].Update(m)
}

func (m *Manager) Draw(screen *ebiten.Image) {
	for _, s := range m.stack {
		s.Draw(screen)
	}
	if m.fade > 0 {
		t := float32(m.fade-m.fadeLen) / float32(m.fadeLen) // 1 -> 0 while fading out
		if t < 0 {
			t = -t // 0 -> 1 while fading in
		}
		alpha := uint8(255 * (1 - t))
		w, h := screen.Bounds().Dx(), screen.Bounds().Dy()
		vector.FillRect(screen, 0, 0, float32(w), float32(h), color.RGBA{0, 0, 0, alpha}, false)
	}
}
```

シーンが作成された際にレベルの重いアセットをロードし、フェード中にロードしない。マネージャーを初期化する際はスタックが空でないよう設定し、最終シーンをポップしないようにし、呼び出し境界でnilの置き換えを拒否する。プレイを停止させるようなロードは、ロードシーンと意図的なCPUのデコード/GPUのアップロードポリシーを用いる。

## リソースおよびコールバックのライフタイム

シーンの読み込みジョブ、キャッシュされたリソース、サブスクリプション、タイマー、オーディオストリームに対して、所有権を明確にしてください。 必要に応じて同じアセットの重複負荷を重複で展開するが、飛行中のエントリが明確に失敗しているため、再試行が実際に実行できる。 共有リソースは、あるシーンで使用が停止したからといって、リリースされてはなりません。

非同期処理の場合は、結果にシーン／リクエスト生成タグを付与します。その所有者が現在の状態である場合のみ、更新境界で適用します；移動または再起動後に遅延した完了はキャンセルまたは破棄します。シーンリスナーの登録を解除し、所有するワーカーを終了させることで、画面を再訪した際にイベントが二重トリガーされません。失敗が回復可能である場合、現在動作中のシーンを置き換える前に次のシーンを読み込み、検証します。これは[ゲームエンジン](https://github.com/github/awesome-copilot/blob/2d4b998d2df28917074ee33db45c9601484c72ad/skills/game-engine/references/game-engine-core-principles.md)のリソースおよびシーンライフサイクル原則を適用しています。これは、すべてのGoゲームに参照カウンターマネージャー、ECSまたはカスタムアロケーターを必要としません。

## エンティティ

スライスされたプレーン構造は、有用な出発点です。 ホットパスで容量を再利用する。構造体だけでは、割り当ての無料更新を保証するものではない。 エンティティの順序が重要でない場合にのみ、最後の要素と交換して削除します。

```go
type Bullet struct {
	X, Y, VX, VY float64
	Life         int
}

func stepBullets(bs []Bullet) []Bullet {
	for i := 0; i < len(bs); {
		b := &bs[i]
		b.X += b.VX
		b.Y += b.VY
		b.Life--
		if b.Life <= 0 {
			bs[i] = bs[len(bs)-1]
			bs = bs[:len(bs)-1]
			continue
		}
		i++
	}
	return bs
}
```

- プラットフォームゲームおよび上向きゲームにおける衝突判定：1軸ずつ移動し、タイルグリッドに対して解決する（初期の`world.moveX`/`moveY`）。衝突プロファイリングが要る場合、広範囲のフェーズ（たとえば一様グリッド）を採用する。
- 高速物体は1つのダニで薄い壁を通過できる。衝突型またはコライダーの形状に選択されたサブステップを使用する。 高速とコーナーをテストする。スターターの軸分離型グリッドソルバーは、一般的な物理エンジンではない。
- 出来事(飛び降り、着陸、衝突)として、出来事の中で起こった出来事を収集し、プレゼンテーション層に音を再生させ、それらから粒子を発生させる。

## ランダム性

ゲーム状態が所有するシードジェネレータを使用して、同じ入力シーケンス、内容、ルールバージョン、更新順序で実行を再現できます。

```go
func newRNG(seed uint64) *rand.Rand {
	return rand.New(rand.NewPCG(seed, seed^0x9e3779b97f4a7c15))
}
```

(`math/rand/v2`.) ゲームプレイと装飾効果を別々のジェネレータで管理するようにし、パーティクルがゲームプレイシーケンスを変えることを防ぐ。シードだけでは不十分である：マップの反復順序やウォールクロック時間に基づくゲームプレイ決定を避けること。また、リプレイ時には入力とゲームバージョンを記録する。

## 節約

```go
type SaveData struct {
	Version  int  `json:"version"`
	BestTime int  `json:"best_time_ticks"`
	Muted    bool `json:"muted"`
}

func savePath(game string) (string, error) {
	dir, err := os.UserConfigDir()
	if err != nil {
		return "", err
	}
	return filepath.Join(dir, game, "save.json"), nil
}

func Save(game string, d SaveData) error {
	p, err := savePath(game)
	if err != nil {
		return err
	}
	if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
		return err
	}
	b, err := json.MarshalIndent(d, "", "  ")
	if err != nil {
		return err
	}
	f, err := os.CreateTemp(filepath.Dir(p), ".save-*.tmp")
	if err != nil {
		return err
	}
	tmp := f.Name()
	defer os.Remove(tmp)
	if _, err := f.Write(b); err != nil {
		f.Close()
		return err
	}
	if err := f.Sync(); err != nil {
		f.Close()
		return err
	}
	if err := f.Close(); err != nil {
		return err
	}
	return os.Rename(tmp, p)
}

func Load(game string) (SaveData, error) {
	d := SaveData{Version: 1}
	p, err := savePath(game)
	if err != nil {
		return d, err
	}
	b, err := os.ReadFile(p)
	if errors.Is(err, fs.ErrNotExist) {
		return d, nil // first run
	}
	if err != nil {
		return d, err
	}
	if err := json.Unmarshal(b, &d); err != nil {
		return d, err
	}
	return d, nil
}
```

- これは、古い保存を置き換える前に、別の一時ファイルを書き込みます。 これは普遍的な衝突安全保証ではありません。GoはUnixi以外のプラットフォームでのアトミックネームの公開を約束せず、電力損失の耐久性にはディレクトリ同期やプラットフォーム固有の交換が必要となることがあります。 セーブ損失が重要な場合に備えて、有効なバックアップを保管してください。 使用前に、デコードされたバージョンをシリアル化して保存し、検証/マイグレートします。
- 終了前に保存：`ebiten.SetWindowClosingHandled(true)`、その後`Update`で`ebiten.IsWindowBeingClosed()`をチェックし、保存して`ebiten.Termination`を返す。これはデスクトップの終了リクエストを処理し、プロセスの終了、ブラウザのアンロード、モバイル終了とは異なる。適切なチェックポイントでの進行状況を保存する。
- ブラウザはユーザー設定ディレクトリを持たないため、小さなセーブを`localStorage`から`syscall/js`に格納し、`//go:build js`ファイルで保護する。
- フォーマットバージョンを含め、サポートされている古いフォーマットを移行し、サポートされていないバージョンは無視し、それらを上書きしない。検証されたバックアップから誤ったデータを回復するか、回復可能なエラーを表示する。エンジンに依存しないセーブ設計および移行については、`save-systems`を参照。

## テスト

制御されたアクションシーケンスや、状態/画像診断の一致確認については、プレイテスト診断リファレンスを参照してください。以下のキャプチャヘルパーはピクセルを記録するだけであり、完全なインタラクションが成功したことを確認するものではありません。

1. **ルール:** `go test ./world/...` にテーブルテストと固定シードを適用する。世界をスクリプトされた入力で N フレーム進めて、位置、スコア、イベントをアサートする。決定性テスト（同じ入力で2回、同じ状態になる）を追加する。
2. **静的チェック:** `go vet ./...` およびスキルの `scripts/check_ebitengine.py .`。チェックはヒューリスティックであり、正しいコードの証明や API サポートとはならない。
3. **スモークテスト（レンダリング）:** をスクリプト入力で実行し、1フレームをキャプチャ（スタートアップ時の `-demo -shot FILE -shot-tick N`）を行う。Linux で `xvfb-run -a` を使用し、サウンドカードがない場合は空のオーディオデバイスを指定（オーディオリファレンスを参照）。PNG を確認し、リグレッションチェックでは小さなチャンネル許容誤差を持つ保存画像と比較する。GPU ドライバーの違いがあるため。
4. **オプトインVMテスト:** がプロジェクトのピン留めバージョンに存在する場合、Ebitengine の `run-ebitengine-app-headless` スキルが実験的 `exp/vmhost` パッケージを駆動する。このパッケージは、キーボード/マウス/タッチ/ゲームパッドの注入入力、リアルタイムより速いターン、フレーム読み取り、観測されたオーディオを含む。`ebitenginevmguest` でアプリを再構築し、`EBITENGINE_VM_ENDPOINT` を設定するか、あるいは `RunGameOptions.VMGuestEndpoint` を使用する。エンジンバージョンが一致し、ホスト用のグラフィックス環境が必要であり、ソフトウェアレンダラーではない。
5. **ビルド:** がアドバタイズされたターゲットをコンパイル（プロジェクトとビルドリファレンスを参照）し、そのターゲット環境で生成されたアーテファクトを実行する。コンパイルだけではパッケージング、SDK、入力、ストレージ、オーディオの検証は行われない。
6. **人々:** が実際にプレイされたときの感覚、難易度、オーディオ品質はまだ誰かがプレイする必要がある。確認されていない項目を報告する。

Linuxでは、グラフィックスベースのEbitengineパッケージをインポートするテストは、テスト内で`RunGame`を呼び出さなくてもディスプレイを初期化する必要がある場合がある。そのようなテストは`xvfb-run -a`の下で実行する。エンジンに依存しない純粋ルールテストを維持する。

ゲーム内部からフレームをキャプチャする（`Draw`からの呼び出し；ピクセルはプリマルチplied RGBAであり、画面が不透明の場合にそれは直線的なRGBAに等しい）：

```go
func savePNG(screen *ebiten.Image, path string) error {
	img := image.NewRGBA(screen.Bounds())
	screen.ReadPixels(img.Pix)
	f, err := os.Create(path)
	if err != nil {
		return err
	}
	if err := png.Encode(f, img); err != nil {
		f.Close()
		return err
	}
	return f.Close()
}
```

## デバッグ

- `ebitenutil.DebugPrint(screen, fmt.Sprintf("TPS %.1f FPS %.1f", ebiten.ActualTPS(), ebiten.ActualFPS()))`.
- `go run -tags=ebitenginedebug .`は各フレームごとに発行された描画コマンドをログに記録する。
- デスクトップゲームでは、フォーカスが外れた状態でも実行が継続されます（`ebiten.SetRunnableOnUnfocused`のデフォルト動作）；`false`を呼び出すことで背景で一時停止できます。ブラウザは背景タブを自動で制限します。
- `Update`から返されたエラーはゲームを停止し、`RunGame`から戻ってきます；シーン内部で深く`log.Fatal`を返すのではなく、エラーをラップして返す必要があります。

ソース契約：[ゲームループとフォーカスポリシー](https://github.com/hajimehoshi/ebiten/blob/v2.10.6/run.go) と [Goファイルの置換保証](https://pkg.go.dev/os#Rename)。
