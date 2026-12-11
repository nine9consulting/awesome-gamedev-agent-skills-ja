<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# テキストとUI

APIのベースライン：Ebitengine v2.10.6、パッケージ`github.com/hajimehoshi/ebiten/v2/text/v2`。スニペットはパターンを適応するために示すものであり、完全なテキストレイアウトまたはローカライズライブラリではない。フォントの例ではアウトラインフォントを使用している。アートや配布スクリプトに合った適切なビットマップフォントまたはグリフアタスレンダラーを維持する。これらの例ではそれらを置き換える必要はない。

内容:  [フォント](#fonts)・  [描画と配置](#drawing-and-alignment)・  [改行](#wrapping)・  [読みやすさ](#readability)・  [シンプルなUI](#simple-ui)・  [UIの状態](#ui-states-attention-and-ownership)・  [ローカライズ](#localization)・ [アクセシビリティ](#accessibility)

## コンテンツ

- [フォント](#fonts)
- [描画と配置](#drawing-and-alignment)
- [改行](#wrapping)
- [読みやすさ](#readability)
- [シンプルなUI](#simple-ui)
- [UIの状態、注意と所有権](#ui-states-attention-and-ownership)
- [ローカライズ](#localization)
- [アクセシビリティ](#accessibility)

## フォント

- 各フォントファイルを1回で解析してください  `text.NewGoTextFaceSource`そして、ソースを保管してください。 グリフキャッシュを所有しています。 作成  `&text.GoTextFace{Source: src, Size: px}`価値は自由に、安価である。
- フォントファイル(`//go:embed fonts/MyFont.ttf`)を埋め込み、そのライセンスファイルをそのファイルの隣に残す。`golang.org/x/image/font/gofont/goregular` (BSD ライセンス) はプロトタイプに便利なフォントである；配布文字列のカーソルカバーを確認する。
- 日本語、中国語、韓国語にはその文字を含むフォントが必要である。プロトタイプでは`github.com/hajimehoshi/ebiten/v2/examples/resources/fonts`が`MPlus1pRegular_ttf`（M+ライセンス、無料使用）を提供している；配布ゲームでは、CJKフォントを埋め込み、SIL OFLライセンスのものを使うこと。
- サイズごとにフォントイメージが生成される。`Size`を1フレームごとにアニメーションすると、フォントが再生成される；拡大表示を行う場合、最大サイズで1回描画し、その画像をスケーリングする。
- `text.CacheGlyphs(str, face)`は、最初に表示されるときにフォントを事前にレンダリング（例：スコアのすべての数字）することで、一時的な遅延を回避する。

```go
type Fonts struct {
	Latin *text.GoTextFaceSource
}

func LoadFonts() (*Fonts, error) {
	src, err := text.NewGoTextFaceSource(bytes.NewReader(goregular.TTF))
	if err != nil {
		return nil, err
	}
	return &Fonts{Latin: src}, nil
}

func (f *Fonts) Face(size float64) *text.GoTextFace {
	return &text.GoTextFace{Source: f.Latin, Size: size}
}
```

### 複数の文字コードを混在させる

`text.NewMultiFace`は、フォントの順番に従ってフォントを試みるため、ラテンフォントにCJKのフォールバックが設定されると、1つの文字列で両方を描画できる。

```go
func mixedFace(latin, cjk *text.GoTextFaceSource, size float64) (text.Face, error) {
	return text.NewMultiFace(
		&text.GoTextFace{Source: latin, Size: size},
		&text.GoTextFace{Source: cjk, Size: size},
	)
}
```

言語によってフォントのフォームが異なる場合、`GoTextFace.Language`を設定する（例：`language.Japanese` から `golang.org/x/text/language`）。`Script`はv2.9以降廃止されている。

## 描画と配置

`text.Draw(dst, str, face, op)`は、`op.GeoM`の原点にテキストのレイアウトボックスを配置する。`op.PrimaryAlign`はライン内（開始、中央、終了）に、`op.SecondaryAlign`はライン間を配置し、どちらもその原点に対して相対的に配置される。`op.LineSpacing`は基線間の距離であり、複数行の文字列には必須である。`op.ColorScale.ScaleWithColor(c)`でテキストを色付けする。

- `text.Measure(str, face, lineSpacing)`はブロックの幅と高さを返す。
- `text.AdvanceAt(str, len(str), face)`は1行の幅（v2.10で`text.Advance`が廃止）である。
- `face.Metrics()`は`HAscent`、`HDescent`、`HLineGap`を提供し、それらの合計は自然な行間である。

## 改行

`text.Draw`は明示された改行を尊重しており、自動的に幅に合わせて折り返すことはない。テキスト、フォント、ロケール、または可用幅が変更されたときにラインを計算し、キャッシュされた結果を描画する：

```go
// lines have already been wrapped by the project's text-layout code.
func drawParagraph(dst *ebiten.Image, lines []string, face text.Face, x, y float64, clr color.Color) {
	m := face.Metrics()
	lineH := m.HAscent + m.HDescent + m.HLineGap
	op := &text.DrawOptions{}
	op.GeoM.Translate(x, y)
	op.LineSpacing = lineH
	op.ColorScale.ScaleWithColor(clr)
	text.Draw(dst, strings.Join(lines, "\n"), face, op)
}
```

ラッパーは、配備された言語に適した折り返しの機会を選択し、実際のフォントで各候補ラインの長さを測定し、1文字または1グラフィックがボックスを超える場合のオーバーフローポリシーを指定するべきである。スペース分割だけではCJKを処理できない；すべてのルーンを分割すると、結合記号やエモジーシーケンスが破壊される。日本語を配備する場合は、日本語のキンソクルールも含めてUnicodeの折り返しとグラフィーマーのセグメンテーションを用いる。長文字、明示的な空白行、複合文字、結合アクセント、狭いボックスをテストする。広範な文字セットをサポートするため、証明済みのレイアウトライブラリを使用し、コードポイントの閾値を自作しない。

## 読みやすさ

- 論理スクリーンサイズおよび予想されるウィンドウスケールに基づいてテキストのサイズを決定する：320×18及のパレットアートゲームにおいて、8～12 pxのビットマップ風フォントが良好に見える；アウトラインフォントは12論理px未満でスケーリング後にブレedingする。長テキストの場合は、論理スクリーンサイズを大きくするか、別途高解像度UIレイヤーを用いる。
- 忙しい背景の上にテキストを描く場合、暗い帯またはアウトラインを背景に配置する。アウトラインは、1 pxだけのオフセットで4～8回、アウトライン色で描画し、その後1回上に描画することで実現する。
- タイピングダイアログ：`Update`で表示されるグラフィッククラスタを進めるべきであり、UTF-8バイトではない。1ルーンだけが1つの可視文字の半分になる可能性がある。折り返しを安定させるために、完全なラインを使用し、結合された文字列のシェイプを確認する。プレフィックスを再整形するとその外観が変化する可能性がある。

## シンプルなUI

- ボタンとメニュー：論理的なカーソルによる矩形のヒットテスト（入力リファレンスを参照）、マウス以外の操作ではキーボードやパッドでフォーカスインデックスを操作し、クリック、Enter、パッドの下面ボタンに対して同じ「確認」アクションを適用
- UIは、`Layout`から得られるスクリーンの端から論理座標で配置するべきであり、`Layout`が固定サイズを返す場合でもウィンドウのリサイズに耐えるようにする。
- `ebitenutil.DebugPrint`/`DebugPrintAt`は固定フォントでデバッグを描画する；開発用オーバーレイには使用し、配備されたUIには使用しない。
- `github.com/ebitengine/debugui`（別モジュール）は開発中にチューニングするための即時モードデバッグパネル（スライダー、チェックボックス）を提供する。

## UIの状態、注意と所有権

各要素について、その決定がどのような状況で必要かを明確にし、脅威が存在するときには緊急情報は常に可視化する。脅威が小さい場合は、通知を遅延またはコールコールするようにし、宝物通知が次のアクションを隠すのを防ぐ。オプションの詳細は文脈に応じて表示されるが、重要な指示を回復できる手段を提供する。使用不可、一時的に冷却中、選択中、アクティブ状態を明確にし、アクションが拒否された理由を示す。これらは[game-ui-design](https://github.com/omer-metin/skills-for-antigravity/blob/e8dcf4e8737921a10088bd5c9eb65e81f74c051f/skills/game-ui-design/references/patterns.md)からの注目管理パターンであり、すべてのゲームに戦闘HUDを強制する理由ではない

広告されたキーボード／ゲームパッドのパスに対して、初期フォーカス、隣接項目、およびバック動作を定義する。モーダルは入力の所有権を有し、閉じたときには以前の有効な制御または意図的なフォールバックが復元される。非表示または無効な項目をスキップし、オーバーレイを開閉する操作が、その背後にある制御やゲームプレイを活性化しないようにする。マウスのホバーと持続的なフォーカスは同じ状態である必要はない。これは`game-ui-ux`（レイアウトおよびフローを参照）におけるフォーカスライフサイクルを形成する。

安定したスペースを確保して変化する数値（スコア、時間、弾数）を扱う；最大サポート可能な表現を測定または適切なテーブル桁を使用する。9→10や99→100といった遷移、長さの局地化されたラベル、無効な操作、複数のアラートの同時発生をテストする。これは、注意が最も集中している瞬間におけるレイアウトの移動を防ぐものであり、[Three.jsゲームUIパターン](https://github.com/majidmanzarpour/threejs-game-skills/blob/8286774b22a2566bf894dbc825825c16921866af/skills/threejs-game-ui-designer/references/ui-patterns.md)が強調している通りである。そのCSSの選択肢や美意識の好みはエンジンやジャンルの要件ではない。

UIは权威的なモデルを読み取り、意図をディスパッチするだけで、正当性やスコアリングルールを複製しない。Ebitengineにおいて、`Draw`に小さな値を読み取ることが適切である；コストの高いフォーマットやラッピングをキャッシュするか、必要に応じて変更イベントを使用する。サブスクリプションを使用する場合は、シーンの終了時にそのライフタイムを管理する。無害なポーリングを防ぐためにグローバルイベントバスを導入するべきではない。

## ローカライズ

複数言語で配布されるゲームでは、UIコンテンツが成長する前にカタログとテキストレイアウトを確立する。単一言語のプロトタイプは、その核心メカニクスをテストする前にローカライゼーションシステムを構築する必要はない。

- すべてのプレイヤーが見える文字列は、安定したIDでキーを付けたカタログを通じて処理され、`Draw`にリテラルは一切存在しない。ソース言語をフォールバックとして保持し、翻訳が欠落した場合に英語（またはキー）が表示されるようにする。
- 配布されるすべてのスクリプト（上記`text.NewMultiFace`）に対して、フォントを埋め込み、`GoTextFace.Language`をロケールごとに設定する。日本語と中国語はコードポイントは共有しているが、フォントの形状は異なる。
- 翻訳されたコンテンツの長さを測定し、固定された拡大率に頼らず、柔軟なボタン幅を許可し、配布済みの最も長い文字列をテスト
- 一文をプレースホルダー（`"%d coins"`）を含めて使用し、断片を連結しない。言語間で語順が異なる。複数形も異なるため、数が重要であれば`golang.org/x/text/message`または別キーを使用する。
- ストアまたはシステムから初期ロケールを選び、プレイヤーがオプションで変更し、その選択を保存

```go
// i18n.go
package game

import (
	"encoding/json"
	"fmt"
	"io/fs"
	"os"
	"strings"

	"golang.org/x/text/language"
)

// Strings live in one JSON file per locale (assets/i18n/en.json, ja.json),
// keyed by stable IDs, never by the English text:
//
//	{"menu.start": "Start", "hud.coins": "Coins: %d"}
type Catalog struct {
	lang     string
	msgs     map[string]string
	fallback map[string]string // the source language, for missing keys
}

func LoadCatalog(fsys fs.FS, dir, lang, fallback string) (*Catalog, error) {
	read := func(l string) (map[string]string, error) {
		b, err := fs.ReadFile(fsys, dir+"/"+l+".json")
		if err != nil {
			return nil, err
		}
		m := map[string]string{}
		if err := json.Unmarshal(b, &m); err != nil {
			return nil, err
		}
		return m, nil
	}
	fb, err := read(fallback)
	if err != nil {
		return nil, err
	}
	c := &Catalog{lang: lang, msgs: fb, fallback: fb}
	if lang != fallback {
		if m, err := read(lang); err == nil {
			c.msgs = m
		} else {
			c.lang = fallback
		}
	}
	return c, nil
}

func (c *Catalog) Lang() string { return c.lang }

// T formats a message. Missing keys fall back to the source language, then
// to the key itself, so a missing string is visible but never crashes.
func (c *Catalog) T(key string, args ...any) string {
	s, ok := c.msgs[key]
	if !ok {
		if s, ok = c.fallback[key]; !ok {
			s = key
		}
	}
	if len(args) == 0 {
		return s
	}
	return fmt.Sprintf(s, args...)
}

// PickLocale matches what the platform reports (Steam language name, the
// browser's navigator.language, $LANG) against the locales the game ships.
func PickLocale(reported string, supported []language.Tag) language.Tag {
	if len(supported) == 0 {
		return language.Und // callers should validate shipped locales at startup
	}
	steam := map[string]string{"english": "en", "japanese": "ja", "schinese": "zh-Hans",
		"tchinese": "zh-Hant", "koreana": "ko", "french": "fr", "german": "de",
		"spanish": "es", "latam": "es-419", "brazilian": "pt-BR", "russian": "ru"}
	if t, ok := steam[reported]; ok {
		reported = t
	}
	reported = strings.SplitN(reported, ".", 2)[0] // ja_JP.UTF-8 -> ja_JP
	reported = strings.ReplaceAll(reported, "_", "-")
	tag, _ := language.Parse(reported) // errors leave language.Und
	m := language.NewMatcher(supported)
	_, i, _ := m.Match(tag)
	return supported[i]
}

// DesktopLocale reads the usual environment variables (Linux, macOS
// terminals). Windows and macOS apps should prefer the store's language or a
// setting in the options menu.
func DesktopLocale() string {
	for _, k := range []string{"LC_ALL", "LC_MESSAGES", "LANG"} {
		if v := os.Getenv(k); v != "" && v != "C" && v != "POSIX" {
			return v
		}
	}
	return ""
}
```

ブラウザビルドはJavaScript（`js.Global().Get("navigator").Get("language").String()`）内の`//go:build js`ファイルから言語を読み取り、Steamビルドはそのストアアダプタを介して報告された言語を取得できる（配布およびプラットフォームの参照）。

## アクセシビリティ

Ebitengineにおいてコストが少なく、利用対象を広げるオプション：

- **キーの再マッピング**がサポートされるデバイス（入力参照）に対して必要なアクションを提供し、実用的な1手操作レイアウトを含む。必要に応じた迅速なタップや同時押下（"ホールドで繰り返し"、ホールド代わりにトグル）の代替手段を提供する。
- **テキストサイズ**: UIスケールオプション（UIを1～2×倍のレイヤーに描画）およびターゲットスクリーンの最小読み取りサイズ（`Readability`以上）を設定。
- **色**: 色だけではなく、形状、アイコン、パターンを用いて意味を表現する。色覚異常シミュレーターでパレットを確認する。
- **動きと閃き**: スクリーンシェイクの軽減オプション（オフセットを0にスケーリング、ゲームプレイシステム参照）およびフラッシュ効果の無効化を提供する。頻度だけではフラッシュ安全性が確保されない；明るさ、コントラスト、影響を受けた画面領域も重要である。不要な高コントラストフラッシュを避ける。
- **音声**：音楽、効果音、声の音量を別々に設定し、情報を持つ音声に対して字幕または画面表示を提供する。
- **難易度とタイミング**アシストモード、調整可能な時間制限、およびジャンルが許す場所を一時停止することを検討してください。 キープ  UIスローモーション時の入力応答:低音ではなく、明示的なシミュレーション時間スケールを使用する `SetTPS`. 下  TPS入力の変更 UIケイデンスは音声を遅くせず、計算する物理演算のステップも遅くしない `1/TPS`. オンラインゲームには合意された一時停止ポリシーが必要です。
- **入力デバイス**: すべての広告されたデバイスに対して、完全なプレイを確認する。キーボードのみのパズルゲームとタッチのみのリズムゲームは異なるサポートを必要とする；広告されたゲームパッドパスではマウス制御を必須としない。

オプションシーンにこれらを収集し、セーブデータに保存する。ゲームがサポートしている入力とターゲット層を選択する。設計および品質リファレンスを参照。

ソース契約：[テキストのレイアウトと測定](https://github.com/hajimehoshi/ebiten/blob/v2.10.6/text/v2/text.go) と [フォントのソースとサイズの動作](https://github.com/hajimehoshi/ebiten/blob/v2.10.6/text/v2/gotext.go)。
