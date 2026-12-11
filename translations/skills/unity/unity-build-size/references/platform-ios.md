<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# iOS (App Store, TestFlight)

iPhone または iPad が対象のときにはこの内容を読みましょう。チェックを行う際に `--platform iPhone` を渡してください（つまり `.meta` が iOS に該当する名前です）。Unity 6000.3 マニュアルおよび Apple のドキュメント（2026-11）と照合しました。

## 制限されているもの

- **App Store**: 4 GBの未圧縮アプリ、および500 MBが実行ファイルの`__TEXT`セクション（デプロイターゲットiOS 9以降）に適用される（[最大ビルドファイルサイズ](https://developer.apple.com/help/app-store-connect/reference/app-uploads/maximum-build-file-sizes)）。
- **セルラーダウンロード**: Unityのマニュアルではまだ200 MBのオーバーザアイリミットが記載されており、ユーザーがiOS13以降からそれを上書きできるようになっており、ユーザーが気にしている場合はその限界を下回るように留める([iOS プレイヤーのサイズを最適化してください](https://docs.unity3d.com/6000.3/Documentation/Manual/iphone-playerSizeOptimization.html)).
- App Storeはバイナリを暗号化した後、圧縮するため、同じアプリのローカルZIPファイルよりもストアサイズが大きくなる（同じページ）。

XcodeプロジェクトのUnity書き出しと、ローカルビルド内の`.app`は、ユーザーがダウンロードするものではない。代わりに、スリム化されたバージョンを測定する([アプリのサイズを小さくする](https://developer.apple.com/documentation/xcode/reducing-your-app-s-size)):

1. XcodeでProduct → Archive。
2. アーカイブをAd Hocまたは開発用にエクスポートし、アプリのスリム化を「すべての互換デバイス変体」に設定してください。
3. エクスポートフォルダの `App Thinning Size Report.txt` を読みましょう：各デバイス変体ごとの圧縮および未圧縮サイズ。

アップロード後、App Store Connectではビルドメタデータページにビルドファイルサイズが表示されます。

## 最初の手順、順番に

1. **Xcode 26以降でリリースビルドをアーカイブ**（App Store Connectは2026-04-2-以降、これを必要とする）。デバッグビルドはシンボルを保持し、実際の状況を反映しない。
2. **テクスチャと音声**: `--platform iPhone`のメインフロー。ASTCが推奨されるフォーマットであり、最も古いMetalデバイス(A7)のみがそれをサポートせず、実行時に展開する([プラットフォームごとに GPU テクスチャフォーマットを選択してください](https://docs.unity3d.com/6000.3/Documentation/Manual/texture-choose-format-by-platform.html)).
3. **コードサイズ**: マネージドストリーリングレベル、API互換性レベル .NETスタンダード。ストリーリングおよびその破損は`unity-build-pipeline`の責任範囲に属する。
4. **圧縮方法**: iOSはデフォルトで圧縮されない。LZ4HCはインストールデータを縮小するが、IPAは既にZIP形式であるため、ダウンロードサイズが小さいと主張する前に、スリム化レポートを確認する。
5. **大きなオプションコンテンツ**: オンデマンドリソース（プレイヤー設定→オンデマンドリソースを使用、AssetBundlesタグ付きでダウンロード）は初期インストールから除外される（[オンデマンドリソース](https://docs.unity.com/en-us/engine/6000.3/manual/platform-specific/iphone/ios-building-and-delivering/app-thinning/ios-ondemand-resources)）。AppleはオンデマンドリソースAPIをiOS27（「バックグラウンドアセットを使用」、[NSBundleResourceRequest](https://developer.apple.com/documentation/foundation/nsbundleresourcerequest)）で廃止し、Unityのマニュアルには[バックグラウンドアセット](https://developer.apple.com/documentation/backgroundassets)が記載されていない。新しいプロジェクトでODRに依存する場合、ユーザーに事前に説明する。
6. **ビットコードのアドバイスを無視** Xcode 14でビットコードが非推奨となり、App Storeはビットコードの提出を受付しなくなったため、古いガイドでビットコードがアップロードサイズを増大させるという記述は適用されない（[Xcode 14のリリースノート](https://developer.apple.com/documentation/xcode-release-notes/xcode-14-release-notes)）。

## 証明する

デバイスにエクスポートされたビルドをインストール（Xcode → Window → Devices and Simulators、または TestFlight）、プレイしてゲームプレイを確認し、変更したアセットを確認してください。
