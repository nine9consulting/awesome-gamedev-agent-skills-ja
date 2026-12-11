<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Android (APK, AAB, Google Play)

Android デバイスまたはストアのターゲットの場合に読む。チェック時に `--platform Android` を渡す。Unity 6000.3 マニュアルおよび Play Console ヘルプ（2026-11）と照合。

## 制限されているもの

Google Playは、ユーザーのAABから計算された**圧縮後のダウンロードサイズ**を測定し、`.aab`ファイルではなくする。現在の制限([Play Console help](https://support.google.com/googleplay/android-developer/answer/9859372)):

| パーツ | 制限 |
|------|-------|
| ベースモジュール | 500 MB |
| 1つのアセットパック | 1.5 GB |
| ベースモジュール、機能モジュール、インストール時アセットパックの合計 | 4 GB |
| ファストフォローおよびオンデマンドアセットパックの合計 | 30 GB |
| APKとしてアップロードされたアプリ | 100 MB ごとに APK |

オーバー200 MBでは、モバイルデータ使用時にユーザーに警告を表示する。Unityの6000.3マニュアルは古い200 MBベースモジュール制限（[Google Playの配信要件](https://docs.unity3d.com/6000.3/Documentation/Manual/android-distribution-google-play.html)）を示しており、200 MBを快適な目標とし、500 MBを厳格な目標とすることが適切。他のストアは独自の制限を設けるため、ユーザーが明言していない場合は、どのストアかを確認する。

APKの制限では、`.apk`ファイルサイズは数値(`ls -l`)である。Play時の実行には、[bundletool](https://developer.android.com/tools/bundletool)で測定されるべきものがある。

```bash
bundletool build-apks --bundle=MyGame.aab --output=MyGame.apks
bundletool get-size total --apks=MyGame.apks
```

## 最初の手順、順番に

1. **ターゲットアーキテクチャ：ARM64 のみ**は、ユーザーが32ビットデバイスをサポートしなければならない場合を除き、各アーキテクチャごとにIL2CPPおよびエンジンのネイティブライブラリのコピーを追加する。AABを使用すれば、Playは各デバイスにそのアーキテクチャに合ったもののみを提供するため、ARMv7ではアップロードがダウンロードより増加する。APKの場合、**ターゲットアーキテクチャごとに分割されたAPK**を有効にする([Android プレイヤー設定](https://docs.unity3d.com/6000.3/Documentation/Manual/class-PlayerSettingsAndroid.html)).
2. **テクスチャ**：メインワークフローを `--platform Android` で実行。ASTC は現在のデバイスで推奨されるフォーマットであり、ブロックサイズが大きいほど1ピクセルあたりのビット数が少なくなる（各 ASTC ブロックは128ビットであり、4x4は8bpp、6x6は約3.6bpp、8x-8は2bpp。アーティファクトが現れる場所ではブロックサイズを小さくする。Player Settings に複数のテクスチャ圧縮フォーマットをリストアップすることで、各 AAB が持ち、Play がデバイスごとに1つずつ提供する ([textureCompressionFormats](https://docs.unity.com/en-us/engine/6000.3/script-reference/unityeditor/playersettings/android/texturecompressionformats) が適用される)。
3. **ベースモジュールの上限を超える場合：アプリケーションバイナリを分割** (公開設定) により、AABはベースモジュールに加え、インストール時にアセットパックを取得する。大きなオプションコンテンツはカスタムファストフォローまたはオンデマンドアセットパックに配置される（[プレイアセットデリバリー](https://docs.unity3d.com/6000.3/Documentation/Manual/play-asset-delivery.html), [配布サイズの最適化](https://docs.unity3d.com/6000.3/Documentation/Manual/android-optimize-distribution-size.html)）。
4. **圧縮方法：デフォルトを維持** AndroidではデフォルトがZIPであり、LZ4HC（[圧縮方法の行](https://docs.unity.com/en-us/engine/6000.3/manual/platform-specific/windows/standalone-binaries)）よりもわずかに圧縮効果が良い。
5. **ミニファイ** (公開設定 → ミニファイ → リリース) によりJava/Kotlinコードがトリムされ、通常は数MB程度の削減。R8はプラグイン（広告、IAP、アナリティクス）がリフレクションでアクセス可能なクラスを削除でき、実行時のみクラッシュとして現れるため、プラグインのkeepルールが整備されており、デバイス上でテストされた場合にのみ有効にする。
6. **デバッグシンボル**: バンドルに含まれる記号は、  `.aab`ファイルサイズが大きく、プレイのクラッシュレポート用にあります。 制限があるとき  `.aab`ファイル自体(a)  CIキャップ、アップロードツール)は、代わりに別のジッパーとしてエクスポートします([Android シンボル](https://docs.unity.com/en-us/engine/6000.3/manual/platform-specific/android/developing/testing-and-debugging/symbols), [ネイティブシンボル](https://developer.android.com/build/include-native-symbols))
7. **ビデオ**は`StreamingAssets`に完全にバイト単位で一致する。表示したサイズに従ってH.264に再エンコードし、`ffmpeg -i in.mov -c:v libx264 -crf 23 -pix_fmt yuv420p -c:a aac out.mp4`: 8ビット4:2:0はAndroidのハードウェアデコーダが再生できる形式([Android メディアフォーマット](https://developer.android.com/media/platform/supported-formats)).
8. **コードサイズ** (ストリーリングエンジンコード、マネージドストリーリングレベル、IL2CPPコード生成) は`unity-build-pipeline`に属する；ネイティブライブラリがAPKを上回った場合にその場所へ移動する。

## 証明する

Play が提供するコンテンツをインストールし、ゲームプレイに反映する：

```bash
bundletool install-apks --apks=MyGame.apks
```

APK について、`adb install -r MyGame.apk` を確認。実際のデバイス上で再圧縮したテクスチャを、プレイヤーが見える距離で確認する。
