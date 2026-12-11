<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# glTFテクスチャがUnityビルド（glTFast）で使用される

`scripts/check_unity_build_size.py`が`gltf-embedded-texture`、`gltf-embedded-images`、または`gltf-heavy-geometry`を報告するとき、またはビルドレポートに`.glb`/`.gltf`ファイルがトップに近い場合に読む。**glTFast 6.20.0** (`com.unity.cloud.gltfast`) に対して**Unity 6000.5.10f1**および**glTFトランスフォーム CLI 4.5.1**で確認済み。この動作はパッケージから来ているため、最初に`Packages/packages-lock.json`のバージョンを確認する。

内容：埋め込み画像が大きい理由 · 修正A（モデル内に縮小） · 修正B（画像を外に移動） · 重いジオメトリ

## 埋め込み画像が大きい理由

glTFastが`.glb`/`.gltf`を`ScriptedImporter`としてインポートする。各画像がどのように到達するかが、最終的にどのように配布されるかを決定する

| モデル内の画像 | glTFast 6.20がエディタでそれを読み込む方法 | どのような船か |
|--------------------|------------------------------------------|------------|
| ファイル内部（`bufferView` が `.glb` に、または `data:` URI として） | `Texture2D.LoadImage` でデコードされ、モデルとしてサブアセットとして追加 | 圧縮解除：PNG は 32 ビット RGBA に、JPEG は RGB24 に変換され、マップ（インポート時のデフォルト）が生成 |
| `.gltf` がすでに `Assets/` に存在する場合の、その隣接ファイル（`"uri": "wood.png"`） | `AssetDatabase.LoadAssetAtPath<Texture2D>` がそのファイル上での動作 | テクスチャインポートの設定がどう言っているか：デフォルトで圧縮されています |

パッケージ内のソース：`Runtime/Scripts/ImageConversionImageLoader.cs`（`LoadImage` 呼び出し）、`Editor/Scripts/EditorDownloadProvider.cs`（外部画像はアセットデータベースから取得）、`Editor/Scripts/GltfImporter.cs`（アセットパスがないテクスチャのみサブアセットとなり、マップはデフォルトで有効）。インポート時に埋め込み画像の圧縮や最大サイズ設定はなし。

Windows Standalone での 512×512 JPEG で測定：`.glb` に埋め込まれた場合 `RGB24`、`.gltf` に移動した場合 `DXT1`。マップが追加され、圧縮されていないテクスチャは `width × height × bytes-per-pixel × 4/3` となる。

| エッジ | RGB24 (JPEG) | RGBA32 (PNG) |
|------|--------------|--------------|
| 512 | 1.0 MB | 1.3 MB |
| 1024 | 4.0 MB | 5.3 MB |
| 2048 | 16.0 MB | 21.3 MB |
| 4096 | 64.0 MB | 85.3 MB |
| 8192 | 256.0 MB | 341.3 MB |

（MB は 1024² バイト）3 つの 8K マップを持つモデルは、他の処理前でほぼ 1 GB となる。

## Aの修正：モデル内の画像を小さくする（最小の変更）

[glTF Transform](https://gltf-transform.dev/cli) の `resize` は PNG および JPEG テクスチャを縮小し、アスペクト比を維持し、拡大は一切行わない。まずコミットまたはバックアップが必要：同じ入力と出力パスでモデルを上書き。Node.js が必要。

```bash
# One model, every texture at most 1024 px on its longest edge
npx @gltf-transform/cli@4 resize model.glb model.glb --width 1024 --height 1024
```

プロジェクト内のすべての `.glb`（プロジェクトルートから、bash；PowerShell ループで `Get-ChildItem Assets -Recurse -Filter *.glb` を繰り返す）

```bash
find Assets -iname '*.glb' -not -path 'Assets/StreamingAssets/*' -print0 |
  while IFS= read -r -d '' f; do
    npx @gltf-transform/cli@4 resize "$f" "$f" --width 1024 --height 1024
  done
```

テクスチャはまだ圧縮されていない状態で配布されますので、テーブルからエッジを選んでください。Unityはエディタがフォーカスされた際にもしくはバッチモードの開始時にモデルを再インポートします。

- `resize --pattern`は名前またはURIのみで画像を一致させます。エクスポートされた`.glb`ファイルに埋め込まれた画像は、どちらにも一致せず、その結果何も一致せず、エラーも報告されません。チェックを再実行してください。
- **A `.gltf` 入力はFix Bに変更される。**いつ  `resize`書くこと `.gltf`すべての画像を書き込み、  `data:`URI は、テクスチャスロットにちなんで名付けられた、その横の別のファイルとして含まれています。`baseColor_1.png`, `normal_1.png`,...)、およびそれらの名前を持つファイルを上書きします。 2つ  `.gltf`1つのフォルダー内のファイルは、最後のモデルである同じ画像を指差すことになる。 それぞれを動かしてください  `.gltf`それを使って  `.meta`まず自分のフォルダーに入り(チェッカーがパスを出力)、次に次のフォルダーに移動します。  sRGB修正Bのステップ。 ただのA  `.glb`修正後、画像を埋め込みにしてください。

## Bの修正：画像を外に移動させ、テクスチャインポートがそれらを圧縮する

`gltf-transform copy`はバッファと画像を別ファイルとして`.gltf`に書き出します。上記の命名理由のために、それらを別々のフォルダに配置してください。

```bash
npx @gltf-transform/cli@4 copy model.glb Assets/Models/Model/model.gltf
```

`.gltf`が新しいGUIDを取得したため、すべてのプレファブまたはシーン参照に`.glb`を再設定する必要があります。新しいモデルがすべてのシーンで正常に動作するまで、古い`.glb`とその`.meta`を削除しないでください。

各画像は、Unity のデフォルトインポート設定を持つテクスチャ資産として、それぞれ独立したファイルとして存在する：圧縮、最大サイズ2048、および **sRGB (カラーテクスチャ) ON**。この色設定はデータテクスチャには誤りである。glTFast は、これらを sRGB（`GltfImport.cs`、テクスチャガンマパス）として扱うのみである。

- `baseColorTexture`, `emissiveTexture`;
- with `KHR_materials_pbrSpecularGlossiness`: `diffuseTexture` および `specularGlossinessTexture`.

モデルが使用するすべてのテクスチャのうち、他のすべてのテクスチャに **sRGB (カラーテクスチャ) OFF** をオンにする：法線、金属-粗さ、遮蔽、および拡張のデータマップ。プローブでは、法線マップが `Default` で sRGB がオンの状態で到着し、線形カラースペースプロジェクトでは誤った陰影を生成した。glTFast は埋め込みバージョンを単純な線形テクスチャとしてサンプリングするため、テクスチャタイプ `Default` で sRGB をオフにすることで、埋め込みインポート時の設定と一致する。同じシーンと照明の下で、モデルと埋め込み元のオリジナルを比較し、`.glb` を削除する。

Bの修正は実際のブロック圧縮を提供し（同じ解像度でAと比べて何倍も小さくできる）、プラットフォームごとのオーバーライドを可能にするが、ファイル数が増加し、カラーリングステップが発生する

## 重いジオメトリ

`gltf-heavy-geometry`はモデルのバッファが画像よりも多いことを意味する。glTFastはそのデータをUnityサイズのメッシュに変換し、モデルインポートの**メッシュ圧縮**は適用されない。なぜならglTFastはモデルインポートではないためである。元データを減らす。`weld`から始めるべきである。なぜなら、分割頂点が簡約器を早期に停止させ、`--error`（デフォルトの0.0001はしばしば目標比に達しない）を緩和するためである。

```bash
npx @gltf-transform/cli@4 weld model.glb model.glb
npx @gltf-transform/cli@4 simplify model.glb model.glb --ratio 0.5 --error 0.001
```

シーン内のシルエットを確認し、元の画像をバージョン管理に保持する
