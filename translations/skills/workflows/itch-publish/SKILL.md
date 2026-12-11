<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# itch.io パブリッシュ（バートル）

itch.io ページにビルドを取得し、常に最新の状態を維持する。ページはユーザーがブラウザ内で作成される。すべてのアップロードは **バートル** および itch.io の CLI を経て、1つのコマンドで行われる：`butler push`。Butlerはチャンネルの前のビルドと比較し、変更部分のみをアップロードする。CI およびフルフラグリストは `references/butler-ci.md` に記載されており、制限や期限付きルールはバージョンノートに記載されている。

## 使いどころ

- itch.io ページの作成または更新、バートルへのインストールまたはログイン、ビルドのプッシュ、チャンネル名の選択、アップロードのバージョニング、ジャムやデモ、リリースビルドの配信。
- プロジェクトのシグナル:  `butler`スクリプトまたは CI, `BUTLER_API_KEY`, ア  `.itch.toml`マニフェスト。

**対象外：** Steam（`steam-publish` を使用）；ジャムの範囲とスケジュール（`game-jam` を使用；このスキルはアップロードのみ）；ゲームの構築またはエクスポート（エンジンスキル）。

## 作業手順

1. **ページがまず存在する必要がある**執事は既存のページにのみ押します。 ユーザーにそれを作成してもらいましょう  `itch.io/game/new`ページを報告する URL. 以下の設定を求めます。  *プロジェクトの種類*滞在  **ダウンロード可能**ネイティブビルド用、またはそれ(ビルド)用  **HTML**ブラウザゲーム用。可視性は維持される  **ドラフト**(または、テスト担当者のパスワード付き)ページ終了まで制限。最初の公開版が『最 最 最 最 最 最 最 最 最 最 最 最 最 最 . . 』 に一度、そして二度と掲載されないため。
2. **ターゲットを確認する** `<user>/<game>` は小文字のページアドレス：`finji.itch.io/overland` は `finji/overland` である。チャンネル名を今すぐ選択（パターン2）し、それらを永遠に再利用する。
3. **バートルをインストール** を `itchio.itch.io/butler` または itch アプリからローカルに取得；CI では、参照にあるピン留めされた、チェックサムで検証されたインストールを使用する。`butler version` で確認する。
4. **ポータブルビルドフォルダを準備する** はプレイヤーが実行するファイルの正確なリストである。フォルダ（またはそのフォルダ内の `.zip`）をプッシュするが、インストーラーや圧縮されたパッケージは絶対に使用しない（注意点）。
5. **プッシュをドライランする** およびファイルリストを確認する（検証、ステップ1）。ログインは不要。
6. **ログイン** `butler login` はブラウザを開くため、ユーザーにそれを実行し、承認してもらうよう求める。CI で `BUTLER_API_KEY` をシークレットから設定する。
7. **プッシュ：** `butler push <dir> <user>/<game>:<channel> --userversion <version>`。最初のプッシュはすべてをアップロードし、その後の同じチャンネルへのプッシュは差分をアップロードする。
8. **ページを終了します。** を実行し、*ゲームを編集* でユーザーにプラットフォームタグを修正（ビルドが実行されたプラットフォームのみ）を依頼し、*このファイルはブラウザで再生されます*をチェックしてHTMLチャンネルを有効にし、**AI生成の開示**に答える、成人コンテンツを*メタデータ → 分類*以下に設定し、保存する。
9. **後で更新** を同じチャンネルにプッシュすることで実行する。`butler push-preview` は最初に変更される内容を示す。

## パターン

### 1. 各プラットフォームごとに1チャンネルを設定

```bash
# butler push <directory-or-zip> <user>/<game>:<channel>
butler push ./build/windows leafy/my-game:windows --userversion 1.2.0
butler push ./build/mac     leafy/my-game:osx     --userversion 1.2.0
butler push ./build/linux   leafy/my-game:linux   --userversion 1.2.0
butler push ./web           leafy/my-game:html    --userversion 1.2.0  # page Kind = HTML
```

`--userversion-file build.txt` はファイルからバージョンを読み込みます。どちらのフラグも指定されない場合、itch は自動増分整数を使用し、更新 API（参照）はバージョンを報告しません。

### 2. チャンネル名は初期プラットフォームタグを設定します

```text
Substring in channel name -> tag:  win / windows -> Windows   mac / osx -> macOS
                                   linux -> Linux             android -> Android
Several platforms in one channel:  butler push ./jar leafy/my-game:win-linux-mac
Convention: lowercase, dash-separated (windows-beta, osx-demo, soundtrack).
No CPU-architecture tag: name the channel (windows-arm64) if you ship several.
Tags are only the first guess; fix them on Edit game.
```

### 3. フィルタリング、非表示、条件付きプッシュ

```bash
butler push ./build leafy/my-game:windows --ignore '*.pdb' --ignore '*.dSYM'   # repeatable
butler push ./build leafy/my-game:windows-beta --hidden    # only when CREATING a channel
butler push ./build leafy/my-game:windows --if-changed     # skip an empty patch (CI reruns)
butler status leafy/my-game                                # channels, builds, versions
```

## 確認

これらの処理を自分で実行し、結果を報告してください

1. `butler push <dir> <user>/<game>:<channel> --dry-run`(それに加えて、同じもの)  `--ignore`フラグス:すべてのファイルと終了を一覧表示します `Would push <size> (<n> files, ...)`. 資格情報は必要ありません。 実行可能ファイル(または)を確認してください  `index.html`根本から HTML) は存在しており、記号、編集ファイル、インストーラーは存在しない。 フォー HTMLまた、バージョンノートのファイル数とサイズを制限と一致させることも確認してください。
2. `butler validate <dir>`（オフラインモード）は 0 を返します。`.itch.toml` が指定されない場合、itch アプリが起動するファイルを一覧表示し、指定された場合、パースエラーまたはパスが欠落したアクションに対して失敗します。
3. 実際のプッシュ後、`butler status <user>/<game>` は新しいビルドとユーザー版のチャンネルを表示します。処理はバックグラウンドで終了し、ビルドはすでにダウンロード可能です。
4. ユーザーにログアウト状態（またはプライベートウィンドウ）でページを開いてもらい、ビルドをダウンロードまたはプレイし、それが開始されたことを報告してもらуйください

## 注意事項

- **インストーラをプッシュします** はitchのポータブルビルドにパッチを適用するが、`.exe`/`.msi`のインストーラはパッチを無効化し、itchアプリの自動更新を妨げ、プレイヤーが持たない管理者権限を必要とする可能性がある。
- **事前に圧縮されたビルド** コンパレートアーカイブまたはアーカイブのアーカイブは、わずかな変更でも全体のブロブを再構成するため、すべてのパッチが大きくなる。シンプルなファイルをプッシュする。Butler が圧縮する。
- **1つの`.zip`を含むフォルダ。** バルトはそれを解凍し、中身を展開して、zip内にzipを避ける。`--no-auto-unzip` はzipを1つのオーバーレイファイルとしてアップロードする。
- **HTML5 ゲームはダウンロードとして表示されます。**チャンネル名で設定されていない2つの設定:ページ  **種別**= HTMLブラウザ上で再生されたチャンネルがチェックされた *ゲームを編集*.
- **HTML5 が空白ページまたは 403 エラーを表示します。** `index.html` はアップロードルートに必須である。CDN は大文字小文字が敏感であり、ゲームをサブフォルダから提供（ルート絶対`/`パスは破損し、相対パスを使用）、フォルダURLに対して403を返し、他のドメインへのリクエストをHTTPSのみ許可する。バージョンノートの記載にあるHTML5の制限内にビルドを維持する。
- **ウェブゲームの販売** HTML ページは、寄付のみで利用料を収集する；ページをダウンロード可能に設定して販売する。
- **`invalid target (bad user)` / `(bad game)`.** のターゲットは、ページアドレスが正確に一致し、小文字でなければならず、ページがすでに存在している必要があります。
- **macOS `.app` の構造が失われます。** `.app`フォルダ自体（またはその親フォルダ）をプッシュする。バルトはバンドルをトップレベルフォルダとして保持し、MacおよびLinuxバイナリに対して実行権をデフォルトで設定する。
- **既存のチャンネルに`--hidden`を適用するとエラーが発生します。** これはチャンネルが作成されたときにのみ適用される。*ゲームを編集*で非表示を解除する。
- **チャンネルのタイポが複数ダウンロードを引き起こす** `windows` および `win-final` はページ上の別々のファイルである。
- **有料ページが削除されたり、支払いが凍結された場合** 支払い処理サービスは、一部のテーマを拒否し、成人コンテンツは分類が必要である。ユーザーに itch.io の作成者 FAQ を確認してから価格設定を依頼する。
- **API が CI ログに含まれている場合** プリントされた`BUTLER_API_KEY`が侵害された場合、直ちにAPIキーのページでそれを取り消す。

## 参考資料

- `references/butler-ci.md` を読み込む必要があるのは、CI からアップロードする場合（GitHub アクションまたはGitLab）、ピン留めされたバーティーをインストールする場合、上記に示されていないフラグが必要な場合、またはゲーム内アップデートチェックを追加する場合です。
- 主要ドキュメント：[butler マニュアル](https://itch.io/docs/butler/)、[HTML5 のアップロード](https://itch.io/docs/creators/html5)、[品質ガイドライン](https://itch.io/docs/creators/quality-guidelines)（タグ付け、AIの開示、削除）。

## 関連 Skills

- `steam-publish`：Steam で同じゲームを SteamPipe で実行。
- `game-jam`：ほとんどのジャムは itch.io で実行され、このスキルはアップロードを処理します。
- `prototype-fast`：ドラフトまたは制限ページに早期プロトタイプを共有します。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- **バートル：** 最新リリース v15.32.0 (2026-10-06)。このページのすべてのフラグが `--help` と照合された。`push --dry-run` は認証情報なしで実行された。
- **HTML5 のアップロード制限：** 最大1,000ファイル、500 MB すべてのファイルで合計、200 MB 1ファイルあたり、パス名あたり240文字。ファイル名は大文字小文字を区別し、UTF-8までです。itch.io はリクエストの制限を引き上げる可能性があります。
- **ビルドサイズ：** バックエンドは、30 GB 未圧縮サイズを超えるビルドを拒否する。
- **AIの公開：** 生成AIコンテンツを含むプロジェクトは、AI開示セクションにその事実を明記しなければならない。ゲームアセット、サウンドトラック、物理ゲーム、コミックおよび小説ページにその記載がない場合、削除される可能性がある。伝統的なゲームAI（パスファインディング、プロシージャル生成、ダイナミック難易度）にはタグの記載は不要である。
- **最新情報：** ページは、初めて公開された時点で「最新」に表示される。ドラフトおよび制限ページはリストに含まれない。
- 出典: [バートルリリース](https://github.com/itchio/butler/releases/tag/v15.32.0), [ビルドをプッシュ](https://itch.io/docs/butler/pushing.html), [HTML5 のアップロード](https://itch.io/docs/creators/html5), [品質ガイドライン](https://itch.io/docs/creators/quality-guidelines), [アクセス制御](https://itch.io/docs/creators/access-control).
