<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# プロジェクトの設定とビルド

バンドルされたスタートピン Ebitengine v2.10.6 / Go 1.25+。既存プロジェクトのピン留めバージョンを維持します。コマンドは POSIX-シェルの例であり、選択されたターゲットに合わせて調整し、実際のビルド／実行時の検証を別途記録してください。

## コンテンツ

- [要件](#requirements)
- [新規プロジェクト](#new-project)
- [アセット](#assets)
- [ウィンドウとスクリーン](#window-and-screen)
- [デスクトップビルド](#desktop-builds)
- [ブラウザ (WebAssembly)](#browser-webassembly)
- [モバイル](#mobile)
- [リリースチェックリスト](#release-checklist)

## 要件

- **Go 1.25以降**はEbitengine v2.10（v2.1及びv2.10の`go.mod`は`go 1.25.0`）に含まれる。古いEbitengineリリースは古いGoバージョンをサポートしており、プロジェクトのピンインペアを維持するか、意図的にアップグレードする場合を除き、それ以外は維持する
- **Ebitengine デスクトップビルドは v2.10 において純Goで構成されています。**: ウィンドウズ、macOSまたはLinuxでは、エンジンにCコンパイラや開発ヘッダーは不要です。その他の依存関係（包括してネイティブSDK）が追加の要件をもたらす可能性があります。
- **実行時におけるLinux**にはXサーバー（またはXWayland）、OpenGLが必要であり、音声の場合はPulseAudio/PipeWireまたはALSAが必要。Debian/Ubuntu：`sudo apt install libx11-6 libgl1 libglx-mesa0`、オプションで`libxcursor1 libxi6 libxinerama1 libxrandr2 libxrender1 libxext6`、および`libasound2t64`（Debian 13、Ubuntu 24.04以降）または`libasound2`（古いバージョン）。Fedora：`sudo dnf install libX11 libglvnd-glx mesa-libGL mesa-dri-drivers`
- **WSL**：Windows ビルドを実行、`GOOS=windows go run .` を実行してください。
- **モバイル**はまだcgoおよびプラットフォームSDK（以下）を使用している
- マシンのスモークテスト：`go run github.com/hajimehoshi/ebiten/v2/examples/rotate@v2.10.6`。

## 新規プロジェクト

```sh
mkdir mygame && cd mygame
go mod init example.com/mygame
go get github.com/hajimehoshi/ebiten/v2@v2.10.6
```

または `python3 "$skill_dir/scripts/new_game.py" --out mygame --module example.com/mygame`、その後 `go mod tidy`。コミット `go.sum`。意図的にアップグレード (`go get github.com/hajimehoshi/ebiten/v2@vX.Y.Z`) し、このスキルの絶対パスからチェッカーを実行し、テストを実行してください。

## アセット

バンドルされた資産を埋め込むことで、ターゲットごとのロードの一貫性を確保（ユーザー保存データおよびダウンロード可能なコンテンツは別々のストレージを必要とする）。たとえば：

```go
//go:embed assets
var assets embed.FS
```

`assets.ReadFile("assets/player.png")` で読み込みます。埋め込みはバイナリサイズおよび `.wasm` サイズに影響を与えます。音楽は Ogg Vorbis として圧縮し、エフェクトは短いままにします。

## ウィンドウとスクリーン

`RunGame` を呼び出す前に（多くの場合、実行時にも安全です）：

| 呼び出し | 用途 |
| --- | --- |
| `ebiten.SetWindowTitle("…")` | タイトルバーのテキスト |
| `ebiten.SetWindowSize(w, h)` | デバイス独立ピクセル単位での初期サイズ、通常は論理サイズの倍数 |
| `ebiten.SetWindowResizingMode(ebiten.WindowResizingModeEnabled)` | プレイヤーが画面サイズを変更できるようにし、`Layout` が論理的なサイズを選択する |
| `ebiten.SetWindowIcon([]image.Image{...})` | ウィンドウアイコン（複数サイズ） |
| `ebiten.SetFullscreen(b)` / `IsFullscreen()` | トグル、e.g。Ctrl + F11 または Alt+Enter |
| `ebiten.SetVsyncEnabled(b)` | デフォルトで有効；意図したリリースペース政策を選択 |
| `ebiten.SetTPS(n)` | 論理レート、デフォルトは60 |
| `ebiten.RunGameWithOptions(g, &ebiten.RunGameOptions{...})` | 透過ウィンドウ、開始時未フォーカス、グラフィックスライブラリ、シングルスレッドモード |

Windows では、Ebitengine がエクスプローラーから開始されたゲームが実行された際にコンソールウィンドウを非表示にします。リリース版では `-H=windowsgui` が追加されるため、コンソールがまったく表示されません（発行とプラットフォームに関する参照の Windows 部分を参照）。

## デスクトップビルド

```sh
go build -buildvcs=false -trimpath -ldflags="-s -w" -o build/mygame .            # this OS
GOOS=windows GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags="-s -w -H=windowsgui" -o build/mygame.exe .
GOOS=darwin  GOARCH=arm64 go build -buildvcs=false -trimpath -ldflags="-s -w" -o build/mygame-macos-arm64 .
GOOS=darwin  GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags="-s -w" -o build/mygame-macos-amd64 .
GOOS=linux   GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags="-s -w" -o build/mygame-linux .
```

Windows 用の Steam ビルドには `-X=runtime.godebugDefault=asyncpreemptoff=1` が `-ldflags` に追加されます（発行とプラットフォームに関する参照）。

ユニバーサルな macOS 分配には、`.app` バンドルが便利です：`scripts/package_macos_app.py` は amd64 および arm64 ビンを一つに組み立てます。署名されていないアプリケーションは、ユーザーがシステム設定で許可する必要があります；署名およびナタリゼーションには Mac での Apple ツールが必要です（発行とプラットフォームに関する参照）。

## ブラウザ (WebAssembly)

クイックテスト（再読み込み時にサーバーを起動し再構築）：

```sh
go run github.com/hajimehoshi/wasmserve@latest .
# open http://localhost:8080/
```

パブリッシング：

```sh
GOOS=js GOARCH=wasm go build -buildvcs=false -trimpath -ldflags="-s -w" -o dist/game.wasm .
cp "$(go env GOROOT)/lib/wasm/wasm_exec.js" dist/   # same Go version as the build
```

`dist/index.html`:

```html
<!DOCTYPE html>
<script src="wasm_exec.js"></script>
<script>
const go = new Go();
WebAssembly.instantiateStreaming(fetch("game.wasm"), go.importObject).then(r => go.run(r.instance));
</script>
```

- HTTP を介してサーバーを提供（`file://` ページは `.wasm` を取得できません）。サーバーは `application/wasm` を送信しなければなりません（`instantiateStreaming` に対して）。
- 別のページにゲームページを埋め込むために `<iframe src="index.html" width="1280" height="720" allow="autoplay"></iframe>` を使用します。
- ユーザーの操作によってのみオーディオが開始；キーボード入力はフォーカスが必要（最初にクリックする）
- `wasm_exec.js` はビルド時に使用された Go バージョンと一致しなければなりません。現在の Go リリースでは `$(go env GOROOT)/lib/wasm/` に存在します。
- 通常の永続的なOSファイルシステムは存在しません：小さなセーブは `localStorage` を `syscall/js` で使用できます；クォータやストレージの不可用を処理します。大きなデータには IndexedDB が必要になる場合があります。
- itch.io のアップロード用に、`dist/` を `index.html` としてトップレベルに圧縮し、実際にホストされたページをテストしてください。ページ設定および butler アップロードについては `itch-publish` を参照してください。

## モバイル

binder をインストールし、ゲームを `mobile.SetGame` に登録（`RunGame` ではなく）し、少なくとも1つの関数をエクスポートするモバイルパッケージを作成してください。

```sh
go install github.com/hajimehoshi/ebiten/v2/cmd/ebitenmobile@v2.10.6
```

```go
package mygamemobile

import (
	"github.com/hajimehoshi/ebiten/v2/mobile"

	"example.com/mygame/game"
)

func init() { mobile.SetGame(game.New()) }

// Dummy is exported because gomobile skips packages without exported functions.
func Dummy() {}
```

```sh
ebitenmobile bind -target android -javapkg com.example.mygame -o mygame.aar ./mobile
ebitenmobile bind -target ios -o MyGame.xcframework ./mobile
```

Android `.aar` は `EbitenView` を提供しており、`onPause`/`onResume` から `suspendGame()`/`resumeGame()` を呼び出せます。iOS フレームワークはビュー制御者をサブクラス化できるように提供しています。要件：Android SDK/NDK を Android Studio で使用（ebitenmobile はデフォルトで最小 API 21 を使用；`-androidapi` で設定可能）、Xcode による iOS 13+ のサポート。このレイアウトでは、ゲームタイプを `package main` から `game` というパッケージに移動し、`main` およびモバイルパッケージがインポートするようにします。

## リリースチェックリスト

- [ ] 関連するルールや静的チェックを実行し、アドバイザリチェックの結果を確認してください。グラフィックスを初期化する Linux テストは `xvfb-run -a` で実行されます。
- [ ] ヘッドレスフレームキャプチャが正しく表示され、各プラットフォームごとに1回の手動プレイが必要
- [ ] 保証されたリサイズ／フルスクリーン／一時停止／終了の動作と、継続保存が正常に動作
- [ ] すべての広告された入力方法が、意図されたプレイ／メニューフローをサポート；ブラウザビルドは最初の入力後にフォーカスと音声が正常に動作している
- フォント、音楽、アートのライセンスファイルがビルドに含まれます。
- [ ] バージョンスタンプ（`-ldflags "-X main.version=…"`、タイトルまたはオプション画面に表示）を設定し、バグ報告時にバージョンを明記してください。
- 配布方法：出版およびプラットフォームに関する参照。自動ビルド：CIおよびリリースに関する参照。解凍後の最終アーカイブをテストしてください。

ソース： [v2.10 のインストールおよび実行時要件](https://ebitengine.org/en/documents/install.html), [WebAssembly](https://ebitengine.org/en/documents/webassembly.html), [モバイル環境の設定](https://ebitengine.org/en/documents/mobile.html).
