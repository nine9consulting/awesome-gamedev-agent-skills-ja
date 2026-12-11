<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Unity ビルドサイズ

Unityプレイヤービルドをサイズ制限内に収める：制限されているものを測定し、その中で影響が大きい少数のアセットと設定を修正し、再ビルドし、結果が正常に動作することを確認。対象は**Unity 6.3 LTS (6000.3)**；スクリプトはglTFast 6.20.0プロジェクトで検証された。`ProjectSettings/ProjectVersion.txt`の既存プロジェクトのバージョンを維持。

以下のスクリプトパスは、このスキルのフォルダーに対する相対値です。 どちらのスクリプトも、標準ライブラリである標準ライブラリのPython 3.10+です。

## 1. Pin what is limited

ビルドには複数のサイズがあり、誤ったサイズを設定するとユーザーの時間を無駄にします。どのファイルが制限をかけているか、その制限量を確認し、それに該当する参照ファイル **only** を読みましょう。

| Target | What is usually limited | Read |
|--------|-------------------------|------|
| ブラウザ (itch.io、ポートアル、自サイト) | `Build/` 内の各ファイル (itch.io: 200 MB あたりのファイル) および圧縮ダウンロード | [リファレンス/プラットフォーム-web.md](references/platform-web.md) |
| Android (APK, AAB, Google Play) | PlayがAABから計算するダウンロード | [リファレンス/プラットフォーム-android.md](references/platform-android.md) |
| iOS (App Store, TestFlight) | デバイスごとに薄くダウンロードする | [リファレンス/プラットフォーム-ios.md](references/platform-ios.md) |
| Windows, macOS, Linux (zip, jam, Steam) | アーカイブ、インストールフォルダ、またはSteamパッチサイズ | [references/platform-desktop-steam.md](references/platform-desktop-steam.md) |

ユーザーが該当するファイルではなく番号に名前を付けた場合は、その質問を1つ確認してください。 制限なく、ユーザーが支払った金額(ダウンロード、インストールサイズ、パッチサイズ)を選び、測定した金額を記入してください。 変更する前に、そのファイルの現在のサイズを書き出してください。これは比較するベースラインです。

## 2. Measure what ships

一度ビルド(またはこのエディターセッションの最後のビルドを使用)し、ビルドレポートを要約します。

```bash
python scripts/build_report.py ~/Library/Logs/Unity/Editor.log --top 20
```

ログのパス：Windows `%LOCALAPPDATA%\Unity\Editor\Editor.log`、Linux `~/.config/unity3d/Editor.log`、バージョン Unity 6.5 以降 `<project>/Logs/Editor.log` で Use Global Editor Log または `-useGlobalLog` が設定されていない場合、バッチモードでは `-logFile` パス。カテゴリは *what kind* のデータが主導していると示しており、アセット一覧は *どのファイル* を示しています。サイズは圧縮されておらず、MiB で表されているため、これはダウンロードサイズではありません。ステップ1で測定したファイルと比較してください。

Unity CLIがインストールされたとき（`unity --version`）、ビルドを実行しログを保持できる：`unity build . --profile "<Build Profile name>" --output <output path> --log-file build.log`、その後`build_report.py build.log`を実行する。その場合、Editorのビルドプロファイルウィンドウまたはプロジェクトのビルドスクリプトを使用する。

## 3. プロジェクト内の原因を特定する

```bash
# --platform: the one you ship, as Standalone, Android, iPhone or WebGL
python scripts/check_unity_build_size.py path/to/Project --platform WebGL --max-texture-size 2048
```

正しい`--platform`がないと、そのプラットフォームのテクスチャオーバーライドがチェックされない。各`WARNING`はファイル名、設定、見積もりビルドコスト、および`fix:`行を表し、`NOTE`は文脈を意味する。ビルドが参照するアセットはチェックができないため、ビルドレポートと照合する必要がある。ビルドに使用されていないシーンのアセットはコストがゼロである。

## 4. 最も大きなカテゴリからまず修正する

最小の変更から一つのカテゴリずつ進める。これにより、次の測定値が各修正によって得られた成果を示すようになる.

- **glTF/GLB に埋め込まれた画像** (`gltf-embedded-texture`): glTFast 未圧縮でその艦船を提供し、テクスチャインポート機能が存在しない。チェックツールの `fix:` コマンドを実行するか、画像を移動する；最初の画像を読む前に [references/gltf-textures.md](references/gltf-textures.md) を確認する。
- **テクスチャ** (`uncompressed-texture`, `texture-max-size`): 各プラットフォームごとに必要な場合、圧縮を「Normal Quality」とし、Max Size を下げます（下記パターン）。明示的な Format を指定したオーバーライドは圧縮を無視するため、その Format を「Automatic」または圧縮されたものに設定してください。DXT/ETC フォーマットでのダウンロードサイズについては、Use Crunch Compression を利用すると、品質を犠牲にしながらファイルサイズがさらに小さくなります。
- **音声** (`pcm-audio`): 音楽および環境音用Vorbis、短い効果用ADPCM、立体音声が何も追加しない場合はモノラルに変換。
- **リソースとStreamingAssets**: `Resources`フォルダ内のすべてのコンテンツが、ロードされていない場合もプレイヤーに含まれます；`Assets/StreamingAssets`はバイト単位でコピーされます。何も使用していないものは移動してください。
- **メッシュ、アニメーション、ライトマップ**: モデルインポート時のメッシュ圧縮（FBX/OBJ）（glTF：ソースを減らす、`gltf-heavy-geometry`）、アニメーションの圧縮（クリップ）、およびライトマップウィンドウでのライトマップサイズおよびライトマップ圧縮（テクスチャカテゴリがトップの場合）。
- **シーン**: プロファイルのシーンリストからテストシーンを削除してください。
- **コードおよびエンジンのサイズ**: ナイティブライブラリ、`.wasm` またはマネージDLDLがリストのトップにある場合、プラットフォーム参照の設定を適用し、ストリーリングレベルおよび`link.xml`は`unity-build-pipeline`に属します。
- **パッケージング**: プラットフォーム参照はプレイヤーの圧縮、ストレージパッケージング、および配布に含められないデバッグフォルダをカバーしています。

## 5. 再構築し、比較し、証明する

1. **空** 出力フォルダに組み込む (古いフォルダまたは残りのデバッグフォルダがサイズを歪ませる).
2. `build_report.py`を再実行し、チェックツールも再実行する。変更したカテゴリはすべて削除されている必要がある。ステップ1で測定した制限ファイルを再度測定し、変更前と変更後の数値を報告する。
3. ビルドをプレイヤーが実際に取得する方法で実行し、ゲームプレイに到達し、縮小したアセットを確認してください。プラットフォーム参照にはその方法が記載されています（Webビルドにはサーバーが必要です）。ターゲットを実行できない場合は、自社のプラットフォームでビルドを行い、そのものを実行し、テストしたプラットフォームを明記してください。
4. CI および `build_report.py build.log --budget-mb 400` が予算超過時に1を返し、ログが完全なサイズを持たない場合にも同様に返す。圧縮前の総計をチェックしているため、そのファイルの制限がある場合は、配布ファイルを別途確認する。

## 注意事項

- **テクスチャの設定は問題ないが、ビルドサイズが非常に大きい** → テクスチャは `.glb`/`.gltf` モデル内に配置されている。チェックを実行し、`references/gltf-textures.md` に修正が含まれている.
- **ビルドレポート内のテクスチャサイズは、`.meta` の設定値を大きく上回っている** → ビルドプロファイルウィンドウのアセットインポートオーバーライドでテクスチャ圧縮を「強制未圧縮（または強制ノークルッチ）」に設定する。これはチェック者が見られないローカルイテレーションのショートカットであり、リリースビルド前に削除する ([ビルドプロファイルの参照](https://docs.unity3d.com/6000.3/Documentation/Manual/build-profiles-reference.html)).
- **1フォルダ内の複数モデルに対して `.gltf` フィックスを実行**→  `gltf-transform`テクスチャスロットの後に記述する画像の名前(`baseColor_1.png`) 既存のものを上書きするため、すべてのモデルが最後のテクスチャで終わる。 チェッカーズ  `fix:`行は、モデルをまず自分のフォルダーに移動するタイミングを記述します。その後に従ってください。
- **glTF 画像を移動した後に、ノーマルマップが正しく表示されない** → sRGB が導入されたときから存在する。すべてのマップに対して、ベースカラー、エミッシブ、およびスペシャル・ゴッソスペアのペア以外の場合は、sRGB（カラーテクスチャ）をオフにする.
- **LZ4HC によりZIPファイルが小さくなり、Steam パッチが大きくなった** → Steam がダウンロードを自ら圧縮し、Unity の圧縮されたプレイヤーデータは小さな変更を多数のチャンクに分散する。Steam および Android では、圧縮方法を「デフォルト」に保つ。プラットフォームリファレンスを参照.
- **Webビルドのサイズは期待値の何倍にもなります** → これは開発用ビルドであり、Unity は圧縮を行わない.
- **Addressablesコンテンツがビルドレポートのアセットリストに含まれていません** → ローカルグループはバンドルとして構築され、プレイヤーの `StreamingAssets/aa` にコピーされる。プレイヤーのビルドレポートにはその中身のアセットが表示されない。Addressables ビルドレポートウィンドウを使用する。現在の Addressables バージョンは `Library/` に組み込むため、古い `Assets/StreamingAssets/aa` は古くても配布されてしまう。Addressables チェンジログではその削除を推奨している ([変更履歴](https://docs.unity3d.com/Packages/com.unity.addressables@2.9/changelog/CHANGELOG.html)).
- **スプライトをパッケージした際に `uncompressed-texture` の警告が発生** → スプライトアトリズのスプライトはアトリズの設定と共に配布されるため、アトリズの設定を確認する.
- **Max Sizeを小さくした後、テクスチャがぼやけたように見える** → そのテクスチャが画面のピクセルを超過している。Max Size を大きくし、他の目に見えにくい項目を小さくする.
- **チェック結果が `Git LFS pointer` モデルを報告** → クローンにはポインタファイルが存在するため、測定を行う前に `git lfs pull` を実行する.

## パターン：大量のテクスチャにおけるサイズ制限（エディタスクリプト）

まずコミットを行う：これはインポート設定を変更し、差分はレビューとなる。`Editor` フォルダの下に配置し、小さなテクスチャはチェックと同様にスキップされるため、ピクセルアートおよびUIアイコンの設定は維持される。

```csharp
using UnityEditor;
using UnityEngine;

public static class TextureBudget
{
    const int MaxSize = 2048;
    const int MinEdgeToCompress = 1024;

    [MenuItem("Tools/Build Size/Compress Large Textures")]
    static void CompressLargeTextures()
    {
        AssetDatabase.StartAssetEditing();   // one reimport pass instead of one per texture
        try
        {
            foreach (string guid in AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets" }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                if (AssetImporter.GetAtPath(path) is not TextureImporter importer)
                    continue;   // sub-assets of models (glTFast) have no TextureImporter
                importer.GetSourceTextureWidthAndHeight(out int width, out int height);
                if (Mathf.Max(width, height) < MinEdgeToCompress)
                    continue;

                bool changed = false;
                if (importer.maxTextureSize > MaxSize) { importer.maxTextureSize = MaxSize; changed = true; }
                if (importer.textureCompression == TextureImporterCompression.Uncompressed)
                {
                    importer.textureCompression = TextureImporterCompression.Compressed;
                    changed = true;
                }
                if (changed)
                {
                    importer.SaveAndReimport();
                    Debug.Log($"Compressed {path}");
                }
            }
        }
        finally
        {
            AssetDatabase.StopAssetEditing();
        }
    }
}
```

デフォルト設定が変更され、すべてのプラットフォームに適用される。1つのプラットフォームでは、`importer.GetPlatformTextureSettings("Android")` を使用し、`overridden = true`、`maxTextureSize`、`textureCompression` を設定し、その後 `importer.SetPlatformTextureSettings(settings)` を実行する。

## オプションヘルパー

このスキルはファイルとエディターログのみで動作します。これらがインストールされた場合、以下の保存手順が実行されます：

- **Unity CLI** (`unity`, 1.0以降；Unity ハブがこれをインストール)：ログを保持したビルド（ステップ2）と `unity build run` を使って、最終ビルドを起動する（ローカルサーバー上のWebビルドも含む）([Unity CLI ドキュメント](https://docs.unity.com/en-us/unity-cli)).
- **Unityの公式アグリーメントスキル** ([Unity-技術・スキル](https://github.com/Unity-Technologies/skills)): `optimize-web` および `optimize-audio` はエディタ内でプレイヤーおよび音声設定を適用し、`project-auditor-fixes` はプロジェクトアудィターを実行する。エディタ側の変更にはこれらを使用し、このスキルの測定・比較ループはそれらの周りに保つこと。

## リソース

- `scripts/check_unity_build_size.py --help`：プロジェクトチェック。`--json`はツール、`--strict`は警告時に失敗する。
- `scripts/build_report.py --help`：ビルドレポートの要約；`--top`、`--json`、`--budget-mb`。
- [references/gltf-textures.md](references/gltf-textures.md): glTFast 嵌め込まれた画像、サイズテーブル、2つの修正、重い幾何学
- Unity マニュアル: [ビルドのファイルサイズを減らす](https://docs.unity.com/en-us/engine/6000.3/manual/building-and-publishing/reducing-filesize), [予約されたフォルダ名](https://docs.unity3d.com/6000.3/Documentation/Manual/SpecialFolders.html), [ビルドに追加ファイルを含める](https://docs.unity3d.com/6000.3/Documentation/Manual/StreamingAssets.html).

## 関連 Skills

- `unity-build-pipeline`：ビルドスクリプト、CI、スクリプティングバックエンド、マネージドストリッピング、Addressables設定。
- `performance-optimization`：実行時のメモリ使用量とフレーム時間。
- `create-game-assets`：インポート前に適切なサイズのテクスチャを作成。
- `steam-publish` / `itch-publish`：パッケージされたビルドをアップロード。
