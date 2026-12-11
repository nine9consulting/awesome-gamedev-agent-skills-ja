<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 音声

Ebitengine v2.10、パッケージ`github.com/hajimehoshi/ebiten/v2/audio`に`wav`、`vorbis`、`mp3`デコーダを含む。APIベースライン：v2.10.6。スニペットはプロジェクトのインポートと呼び出し側のエラーハンドリングを必要とする。

## コンテンツ

- [ルール](#rules)
- [効果と音楽](#effects-and-music)
- [ブラウザおよびモバイル](#browsers-and-mobile)
- [音声デバイスを持たないマシン](#machines-without-a-sound-device)
- [音声の設計](#designing-the-sounds)

## ルール

- **1プロセス1コンテキスト** `audio.NewContext(rate)` が2回目の呼び出しで `audio: context is already created` を発生させる。開始時に作成し、それを周辺に渡す；`audio.CurrentContext()` はそれを返す
- **1サンプルレート** 48000 は安全なデフォルト値（44100 も動作する）であり、すべてのプレイヤーはコンテキストの周波数で動作する
- **デコーダとリサンプリング**

| デコーダ | 出力 | リサンプリング？ | プレイ時に |
| --- | --- | --- | --- |
| `wav/vorbis/mp3.DecodeF32(r)` | 32ビットフロートステレオ | **なし**: `Stream.SampleRate()` はファイルの周波数 | `ctx.NewPlayerF32`, `NewPlayerF32FromBytes`, `NewInfiniteLoopF32` |
| `DecodeWithSampleRate(rate, r)` | 16ビットステレオ | はい、`rate`に | `ctx.NewPlayer`, `NewPlayerFromBytes`, `NewInfiniteLoop` |
| `Decode(ctx, r)` | — | — | v2.1以降非推奨 |

  F32ストリームと`NewPlayer`（または16ビットストリームと`NewPlayerF32`）をミックスするとノイズが発生する。44.1 kHzファイルを`DecodeF32`で48 kHzコンテキストに変換すると、約9%分速く高音で再生される。アセットをコンテキストレートに変換するか、あるいは`DecodeWithSampleRate`を使用する。
- **`Update`からのサウンド開始** でゲームイベントが発生する場所。`Draw` は1ターンあたり0回または複数回実行できる。

## 効果と音楽

```go
const sampleRate = 48000

type Audio struct {
	ctx *audio.Context
	sfx map[string][]byte
	bgm *audio.Player
}

func NewAudio() *Audio {
	return &Audio{ctx: audio.NewContext(sampleRate), sfx: map[string][]byte{}}
}

// LoadSFX decodes a WAV once into memory. DecodeF32 does not resample, so the
// file must already be at the context's rate.
func (a *Audio) LoadSFX(name string, wavData []byte) error {
	s, err := wav.DecodeF32(bytes.NewReader(wavData))
	if err != nil {
		return err
	}
	if s.SampleRate() != a.ctx.SampleRate() {
		return fmt.Errorf("%s: %d Hz, want %d Hz (convert the file or use DecodeWithSampleRate)",
			name, s.SampleRate(), a.ctx.SampleRate())
	}
	b, err := io.ReadAll(s)
	if err != nil {
		return err
	}
	a.sfx[name] = b
	return nil
}

// PlaySFX makes a new short-lived player per call; overlapping plays are fine.
func (a *Audio) PlaySFX(name string, volume float64) {
	b, ok := a.sfx[name]
	if !ok {
		return // alternatively report an asset-ID error during development
	}
	p := a.ctx.NewPlayerF32FromBytes(b)
	p.SetVolume(volume)
	p.Play()
}

// PlayBGM streams an Ogg file and loops it forever. Keep and reuse the player.
func (a *Audio) PlayBGM(oggData []byte) error {
	s, err := vorbis.DecodeF32(bytes.NewReader(oggData))
	if err != nil {
		return err
	}
	if s.SampleRate() != a.ctx.SampleRate() {
		return fmt.Errorf("bgm: %d Hz, want %d Hz", s.SampleRate(), a.ctx.SampleRate())
	}
	if s.Length() <= 0 {
		return fmt.Errorf("bgm: loop needs a known positive PCM length")
	}
	loop := audio.NewInfiniteLoopF32(s, s.Length())
	p, err := a.ctx.NewPlayerF32(loop)
	if err != nil {
		return err
	}
	if a.bgm != nil {
		a.bgm.PauseAndStopReading()
	}
	a.bgm = p
	a.bgm.SetVolume(0.5)
	a.bgm.Play()
	return nil
}
```

別のレートのファイルを、リサンプリングでデコード：

```go
func playResampled(ctx *audio.Context, wavData []byte) (*audio.Player, error) {
	s, err := wav.DecodeWithSampleRate(ctx.SampleRate(), bytes.NewReader(wavData))
	if err != nil {
		return nil, err
	}
	return ctx.NewPlayer(s) // 16-bit stream: NewPlayer, not NewPlayerF32
}
```

- 短いエフェクト：読み込み時に範囲を制限したアセットをバイトにデコードし、1回のプレイごとに新しいプレイヤーを生成する。繰り返しの頻度が高い場合、1つのプレイヤーを再利用しないでください：`Rewind`が動作中のプレイヤーに適用されると、前のサウンドが切断される。同時進行の声を制限し、ゲームのミックスおよびパフォーマンスの予算に合わせる。
- 音楽：ストリーミング（長いトラックを`io.ReadAll`しない）、1つのプレイヤー、再利用。`NewInfiniteLoopWithIntroF32(src, introBytes, loopBytes)`はイントラを1回だけ再生し、残りをループする。F32ステレオのバイト長は`seconds × rate × 8`。損失型ファイル全体をループしても、シームレスな音楽ループを保証するとは限らない：接続点を実際に聴き取る。ソースオーディオがループ終端を越える場合、ループAPIはシームをブレンドできるが、意図的なループ境界とテールを提供する。
- 音量は線形係数(`SetVolume`）：1は元のレベル、0はミュート、v2.1及後では1を超える値は増幅（クリッピングに注意）。フェード：`Update`で1ターンごとに音量をわずかに変化させる。
- `PauseAndStopReading` を使用してソースをリリースまたは閉じる前に実行する（v2.10では`Close`が非推奨になった）。これはバックグラウンド読み取りを一時停止および停止させ、プレイヤーを破壊せず、`Play` がそれを再開できるようにする。`SetPosition`/`Position` は非推奨となった `Seek`/`Current` を置き換える。
- 繰り返し効果のピッチ変動：2〜4のデコード済みバリエーション（わずかなピッチや録音の違い）を準備し、ランダムに1つを選択する。Ebitengine にはプレイヤーごとのピッチ制御はない。
- ステレオパンニング：ストリームを自らの `io.Reader` で囲み、左および右サンプルをスケーリングする。`examples/audiopanning` を参照してピン留めされたバージョンを確認する。

## ブラウザおよびモバイル

- ブラウザではユーザーの操作が必要となるため、音声が開始できるまで音声は許可されない。コンテキストは、音声開始が可能になった際に `ctx.IsReady()` を報告する。音楽の開始はタイトル画面のアクションから行い、読み込み時に開始しない。ページに埋め込む場合、iframeに `allow="autoplay"` を与える。
- モバイル環境では、ホストが `suspendGame()` を呼び出した際にアプリが音声を一時停止する。プロジェクトおよびビルドに関するリファレンスを参照する。

## 音声デバイスを持たないマシン

音声デバイスが開けず、アプリが音声コンテキストを作成した場合、音声コンテキ及がエラーを報告し、`RunGame` は `audio: audio error: ... initialization failed ...` を返す。ヘッドレス実行の場合は、PulseAudio/PipeWire サーバーを開始するか、ALSA をそのヌルデバイスに設定する。

```sh
null_audio_dir=$(mktemp -d)
printf 'pcm.!default { type null }\n' > "$null_audio_dir/asound.conf"
ALSA_CONFIG_PATH="$null_audio_dir/asound.conf" xvfb-run -a ./game
rm -r "$null_audio_dir"
```

これはLinux ALSA の設定に適用される。実際に音声出力は生成されず、再生品質の確認も行われない。自動化された実行では、プロジェクトの明示的な保存パスを使用し、テストがプレイヤーのセーブを上書きしないようにする。他の音声バックエンドはそれぞれの仮想デバイス設定が必要である。

## 音声の設計

このリファレンスは再生に関するものである。音声がどうなるべきか（レイヤリング、バリエーション、音楽とのミックス）については、ゲームの概要および品質基準（設計および品質リファレンス）を参照する。プロシージャルに生成された PCM は直接再生可能である：小端順のfloat32ステレオバイトを構築し、`NewPlayerF32FromBytes` に渡す。スタートアップの `sound.go` が示すように、イベントに合わせて攻撃、素材、ピッチ、持続時間、空間を一致させる。広帯域の瞬時波が多くの接触に有効だが、持続的なアンビエント音やソフト UI フィードバックには異なるエナブラーが必要である。再生が可能になった際に、クリッピング、繰り返し再生、音楽のマスク、ループの接続を聴覚的に確認する。再生が可能な場合、聴かれていない音声を明示的にマークする。

ソース契約：[プレイヤーとライフサイクル](https://github.com/hajimehoshi/ebiten/blob/v2.10.6/audio/audio.go) と [ループ長とシームブレンド](https://github.com/hajimehoshi/ebiten/blob/v2.10.6/audio/loop.go)。
