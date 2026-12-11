<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# エクスポートプリセットとCLIリファレンス（Godot 4.7）

`godot-export`の深さ補助。

コンテンツ：export_presets.cfg；便利なコマンドラインフラグ；カスタム機能タグ；Web（HTML5）の詳細；Android；macOS / iOS；PCKのパッチングおよびDLC；暗号化

## export_presets.cfg

*プロジェクト > エクスポート*で生成または編集されたもので、CIおよびチームメンバーがプリセットを共有できるようにコミットしてください。これはINIスタイルのファイルで、各プリセットごとに`[preset.N]`ブロックと対応する`[preset.N.options]`ブロックを持ちます。例の形状（最初から手作業で作成しないでください — エディタが自動で作成します）：

```ini
[preset.0]
name="Windows Desktop"
platform="Windows Desktop"
runnable=true
export_path="build/windows/game.exe"
custom_features=""
exclude_filter=""
include_filter=""

[preset.0.options]
binary_format/embed_pck=false
application/icon="res://icon.ico"
application/product_name="My Game"
codesign/enable=false
```

Godot 4.7では、通常の共有エクスポート設定を`export_presets.cfg`に、機密情報（キーストアパスワード、暗号鍵など）を`.godot/export_credentials.cfg`に保存します。認証ファイルはバージョン管理に含めないでください。安全に提供するか、必要となるシークレットをCIに注入してください（コミットしないでください）

## 便利なコマンドラインフラグ

```
godot --headless                      run without a window/GPU
      --path <dir>                    project directory (where project.godot is)
      --export-release "<preset>" <out>   export a release build
      --export-debug "<preset>" <out>     export a debug build
      --export-pack "<preset>" <out>      export only the .pck/.zip data (extension decides)
      --export-patch "<preset>" <out>     export only files changed vs. the base packs
      --patches <a.pck,b.pck>         base packs for --export-patch (comma-separated)
      --install-android-build-template    install the Gradle template before exporting
      --quit-after <frames>           auto-quit after N main-loop iterations (smoke tests)
      --main-pack <file.pck>          run a specific data pack
      --verbose                       detailed logging
      -- <args>                       pass args to your game (OS.get_cmdline_user_args())
```

正確なプリセット`name`（大文字小文字・スペースに敏感）を使用してください。プロジェクトディレクトリから実行するか、`--path`を渡してください。エクスポートに失敗すると終了コードが0でないため、CIで確認してください

## カスタム機能タグ

プリセットの *機能*（または `custom_features`）の下にタグを追加し、実行時において `OS.has_feature("tag")` で分岐します。一般的なビルトイン：`web`, `windows`, `macos`, `linux`, `android`, `ios`, `mobile`, `pc`, `debug`, `release`, `editor`, `template`, `dedicated_server`, `64`/`32`。`demo` タグを使用して、同じプロジェクトからコンテンツ制限付きのビルドを配布します。

## Web（HTML5）の詳細

- 出力は`index.html` + `.js`/`.wasm`/`.pck`です。HTTP(S)で提供してください
- *スレッドサポート* (`variant/thread_support`) は 4.3 以降から **デフォルトで無効** となり、シングルスレッドビルドは任意の静的ホスト上で実行されます。スレッド付きビルドには **クロスオリジン隔離** が必要です。
  - `Cross-Origin-Opener-Policy: same-origin`
  - `Cross-Origin-Embedder-Policy: require-corp` なしでは、`SharedArrayBuffer`が利用できず、ページに「以下の機能が不足しており、GodotプロジェクトのWeb実行に必要な機能が欠けている」と表示され、ゲームが開始されません
- itch.io：ブラウザで再生するように「このファイルはブラウザで再生されます」と設定し、SharedArrayBuffer サポートオプションを有効にします。GitHub ページではヘッダーを設定できません — スレッドを無効にして、ヘッダーを設定できるホストを使用するか、または PWA オプション *クロスオリジン隔離ヘッダーを確認* を有効にし、そのサービスワーカーがヘッダーを追加します。
- サイズを減らす：圧縮を有効にし、使用されていない機能を削除し、必要に応じて"拡張機能サポート"のトグルを考慮する。

## Android

- AndroidのSDKとOpenJDKパスを、エディタ設定＞エクスポート＞Androidで設定します。
- Androidビルドテンプレートをインストール（プロジェクト > Androidビルドテンプレートをインストール）して、カスタムGradleビルド／プラグインを設定する。
- **デバッグキーストア**（デバッグ時は自動）と **リリースキーストア** を提供し、ストアビルド用に設定します。ネットワークゲームでは `INTERNET` パーミッションを追加します。
- アーキテクチャを選択（現代のデバイスではarm64-v8aが標準です）

## macOS / iOS

- macOSの配布：コード署名を有効にし、Apple開発者IDを提供し、`.app`/`.dmg`をナトリアル化する必要があります。それ以外ではGatekeeperがそれをブロックします。
- iOSはXcodeプロジェクトをエクスポートし、Xcodeを通じてビルド・署名・提出を行います。

## PCKのパッチングとDLC

追加コンテンツを別々の`.pck`としてエクスポートし、実行時に入力します。

```gdscript
var ok := ProjectSettings.load_resource_pack("user://dlc1.pck")  # mounts into res://
```

パッチパックはファイルを上書きまたは追加できます。`--export-pack`を使用してCIまたは`--export-patch "<preset>" out.pck --patches base.pck`でパッケージを作成し、ベースパッケージから変更されたファイルのみをパッケージ化できます。

## 暗号化

PCK暗号化は、公式テンプレートと**否定**で動作しない：ゲームが起動時にデータを読み込めない。自前でエクスポートテンプレートをコンパイルし、`SCRIPT_AES256_ENCRYPTION_KEY`環境変数に同じキーを設定し、カスタムテンプレートとして選択する必要がある。その後、プリセットの*暗号化*タブ（または`GODOT_SCRIPT_ENCRYPTION_KEY`でCLIエクスポートの場合）に64桁のhexキーを設定し、「エクスポートしたPCKを暗号化」を有効にし、インクルードフィルターを追加する。フィルターを空にすると何一つ暗号化されない。クライアント側の暗号化は非専門的な確認を防ぐが、ユーザーのマシン上の資産を完全に保護することはできない——ビルドに真のシークレットを保存しないでください。
