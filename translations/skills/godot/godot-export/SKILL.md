<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot エクスポート & ビルド (4.x)

コマンドラインからエクスポートプリセットを使ってプロジェクトをビルドし、そのビルドが正常に動作することを確認します。ターゲットは**Godot 4.7**です。エクスポートテンプレートはエディタバージョンと完全に一致しなければなりません。そのため、まず`config/features`の`project.godot`およびCIのGodotバージョンを確認してください。

## 作業手順

1. **`export_presets.cfg` を読みましょう。** 各 `[preset.N]` には `name`（CLI が望むもの）、`platform` および `export_path` があります。ファイルが存在しない場合、*プロジェクト > エクスポート* にプリセットを作成するか、ユーザーに確認を取る必要があります。完全なプリセットを手動で作成しないでください。
2. **対応するテンプレートのインストール** (*エディタ > エクスポートテンプレートの管理*, または `.tpz` を展開して、エラーメッセージで指定されたフォルダにファイルを配置する。たとえば Linux では `~/.local/share/godot/export_templates/4.7.2.stable/` など)。`--export-pack` は必要ない。
3. **CLI からエクスポート**プロジェクトフォルダーから、すでに存在するフォルダーへ: `godot --headless --export-release "<preset name>" build/<platform>/<file>`.
4. **プラットフォームごと：** Web はプリセットの *スレッドサポート* がオン（デフォルトはオフ）のときのみ COOP/COEP ヘッダーを必要とする；Android は SDK パスとキーストアを必要とする；macOS は署名およびノータリゼーションを実行して Gatekeeper を通過させる必要がある。
5. **終了前に確認：**
   - エクスポートコマンドが0を返し、出力ファイルが存在する。非ゼロの終了コードは常に失敗を意味する（テンプレートの欠如、不明なプリセット、書き込み不能なパス）；詳細はログに記録されている。
   - テンプレートを使わず、エクスポートデータをスモークランする: `godot --headless --path <project> --export-pack "<preset>" build/game.pck`、その後 `godot --headless --main-pack build/game.pck --quit-after 300 > run.log 2>&1` および `grep -nE "SCRIPT ERROR|^ERROR:" run.log`。これにより、プリセットのフィルタが除外したファイルや `res://` が書かれたファイルが検出され、読み込み時にのみパッケージされたものだけが読み込まれるため、問題が特定できる。
   - Linuxまたはサーバー向けビルドの場合、同様にバイナリを実行する: `./build/linux/game.x86_64 --headless --quit-after 300`。
   - ここでは実行できないプラットフォーム（コンソール、iOS、署名済みのmacOS アプリ、スマートフォン）: ユーザーにデバイス上でビルドを実行してもらい、起動、保存、読み込みが正常に行われているかを報告してもらう。

## パターン

### 1. コマンドラインによるエクスポート

```bash
mkdir -p build/windows build/linux build/web          # Godot will not create the folder
godot --headless --export-release "Windows Desktop" build/windows/game.exe
godot --headless --export-release "Linux"           build/linux/game.x86_64
godot --headless --export-release "Web"             build/web/index.html
godot --headless --export-debug   "Windows Desktop" build/windows/game_debug.exe
godot --headless --export-pack    "Linux"           build/game.pck   # .zip for a ZIP pack
godot --headless --export-patch   "Linux"           build/patch1.pck --patches build/game.pck
```

### 2. ランタイムでのビルド検出

```gdscript
func _ready() -> void:
    if OS.has_feature("dedicated_server") or DisplayServer.get_name() == "headless":
        start_server_only()           # skip rendering and UI
    if OS.has_feature("web"):
        apply_web_settings()
    if OS.has_feature("demo"):        # a custom tag set in one preset's Features
        limit_content()
```

### 3. エクスポートに耐えるパスの記述

```gdscript
const SAVE_PATH := "user://savegame.tres"   # res:// is read-only inside a .pck

func _ready() -> void:
    print(OS.get_user_data_dir())           # where user:// lives on this platform
```

## 注意事項

- **`No export template found at the expected path`** → テンプレートが欠落または別のバージョン（ベータ/リリース Candidateを含む）です。正確なバージョンをインストールしてください。4.7では1つのプラットフォームのテンプレートのみダウンロード可能です。
- **`Invalid export preset name: ...`** → 名前は大小文字およびスペースに敏感であり、結果として見つかったプリセットが一覧表示される。名前を引用符で囲む。
- **`Can't open file for writing`** → 出力フォルダが存在しない。`mkdir -p` が最初である。
- **ファイルはビルド時にのみ欠落する**→ ファイル  Godotインポートしません( `.txt`その他の未承認の拡張機能は、プリセットにリストされていない限りエクスポートしません  *非リソースファイルのエクスポート用フィルター*(`include_filter="*.txt"`)  `.json`リソースであり、デフォルトでエクスポートされます。 A  `.csv`翻訳としてインポートされるため、RAWファイルはビルド内には含まれません。 `FileAccess`インポートを設定します  *ファイルを保持（そのままエクスポート）*インポートドック内。 除外されたリソース  `exclude_filter`あまりにも消えてしまう。
- **エディタでは保存が可能だが、ビルドでは失敗する** → ゲームが `res://` に書き込みを行っている。`user://` を使用する。
- **Webビルド: 空のページまたは `SharedArrayBuffer` エラー** → *スレッドサポート* はオンになっており、ホストが `Cross-Origin-Opener-Policy: same-origin` および `Cross-Origin-Embedder-Policy: require-corp` を送信しません。スレッドをオフにし、ホストのオプション（itch.io に1つあります）を有効にしたり、PWA オプションを使用してヘッダーを追加します。`file://` は一切機能しません。
- **Webビルドの表示が異なる** → Web では常に互換性レンダラーが使用される。
- **C#プロジェクトはWebにエクスポートされません** → Godot 4ではサポートされていない；`godot-csharp` を参照。
- **セクレットがGitに残る** → キーストアのパスワードおよび暗号鍵は `.godot/export_credentials.cfg` に存在し、`export_presets.cfg` には存在しない。`.godot/` を無視し、CI に環境変数または復元されたファイルを通じてシークレットを提供する。
- **デバッグビルドの配布** → `--export-debug` はリモートデバッガとデバッグチェックを維持し、`--export-release` を配布します。

## 参考資料

- `export_presets.cfg`レイアウトについて、すべてのCLIフラグ、機能タグ、Web、AndroidおよびAppleの設定、PCKパッチおよびDLC、そしてなぜPCK暗号化にはカスタムテンプレートが必要かを`references/presets-and-cli.md`で確認してください。

## 関連 Skills

- `godot-gdscript-headless-testing`輸出前のテスト CI.
- `godot-multiplayer`：エクスポートする専用サーバーコード。
- `godot-csharp`：.NETエクスポートの制限。
- `steam-publish` / `itch-publish`：プレイヤーにビルドを提供する方法。

## バージョンに関する注意

最終確認日：2026-11-30。Godot 4.7.2 CLIヘルプおよび4.7.2のヘッドレスエクスポートを用いたテストプロジェクト（パックエクスポートおよび`--main-pack`実行）に基づいて確認。テンプレートエクスポートは失敗メッセージのみを確認し、テンプレートがインストールされていないためです。

- Godot 4.7.2（2026年8月）が現在の安定版であり、4.8はリリース候補（RC1、2026年11月27日）。
- Web *スレッドサポート*は4.3以降のデフォルト設定で無効になっています。Webエクスポートでは常に互換モードが使用されます。
- 4.7では各プラットフォーム向けテンプレートのダウンロードが追加されました。機密エクスポートオプションは少なくとも4.2から`.godot/export_credentials.cfg`に存在しています。
- 出典: [Godotのリリース](https://github.com/godotengine/godot/releases), [プロジェクトのエクスポート](https://docs.godotengine.org/en/stable/tutorials/export/exporting_projects.html), [Web向けエクスポート](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html), [コマンドラインチュートリアル](https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html), [main.cpp @ 4.7.2](https://github.com/godotengine/godot/blob/4.7.2-stable/main/main.cpp).
