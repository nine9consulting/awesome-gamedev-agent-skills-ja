<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 公開およびプラットフォーム

必要なパッケージング／配布作業を確認する。これらのレシピはv2.10.6のスターターを対象としている。Ebitengineの純Goデスクトップバックエンドは、すべてのゲームのSDKおよび依存関係のポータビリティを確保したり、実行時やストレージの互換性を確立したりしない。ビルドコマンドはプロジェクトとビルドに関するリファレンスに記載されており、自動化はci-and-releaseリファレンスに記載されている。

## コンテンツ

- [ターゲット選択](#target-selection)
- [Windows](#windows)
- [macOS](#macos)
- [Linux](#linux)
- [Steamworks境界](#steamworks-boundary)
- [ブラウザ、モバイル、およびプラットフォームの準備状況](#browser-mobile-and-port-readiness)

## ターゲット選択

| Target | エンジンパス | 追加検証 |
| --- | --- | --- |
| Windows/macOS/Linux | `go build`によるGOOS/GOARCHのサポート | ランタイムライブラリ、ゲーム依存関係、実際の起動/入力/音声 |
| ブラウザ | `GOOS=js GOARCH=wasm` | HTTPホスト、`wasm_exec.js`との一致、ブラウザコンソール／フォーカス／オーディオ |
| Android/iOS | `ebitenmobile bind` plus ナイティブホスト | cgo、SDK/NDKまたはXcode、ナイトライフ、実際のデバイス |
| Steam | デスクトップビルド、オプションのSteamworks SDK | プラットフォームパッケージング、クライアントサービスおよびValveの審査 |
| コンソール | ライセンスされたプラットフォーム固有のポート/ツールチェーン | 開発者アクセス、SDK、開発キットおよび認定 |

実際に要求され、チェックされたターゲットのみを約束する。公開ビルドタグは、利用可能または完全なコンソールサポートを保証するものではない。現在のアクセスについては、ピン留めされたエンジンの[README](https://github.com/hajimehoshi/ebiten)およびプラットフォームホルダーを確認し、SDKに固有の素材はその許容環境内に保持する。

## Windows

```sh
GOOS=windows GOARCH=amd64 go build -buildvcs=false -trimpath \
  -ldflags="-s -w -H=windowsgui" -o build/mygame.exe .
```

`-H=windowsgui`は起動コンソールを回避する。リリース時のコンソール出力が不可の場合、ログファイル／エラーUIを通じて有用な診断情報を提供する。リソースツール（Goで`.syso`がリンクされている）にアイコンを埋め込むか、あるいは`SetWindowIcon`を呼び出す。v2.10では実行ファイルアイコンをウィンドウアイコンとして使用する。コード署名およびSmartScreenの動作は、実際の配布バイナリでテストが必要である

**Windows Steamビルド**に関して、現在の[Ebitengine Steamガイド](https://ebitengine.org/en/documents/steam.html)では`-X=runtime.godebugDefault=asyncpreemptoff=1`が報告されたフリーズを解決するために推奨されています。これは非同期プリエマプションを無効にします。この設定は、特定のターゲット向けのドキュメント化されたワークアラウンドとして扱い、すべてのビルドに無条件に安全であるフラグとして扱うべきではありません。エンジン/Goのガイドラインをアップグレード時に再確認してください。

## macOS

パッケージャーはユニバーサル無署名`.app`を組み立てる

```sh
CGO_ENABLED=0 GOOS=darwin GOARCH=amd64 go build -buildvcs=false -trimpath -o build/mygame_amd64 .
CGO_ENABLED=0 GOOS=darwin GOARCH=arm64 go build -buildvcs=false -trimpath -o build/mygame_arm64 .
python3 "$skill_dir/scripts/package_macos_app.py" --name "My Game" \
  --bundle-id com.example.mygame --version 1.2.0 \
  --amd64 build/mygame_amd64 --arm64 build/mygame_arm64 --out build
```

`--help`のアイコンやバージョンオプションを確認する。実際に使用するGo/依存ツールチェーンに一致する最低OSを選択する。パッケージャーはMach-Oのデプロイターゲットを読み取り、明示的に低い最低OSを拒否する。Linux上でパッケージングを行う場合、起動、署名、ノータリゼーションの検証は行われない

配布時には、[Appleのナトリゼーションプロセス](https://developer.apple.com/documentation/Security/customizing-the-notarization-workflow)および選択されたストアの要件に従ってください。最終バンドルをmacOSで、適切な識別情報、ハードウェアランタイムおよび必要な権限で署名してください。Steamには、[Valveのプラットフォームドキュメント](https://partner.steamgames.com/doc/store/application/platforms)において特定の署名および権限要件があります。提出、ステープル、検証を実施した後、アーカイブを作成します。たとえば、`ditto -c -k --keepParent`を使用して最終ZIPを作成します。配布されたアーカイブをクリーンなMac上で展開し、起動およびゲートキーパーの動作を確認してください。元のローカルバンドルだけではなく、すべての項目を確認してください。提供されたパッケージャーおよびCIはこれらのステップを実行しません。

## Linux

```sh
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -buildvcs=false -trimpath -o build/mygame .
```

純Goビルドでは、グラフィックス／ウィンドウ／オーディオライブラリが実行時でロードされます。[公式インストールガイド](https://ebitengine.org/en/documents/install.html)を参照してエンジンバージョンを確認してください。ターゲットの配布環境／ランタイムでテストしてください。開発用デスクトップ上でビルドしただけでは、クリーンマシンでの起動を保証できません。Steam／デッキでは、選択されたネイティブランタイムまたはプロトンパス、サポートされているコントローラー、テキストスケール、オーバーレイの動作をテストしてください。

## Steamworks境界

[`go-steamworks`](https://github.com/hajimehoshi/go-steamworks)は、一部のSteamworksのフラットAPIを純Goでバインドしている。具体的なバージョンをピン留めし、そのバインドが公開する関数およびプラットフォームサポートを確認する。これは自動的にすべてのSteam機能を提供するわけではない。バインディングはパッケージ初期化時にそのシェアドライブラリをロードできるため、インポートをストアまたはプラットフォームビルドタグの背後で分離する。`init`以降のランタイムフラグは、SDKライブラリのロードに失敗したビルドを補償できない。デポに関しては、SteamPipeアップロードおよびストアリリースについては`steam-publish`を参照。

ゲーム使用サービスを小さなインターフェースの背後で保持し、他のターゲット／テスト用に非Steam実装を提供する。SDKを意図的に初期化し、ゲームが実行中には`RunCallbacks`を呼び出し、ライフサイクルに応じて終了させる。オフラインまたはサービスが利用不可の場合、保存や達成状況の同期を主張しない。APIの結果に基づいてリトライまたは再調和を行う

リリース時には実際のアプリID、登録された達成名およびデポを用いる。公式Ebitengineガイドは必要なWindowsSteam DLLを説明している。開発`steam_appid.txt`およびテスト資格はリリースパッケージングに漏れず、Steamクライアントを経由してテストを行う。オフライン／再起動／クラウド衝突などの機能が保証されている場合も含む。バインディングコンパイルテストはこれらを検証しない。Steam自動クラウドはカスタムクラウド保存実装を回避する可能性がある；ゲームのニーズおよびValveの現在のドキュメントに基づいて選択する

## ブラウザ、モバイル、およびプラットフォームの準備状況

ブラウザパッケージングにはアーカイブルートに`index.html`、対応するGo`wasm_exec.js`および正しいWASM HTTPサーバーが必要である。ジェスチャー後の実際のホスティング、読み込みエラー、フォーカス、アスペクト比および音声をテストする。ポータルSDKの要件は異なるため、選択されたポータルの統合のみを実装（モニタリングリファレンスを参照）

モバイルでは`.aar`/`.xcframework`の周辺にネイティブホストを必要とする。ライフサイクンスをフォワードし、バックグラウンド終了前に保存を実行し、デバイスでタッチ／セーフエリア／再起動をテストする。提出、署名および購入はそのホスト／ストアフロー内で実行される

将来のポート対応に備え、別々のストレージとプラットフォームサービスを提供し、フォントやアセット、ルールをOSへの直接アクセスから独立させること。ポート対応の意図されたコントロールをメニューおよびテキスト入力でサポートする。ゲームの性質およびターゲット環境に合った論理的なレイアウトを採用し、すべてのゲームに一つの固定解像度を強制しない。リリースの受け入れは、ターゲット環境の現在の要件および実際の実行結果に基づくものであり、このポート可能性チェックリストの内容に依存しない。
