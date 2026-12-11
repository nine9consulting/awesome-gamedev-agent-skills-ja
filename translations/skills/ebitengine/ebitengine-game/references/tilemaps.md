<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Tiledマップ

API ベースライン：Ebitengine v2.10.6。ゲームがタイルドを使用する場合のみ読み取り可能。以下の説明ローダーは制限されたサブセットを処理しているが、タイルドのフォーマットをより多く必要とする場合、既存の維持されたローダーを優先する。

## コンテンツ

- [有限な直交 JSON サブセット](#finite-orthogonal-json-subset)
- [ローダー](#loader)
- [ローダーの使用](#using-the-loader)
- [統合に関する注記](#integration-notes)

## 有限な直交 JSON サブセット

[タイルド](https://www.mapeditor.org/)は通常のマップ編集ツールです。マップはJSON（`.tmj`、タイルセットは`.tsj`または埋め込み形式）として保存され、レイヤーフォーマットはCSVまたはzlibまたはgzipでBase64形式になります。以下のローダーは、有限な直交マップ、タイルおよびオブジェクトレイヤー、外部タイルセット、マージン／スペース、および各グローバルタイルIDのトップビットにあるフラグ（水平`0x80000000`、垂直`0x40000000`、対角`0x20000000`、六角形回転`0x10000000`）を処理します。これらのフラグを`&^`でクリアした後、タイルセットはIDより大きい`firstgid`のうち最大のものを指します。

サポートするサブセットは意図的に小さい：グループ化されていないタイル／オブジェクトレイヤー、レイヤーオフセット、パラレル、テントなし；1つのアタラス画像1つのタイルセット；マップグリッドに一致する正方形タイル；および点または軸並行な矩形オブジェクト。タイルアニメーション、タイルプロパティ、画像コレクションタイルセット、回転されたタイル／オブジェクト／多角形オブジェクト、ネストされたグループは実装されていない。以下のチェックはそれらのケースを拒否し、静黙的に別のレベルを表示しない。プロジェクトがより多くの機能を必要とする場合、既存のローダーを使用またはこのサブセットを明示的に拡張する。

## ローダー

```go
package game

import (
	"bytes"
	"compress/gzip"
	"compress/zlib"
	"encoding/base64"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"image"
	"io"
	"io/fs"
	"path"

	"github.com/hajimehoshi/ebiten/v2"
)

// Minimal loader for Tiled JSON maps (.tmj): orthogonal, finite, tile and
// object layers, embedded or external (.tsj) tilesets, CSV or base64 data
// (uncompressed, zlib or gzip). Field names follow the Tiled JSON format.

const (
	flipH    = 0x80000000
	flipV    = 0x40000000
	flipD    = 0x20000000
	rotHex   = 0x10000000
	gidFlags = flipH | flipV | flipD | rotHex
)

type TiledMap struct {
	Width, Height         int
	TileWidth, TileHeight int `json:"-"`
	Orientation           string
	Infinite              bool
	Layers                []TiledLayer
	Tilesets              []TiledTileset
}

type TiledLayer struct {
	Name, Type            string
	Visible               bool
	Opacity               float64
	Width, Height         int
	Data                  json.RawMessage
	Encoding, Compression string
	Objects               []TiledObject
	X, Y                  float64
	OffsetX, OffsetY      float64
	ParallaxX, ParallaxY  *float64
	TintColor, Mode       string
	gids                  []uint32
}

type TiledObject struct {
	Name, Type, Class   string // Tiled 1.9 used class; 1.10+ uses type again
	X, Y, Width, Height float64
	Point               bool
	GID                 uint32
	Rotation            float64
	Ellipse, Capsule    bool
	Polygon, Polyline   []json.RawMessage
	Text                json.RawMessage
	Template            string
}

type TiledTileset struct {
	FirstGID              int `json:"firstgid"`
	Source                string
	Image                 string
	ImageWidth            int `json:"imagewidth"`
	Columns, TileCount    int
	Margin, Spacing       int
	TileWidth, TileHeight int `json:"-"`
	Tiles                 []json.RawMessage
	TileOffset            struct{ X, Y int }
	TransparentColor      string
	img                   *ebiten.Image
}

// UnmarshalJSON handles the lowercase keys Tiled writes for tile sizes.
func (m *TiledMap) UnmarshalJSON(b []byte) error {
	type plain TiledMap
	var aux struct {
		plain
		TW int `json:"tilewidth"`
		TH int `json:"tileheight"`
	}
	if err := json.Unmarshal(b, &aux); err != nil {
		return err
	}
	*m = TiledMap(aux.plain)
	m.TileWidth, m.TileHeight = aux.TW, aux.TH
	return nil
}

func (t *TiledTileset) UnmarshalJSON(b []byte) error {
	type plain TiledTileset
	var aux struct {
		plain
		TW int `json:"tilewidth"`
		TH int `json:"tileheight"`
	}
	if err := json.Unmarshal(b, &aux); err != nil {
		return err
	}
	*t = TiledTileset(aux.plain)
	t.TileWidth, t.TileHeight = aux.TW, aux.TH
	return nil
}

// Tiled's opacity defaults to 1 when omitted.
func (l *TiledLayer) UnmarshalJSON(b []byte) error {
	type plain TiledLayer
	aux := plain{Visible: true, Opacity: 1}
	if err := json.Unmarshal(b, &aux); err != nil {
		return err
	}
	*l = TiledLayer(aux)
	return nil
}

// LoadTiledMap reads a .tmj from fsys (for example an embed.FS) and decodes
// its tileset images with decode (for example via image.Decode).
func LoadTiledMap(fsys fs.FS, name string, decode func(io.Reader) (image.Image, error)) (*TiledMap, error) {
	b, err := fs.ReadFile(fsys, name)
	if err != nil {
		return nil, err
	}
	var m TiledMap
	if err := json.Unmarshal(b, &m); err != nil {
		return nil, fmt.Errorf("%s: %w", name, err)
	}
	if m.Orientation != "orthogonal" || m.Infinite {
		return nil, fmt.Errorf("%s: only finite orthogonal maps are supported", name)
	}
	if m.Width <= 0 || m.Height <= 0 || m.TileWidth <= 0 || m.TileWidth != m.TileHeight {
		return nil, fmt.Errorf("%s: need positive map dimensions and square grid tiles", name)
	}
	dir := path.Dir(name)
	for i := range m.Tilesets {
		ts := &m.Tilesets[i]
		base := dir
		if ts.Source != "" { // external tileset: keep firstgid from the map
			first := ts.FirstGID
			src := path.Join(dir, ts.Source)
			tb, err := fs.ReadFile(fsys, src)
			if err != nil {
				return nil, err
			}
			if err := json.Unmarshal(tb, ts); err != nil {
				return nil, fmt.Errorf("%s: %w", src, err)
			}
			ts.FirstGID, base = first, path.Dir(src)
		}
		if ts.Image == "" || ts.FirstGID <= 0 || ts.Columns <= 0 || ts.TileCount <= 0 ||
			ts.Margin < 0 || ts.Spacing < 0 || ts.TileWidth != m.TileWidth || ts.TileHeight != m.TileHeight ||
			len(ts.Tiles) != 0 || ts.TileOffset.X != 0 || ts.TileOffset.Y != 0 || ts.TransparentColor != "" {
			return nil, fmt.Errorf("tileset %d: need a matching atlas without per-tile metadata or offset", i)
		}
		f, err := fsys.Open(path.Join(base, ts.Image))
		if err != nil {
			return nil, err
		}
		img, err := decode(f)
		f.Close()
		if err != nil {
			return nil, fmt.Errorf("%s: %w", ts.Image, err)
		}
		rows := (ts.TileCount + ts.Columns - 1) / ts.Columns
		needW := 2*ts.Margin + ts.Columns*ts.TileWidth + (ts.Columns-1)*ts.Spacing
		needH := 2*ts.Margin + rows*ts.TileHeight + (rows-1)*ts.Spacing
		if img.Bounds().Dx() < needW || img.Bounds().Dy() < needH {
			return nil, fmt.Errorf("%s: atlas is too small for its declared tiles", ts.Image)
		}
		ts.img = ebiten.NewImageFromImage(img)
	}
	for i := range m.Layers {
		l := &m.Layers[i]
		if (l.Type != "tilelayer" && l.Type != "objectgroup") ||
			l.X != 0 || l.Y != 0 || l.OffsetX != 0 || l.OffsetY != 0 ||
			(l.ParallaxX != nil && *l.ParallaxX != 1) || (l.ParallaxY != nil && *l.ParallaxY != 1) ||
			l.TintColor != "" || (l.Mode != "" && l.Mode != "normal") {
			return nil, fmt.Errorf("layer %q: unsupported type or presentation properties", l.Name)
		}
		for _, o := range l.Objects {
			if o.GID != 0 || o.Rotation != 0 || o.Ellipse || o.Capsule || len(o.Polygon) != 0 || len(o.Polyline) != 0 ||
				len(o.Text) != 0 || o.Template != "" {
				return nil, fmt.Errorf("object %q: only points and axis-aligned rectangles are supported", o.Name)
			}
		}
		if l.Type == "tilelayer" {
			if err := l.decode(); err != nil {
				return nil, fmt.Errorf("layer %q: %w", l.Name, err)
			}
			for _, gid := range l.gids {
				id := int(gid &^ gidFlags)
				if id == 0 {
					continue
				}
				ts := m.tileset(id)
				if ts == nil || id-ts.FirstGID >= ts.TileCount {
					return nil, fmt.Errorf("layer %q: invalid GID %d", l.Name, id)
				}
			}
		}
	}
	return &m, nil
}

func (l *TiledLayer) decode() error {
	if l.Width <= 0 || l.Height <= 0 {
		return fmt.Errorf("tile layer dimensions must be positive")
	}
	count := l.Width * l.Height
	if l.Encoding == "" || l.Encoding == "csv" {
		if err := json.Unmarshal(l.Data, &l.gids); err != nil {
			return err
		}
		if len(l.gids) != count {
			return fmt.Errorf("got %d cells, want %d", len(l.gids), count)
		}
		return nil
	}
	if l.Encoding != "base64" {
		return fmt.Errorf("encoding %q not supported", l.Encoding)
	}
	var s string
	if err := json.Unmarshal(l.Data, &s); err != nil {
		return err
	}
	raw, err := base64.StdEncoding.DecodeString(s)
	if err != nil {
		return err
	}
	var r io.Reader = bytes.NewReader(raw)
	var closer io.Closer
	switch l.Compression {
	case "":
	case "zlib":
		if r, err = zlib.NewReader(r); err != nil {
			return err
		}
		closer = r.(io.Closer)
	case "gzip":
		if r, err = gzip.NewReader(r); err != nil {
			return err
		}
		closer = r.(io.Closer)
	default:
		return fmt.Errorf("compression %q not supported (save as CSV, zlib or gzip)", l.Compression)
	}
	if closer != nil {
		defer closer.Close()
	}
	raw, err = io.ReadAll(io.LimitReader(r, int64(count)*4+1))
	if err != nil {
		return err
	}
	if len(raw) != count*4 {
		return fmt.Errorf("got %d tile bytes, want %d", len(raw), count*4)
	}
	l.gids = make([]uint32, count)
	return binary.Read(bytes.NewReader(raw), binary.LittleEndian, l.gids)
}

// GID returns the raw global tile ID (with flip flags) at a cell, 0 if empty.
func (l *TiledLayer) GID(x, y int) uint32 {
	if x < 0 || y < 0 || x >= l.Width || y >= l.Height {
		return 0
	}
	return l.gids[y*l.Width+x]
}

func (m *TiledMap) tileset(id int) *TiledTileset {
	var ts *TiledTileset
	for i := range m.Tilesets { // the tileset with the largest firstgid <= id
		if m.Tilesets[i].FirstGID <= id && (ts == nil || m.Tilesets[i].FirstGID > ts.FirstGID) {
			ts = &m.Tilesets[i]
		}
	}
	return ts
}

// tile finds the image for a validated GID; nil for empty cells.
func (m *TiledMap) tile(gid uint32) *ebiten.Image {
	id := int(gid &^ gidFlags)
	if id == 0 {
		return nil
	}
	ts := m.tileset(id)
	local := id - ts.FirstGID
	x := ts.Margin + (local%ts.Columns)*(ts.TileWidth+ts.Spacing)
	y := ts.Margin + (local/ts.Columns)*(ts.TileHeight+ts.Spacing)
	return ts.img.SubImage(image.Rect(x, y, x+ts.TileWidth, y+ts.TileHeight)).(*ebiten.Image)
}

// DrawLayer draws the visible part of a tile layer with the camera at
// (camX, camY), honouring Tiled's flip flags.
func (m *TiledMap) DrawLayer(dst *ebiten.Image, l *TiledLayer, camX, camY float64) {
	if !l.Visible {
		return
	}
	tw, th := m.TileWidth, m.TileHeight
	sw, sh := dst.Bounds().Dx(), dst.Bounds().Dy()
	x0, y0 := int(camX)/tw, int(camY)/th
	op := &ebiten.DrawImageOptions{}
	op.ColorScale.ScaleAlpha(float32(l.Opacity))
	for y := y0; y <= y0+sh/th+1; y++ {
		for x := x0; x <= x0+sw/tw+1; x++ {
			gid := l.GID(x, y)
			img := m.tile(gid)
			if img == nil {
				continue
			}
			op.GeoM = TileGeoM(gid, float64(tw), float64(th))
			op.GeoM.Translate(float64(x*tw)-camX, float64(y*th)-camY)
			dst.DrawImage(img, op)
		}
	}
}

// TileGeoM maps a w×h tile into its cell at the origin, applying Tiled's
// flags in Tiled's order: diagonal (swap x and y) first, then horizontal,
// then vertical. Diagonal flips assume square tiles.
func TileGeoM(gid uint32, w, h float64) ebiten.GeoM {
	var g ebiten.GeoM
	g.Translate(-w/2, -h/2) // flip around the tile centre
	if gid&flipD != 0 {
		var swap ebiten.GeoM
		swap.SetElement(0, 0, 0)
		swap.SetElement(0, 1, 1)
		swap.SetElement(1, 0, 1)
		swap.SetElement(1, 1, 0)
		g.Concat(swap)
	}
	if gid&flipH != 0 {
		g.Scale(-1, 1)
	}
	if gid&flipV != 0 {
		g.Scale(1, -1)
	}
	g.Translate(w/2, h/2)
	return g
}
```

## ローダーの使用

埋め込みディレクトリと `image.Decode`（`_ "image/png"` をインポート）を使用する。

```go
//go:embed maps
var maps embed.FS

m, err := LoadTiledMap(maps, "maps/level1.tmj", func(r io.Reader) (image.Image, error) {
	img, _, err := image.Decode(r)
	return img, err
})
```

## 統合に関する注記

- 衝突判定：読み込み時にルールパッケージのグリッドに名前が`collision`のレイヤーを読み込む。画像との衝突判定は行わない。
- スポーン、トリガー、ドア:オブジェクトレイヤー。 ポイントは持っている `point: true`タイルオブジェクトの使用  `y`下端、上端の長方形。
- 無限マップは`data`ではなくチャンクを保存する；Tiledで「無限」をオフにし、またはローダーを拡張する。zstd圧縮には追加パッケージが必要；zlibを選択する。
- 大きな静的レイヤー：全体マップのGPU画像（レンダリング参照）ではなく、境界付きチャンクキャッシュを検討する。
- `github.com/lafriks/go-tiled`はXML `.tmx`フォーマットを読み込むための完全なローダーである。


契約情報: [Tiled JSONフォーマット](https://doc.mapeditor.org/en/stable/reference/json-map-format/), [Tiled GIDフラグ](https://doc.mapeditor.org/en/stable/reference/global-tile-ids/).
