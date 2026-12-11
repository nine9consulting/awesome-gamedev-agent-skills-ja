<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# デスクトップビルド: zipファイル、jamアップロード、インストールサイズおよびSteam

Windows、macOSおよびLinuxプレイヤー向けに読む: サイズ制限付きのzipファイル（ゲームジャム、itch.ioダウンロード、メール）、インストールフォルダ、またはSteamデポ。チェック者のデフォルト`--platform Standalone`は正しいものである。Unity6000.3マニュアルおよびSteamworksドキュメント（2026-11）と照合した

## 制限されているもの

| 制限 | 測定 |
|----------|---------|
| ZIPまたはその他のアーカイブ | パターン1以下に示されたアーカイブファイル |
| インストールサイズ | ビルドフォルダ（デバッグフォルダを除く） |
| Steamダウンロード | ビルドのサイズSteamPipe報告値；Steamは各チャンクを自ら圧縮する |
| Steamアップデートサイズ | 2番目のビルドのダウンロードで、SteamPipeが1 MBチャンクに差分を生成する |

MB単位の制限はしばしば小数で表される（1 MB = 1,000,000バイト）；`ls -l`はバイト単位で表示する

## プレイヤーの圧縮（圧縮方法）

Windowsでは、  macOSLinuxのデフォルトは圧縮なしです。  LZ4HCビルド時にプレイヤーデータを圧縮し、インストールしたフォルダーを縮小します。  LZ4反復用により高速にビルドします([Windowsビルド設定](https://docs.unity.com/en-us/engine/6000.3/manual/platform-specific/windows/standalone-binaries)) スクリプトビルドパス `BuildOptions.CompressWithLz4HC`.

- **ZIPまたはインストールサイズ制限**：まずLZ4HCを使用し、アーカイブを再度測定する。LZ4HCデータのZIPは縮小されず、アーカイブのサイズ減少はフォルダの減少よりも小さい。
- **Steam：デフォルトのままにする** Steamはアップロードおよびダウンロード時にすでにすべてを圧縮しており、Valveはアセット境界を越える圧縮を推奨していない。なぜなら、その変更が複数の1 MBブロックに広がってしまうから([Steam へのアップロード](https://partner.steamgames.com/doc/sdk/uploading)). LZ4またはLZ4HCの場合、Unityはプレイヤーのデータを128KB圧縮されたブロックにまとめて`data.unity3d`ファイルにパッケージ化する([BuildOptions.CompressWithLz4](https://docs.unity.com/en-us/engine/6000.3/script-reference/unityeditor/buildoptions/compresswithlz4)). そのため、小さな変更が後続のすべてのデータに影響し、そのファイルの大部分がSteamPipeにとって新しいように見える。LZ4HCをSteamに適用する際は、インストールサイズがパッチサイズよりも重要である場合に限る。その旨を明記する。
- **変更点を証明する前に圧縮を責める前に確認する**を2回構築し、わずかな変更を加え、両フォルダ(`sha256sum`またはPowerShell `Get-FileHash`)内のすべてのファイルのハッシュを計算する。何も変更されていないファイルが異なる（`data.unity3d`、大きな`resources.assets`、またはAssetBundlesが名前に新しいハッシュを含む）場合、パッチが大きくなる。

## デバッグフォルダは除外する

バーストが書く  `<Product>_BurstDebugInformation_DoNotShip`そして  IL2CPP書く  `<Product>_BackUpThisFolder_ButDontShipItWithYourGame`データフォルダの横にある。 シンボルを保持して生成します C++数百MBの場合、出荷すべきではありません([バースト変更ログ](https://docs.unity3d.com/Packages/com.unity.burst@1.8/changelog/CHANGELOG.html), [IL2CPPビルドファイル](https://docs.unity3d.com/2021.2/Documentation/Manual/WindowsPlayerIL2CPPBuildProducedFiles.html)) 保存するか、別々にアーカイブして、このビルドからクラッシュレポートを記号化できます。 Windows では、プロファイルの作成 → コピー  PDBファイルはプレーヤーにPDBを追加します。リリースのためにオフにしてください。

### パターン1: デバッグフォルダを除いたzip作成

```bash
# From the folder that holds the build folder (Windows example names)
zip -qr -9 MyGame.zip MyGame \
  -x '*_BurstDebugInformation_DoNotShip/*' '*_BackUpThisFolder_ButDontShipItWithYourGame/*'
unzip -l MyGame.zip | grep -E 'DoNotShip|DontShip' || echo "debug folders excluded"
ls -l MyGame.zip
```

Windowsで`zip`がなければ、`Compress-Archive`はフォルダを除外できない：まず、2つのフォルダを含まないビルドをコピーする（`robocopy MyGame MyGame-ship /E /XD *_DoNotShip *_ButDontShipItWithYourGame`）、その後、そのコピーを圧縮する

### パターン2：Steamデポから除外する

デポビルドスクリプトにおいて、`FileMapping`の隣に

```text
"FileExclusion" "*_BurstDebugInformation_DoNotShip*"
"FileExclusion" "*_BackUpThisFolder_ButDontShipItWithYourGame*"
```

Steamworksドキュメントは、`FileExclusion`パターンのワイルドカード行（例：`"*.pdb"`）を記述している。アップロードステップは`steam-publish`に属する

## Steamパッチを小さく保つ

SteamPipeは変更された1 MBチャンクのみを送信するため、小さなパッチは場所によって変化したデータから生まれる。レベルまたは機能ごとにコンテンツを分割（アドレスアブルグループまたはAssetBundles）し、それぞれを個別に圧縮することで、レベルの修正はそのレベルのファイル内に保たれ、新しいコンテンツは新しいファイルに記録される。確認のため、1つの小さな変更を含むテストビルドを作成し、そのダウンロードを前ビルドと比較する

## 証明する

アーカイブを解凍（またはSteamビルドをインストール）し、空のフォルダに配置したクリーンなマシンまたはアカウント上で実行し、ゲームプレイに移行して使用したアセットを確認してください。古いビルドフォルダや残りのデバッグフォルダがあると、測定したサイズが正確でなくなるため、常に空の出力フォルダにビルドしてください。
