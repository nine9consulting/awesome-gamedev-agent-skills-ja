<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Web (WebGL / WebGPU) ビルド

ブラウザのターゲットの場合：itch.io、ゲームポータル、自サイトを参照してください。チェック者に`--platform WebGL`を渡してください。Unity 6000.3マニュアル（2026-11）と照合済みです。

## 制限されているもの

- **ホストのファイルごとのおよび総合的な制限。** itch.io HTML5 アップロード：最大1,000ファイル、500 MB が展開され、**200 MB ごとに1ファイル分**、パスごとに240文字（[itch.io HTML5 ドキュメント](https://itch.io/docs/creators/html5)）。アップロードファイルのうち、`Build/*.data` ファイルがファイル単位の制限に最も近いので、各ファイルを確認する必要があり、総ファイル数だけを確認するべきではない。
- **プレイヤーがダウンロードする内容。**：圧縮ファイル（`*.data.br`、`*.wasm.br`、または`.gz`）。これらはホストのファイル単位制限に適用されるため、圧縮もその制限に含まれる。

ビルドレポートのサイズはウェブ圧縮前なので、ダウンロード量を過大評価しています。実際の`Build/`フォルダのサイズを測定してください。

```bash
ls -l path/to/WebBuild/Build/
```

## 最初の手順、順番に

1. **リリースビルドを構築する。** 圧縮形式はリリースビルドにのみ適用され、開発ビルドはまったく圧縮されない（[Webアプリケーションをデプロイ](https://docs.unity.com/en-us/engine/6000.3/manual/platform-specific/webgl/building-distribution/deploying)）。開発ビルドが制限を測定する場合、そのサイズは数倍大きくなる。
2. **圧縮形式 = Brotli** (プレイヤー設定→配布設定)。デフォルトはgzip。Brotliファイルは小さいが、ChromeおよびFirefoxはHTTPS上でしかBrot取解読できないため、サーバーは`Content-Encoding: br`を送信しなければならず、`.br`ファイルにはitch.ioがそのヘッダーを送信する。`.br`のファイルに終了する。ヘッダーを設定できないホスト向けにのみ、デコンプレッションフォールバックを有効にする。それは起動を遅くする。
3. **コード最適化 = ディスクサイズ（LTOを含む）** (ビルドプロファイル → Web)。Unity はリリースビルドに推奨されているが、ビルド速度が遅い ([Webビルド設定](https://docs.unity.com/en-us/engine/6000.3/manual/platform-specific/webgl/building-distribution/web-build-settings)）。スクリプト内で `UnityEditor.WebGL.UserBuildSettings.codeOptimization =    UnityEditor.WebGL.WasmCodeOptimization.DiskSizeLTO` ([モバイル向けに最適化](https://docs.unity.com/en-us/engine/6000.3/manual/platform-specific/webgl/building-distribution/web-optimization-mobile)）として利用される。これは `Library/` に保持されたユーザー設定であり、`ProjectSettings/` には存在しない（Unity の自身の `optimize-web` スキルノートでも同じことが述べられている）。したがって、CI マシンはエディタからその設定を継承しない：リリースを作成するビルドスクリプトに設定を記述する必要がある。
4. **コードサイズ**: エンジンコードの削除を有効にし、API 互換性レベル = .NET スタンダード。例外の処理を「なし」に設定すると保存量が最大になるが、その場合に発生した例外はプレイヤーを中断するため、ゲームやプラグインが例外をキャッチする必要がない場合にのみ使用する。それ以外は「明示的に投げられた例外のみ」（または WebAssembly 2023 を使用して例外のオーバヘッドを回避） ([推奨されるプレイヤー設定](https://docs.unity.com/en-us/engine/6000.3/manual/platform-specific/webgl/building-distribution/web-optimization/player)）を採用する。管理削除レベルおよび `link.xml` の破壊は `unity-build-pipeline` に属する。
5. **アセット**: 主なワークフロー（チェック、glTF、テクスチャ、オーディオ）は適用されるが、オーディオに関して1つの違いがある：Webでは、選択したフォーマットにかかわらずすべてのクリップを AAC にエンコードし、Compressed In Memory および Decompress On Load の読み込みタイプのみをサポートしており、Streamingはサポートしていない（[Webでの音声](https://docs.unity.com/en-us/engine/6000.3/manual/platform-specific/webgl/develop/audio)）。音楽の品質スライダーを下げることでサイズを小さくする。Webにおけるテクスチャ圧縮は、ビルドごとにサブターゲットを持つ（デスクトップブラウザ用は DXT、モバイル用は ASTC または ETC2；ビルドプロファイル → テクスチャ圧縮）。モバイルブラウザ向けビルドで DXT テクスチャを使用すると、実行時において圧縮を解除するため、ターゲットを観客に合わせて選択する（[Webでのテクスチャ圧縮](https://docs.unity3d.com/6000.3/Documentation/Manual/webgl-texture-compression.html)）。
6. **すべての設定を終えても1ファイルが上限を超える**: コンテンツを `.data` ファイルから Addressables グループに移動（各バンドルは個別のファイル、ローカルまたはリモート）し、レベルを必要に応じて読み込む。Addressables の設定は `unity-build-pipeline` に属する。

## 証明する

Webサーバーでビルドを開くのは、決して最初から  `index.html`ディスク上。 送信しない単純な静的サーバー  `Content-Encoding`デコンプレッション・フォールバックが起動しない限り、ブロトリのビルドを開始できません。 以下のいずれかを使用してください:

- エディタの **ビルドおよび実行**；
- `unity build run`いつ   UnityCLIインストールされています(ループバック専用ローカルサーバーから記録されたWebビルドを配信します)。
- itch.ioドロップページ（本体ホスト）

ブラウザの開発者ツールのネットワークタブで、`.br`ファイルが`content-encoding: br`を返していることを確認し、転送サイズを記録してください。その後、プレイを開始し、縮小したアセットを確認してください。
