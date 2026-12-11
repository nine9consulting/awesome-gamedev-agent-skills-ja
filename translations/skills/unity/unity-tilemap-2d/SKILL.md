<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Unity 2Dタイルマップ

作者がUnity 6.3 LTS (6000.3)で`Grid`と`Tilemap`を使用し、コライダーをマージし、実行時描画を行い、結果をマップから読み込んで確認する。

> **パッケージノート：** `Grid`, `Tilemap`, `Tile`, `TilemapCollider2D` は組み込まれている。Tile
> パレットウィンドウおよびデフォルトブラシは2Dタイルマップエディタパッケージから取得
> (`com.unity.2d.tilemap`、2Dテンプレートに含まれる) ルールタイル、アニメーションタイルおよび
> 追加ブレード（ランダム、ライン、GameObject、グループ）は**2Dタイルマップエクストラ**に存在
> (`com.unity.2d.tilemap.extras`、Unity 6.3向けの6.0.xライン)。

## 使いどころ

- タイルで2Dレベルを配置し、`Grid`に`Tilemap`の子要素を持つ、マップの衝突判定、ルールタイルによる自動タイル化、スクリプトでタイルを生成または編集する。
- シーンには`Grid`に`Tilemap`の子要素を持つ、またはタイルとパレットの`.asset`ファイルがある。

**使用しない場合：** レイアウトおよび進行調節 → `level-design`; 噪音、部屋およびダンジョン生成によるタイルデータ → `procedural-gen`; タイル上を歩くキャラクター → `unity-physics`; 3Dグリッドにはこのスキルは適用されない。もしUnityの公式`create-tile-palette-or-rule-tiles`スキルがインストールされており、エディタが接続されている場合、パレットおよびルールタイル資産の作成にそれを使用する。このスキルは実行時コードおよびコライダーを所有する。

## 作業手順

1. **パッケージにゲートを設定** `RuleTile`または`AnimatedTile`のコードを書く前に、`com.unity.2d.tilemap.extras`が`Packages/packages-lock.json`に存在していることを確認してください。追加する場合は事前に確認してください。
2. **グリッドを設定**1つ  `Grid`1つで  `Tilemap`(プラス `TilemapRenderer`) レイヤーごとに:背景、地面、前景。 ザ `Grid`セルレイアウトは、長方形、六角形、アイセオメトリック、またはIsometric Z(Y)です。 それぞれに与えてください  `TilemapRenderer`明示的なソート層と順序。
3. **タイルを作成** デザイナーはスライスされたスプライトシートをタイルパレットにドラッグします。コードから、エディタスクリプトはシート内のスプライトから`Tile`アセットを作成できます（パターン3）。
4. **固体レイヤーに衝突判定を追加** `TilemapCollider2D`、さらに`CompositeCollider2D`（`Rigidbody2D`を追加：これを`Static`に設定）、タイルマップコライダーのコンポジットオペレーションをマージに設定します。1つのマージされた形状はコストが低く、縫い目がありません。
5. **セル座標で実時間中に編集** (`Vector3Int`): `WorldToCell`, `SetTile`, `GetTile`, `SetTilesBlock`, そして`RefreshTile`は編集されたセルのみに適用されます。
6. **確認** 以下のチェックを行う。

## パターン

### 1. 実時間中に塗りつぶしとクエリを行う

```csharp
using UnityEngine;
using UnityEngine.Tilemaps;

public class TilePainter : MonoBehaviour
{
    [SerializeField] private Tilemap tilemap;
    [SerializeField] private TileBase groundTile;

    public void PaintAt(Vector3 worldPos) => tilemap.SetTile(tilemap.WorldToCell(worldPos), groundTile);

    public bool IsSolid(Vector3 worldPos) => tilemap.HasTile(tilemap.WorldToCell(worldPos));
}
```

### 2. 1回の呼び出しで領域を塗りつぶす

```csharp
// SetTilesBlock writes a whole BoundsInt at once: use it for generated rooms and floors.
public static void FillFloor(Tilemap map, TileBase tile, int width, int height)
{
    var bounds = new BoundsInt(0, 0, 0, width, height, 1);
    var tiles = new TileBase[width * height];
    for (int i = 0; i < tiles.Length; i++) tiles[i] = tile;
    map.SetTilesBlock(bounds, tiles);
}
```

`SetTile(cell, null)`がセルを削除し、`RefreshTile(cell)`がそのセルおよびルール隣接セルを再評価し、`RefreshAllTiles()`は全体のマップを再評価するため、完全な再生成時に保持する。

### 3. スライスされたシートからタイルアセットを作成（エディタコード）

このスクリプトを`Editor`フォルダに配置し、メニューから`unity command script eval --code 'TileAssets.FromSheet("Assets/Art/terrain.png", "Assets/Tiles");'`を経由して実行、またはパラメータなしのラッパーから`-executeMethod`を実行する。

```csharp
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Tilemaps;

public static class TileAssets
{
    public static void FromSheet(string sheetPath, string outFolder)
    {
        if (!AssetDatabase.IsValidFolder(outFolder))   // e.g. "Assets/Tiles"; the parent must exist
        {
            int slash = outFolder.LastIndexOf('/');
            AssetDatabase.CreateFolder(outFolder.Substring(0, slash), outFolder.Substring(slash + 1));
        }

        foreach (Sprite sprite in AssetDatabase.LoadAllAssetsAtPath(sheetPath).OfType<Sprite>())
        {
            var tile = ScriptableObject.CreateInstance<Tile>();
            tile.sprite = sprite;
            AssetDatabase.CreateAsset(tile, $"{outFolder}/{sprite.name}.asset");
        }
        AssetDatabase.SaveAssets();
    }
}
```

シートはすでにSprite（複数）としてインポートされ、スライス処理が行われている必要があります。スライスされた部分がスプライトサブアセットになります。

## 確認

- **エディタ不要：** シーン YAML がマップを保持している。`Tilemap:` ドキュメントは `m_Tiles:` (`- first: {x: 0, y: 8, z: 0}`) に描かれたセルをリストアップし、`TilemapCollider2D` に設定されたマージセットは `m_CompositeOperation: 1` を含む。これらをグリップして、レイヤーにタイルが存在し、コライダーがマージされているかを確認する。
- **Unity CLI で準備されたエディタ：**

  ```bash
  unity command script eval --code 'var t = GameObject.Find("Ground").GetComponent<UnityEngine.Tilemaps.Tilemap>(); t.CompressBounds(); return t.GetUsedTilesCount() + " tiles, bounds " + t.cellBounds;'
  unity command script eval --code 'var c = GameObject.Find("Ground").GetComponent<CompositeCollider2D>(); return "paths=" + c.pathCount;'
  ```

  1つの接続領域のマージされたレイヤーは、1タイルごとに1パスを報告すべきではなく、数多くのパスを報告すべきである。ルールタイルの場合、一時的なタイルマップに小さなブロックを描画し、角、辺、中心セルについて`GetSprite(cell)`を読み込む。
- **CLIなし：** PlayMode または EditMode テストはコードで `Grid` と `Tilemap` を構築し、`SetTilesBlock` を呼び出し、`GetUsedTilesCount()` および `GetSprite` の結果を検証する（セットアップは `unity-csharp-scripting` に記載）。
- **見た目：** プレイモードに入力してもらい、見える縫い目やソートの問題を報告してください。可能な場合はスクリーンショットを添付してください。

## 注意事項

- **`RuleTile`タイプが見つからない。** 2D Tilemap Extrasがインストールされていないか、まだ解決されていません。
- **1タイルあたり1つのコライダーを設置すると遅くなり、キャラクターが接合部に引っかかります。**マージして  `CompositeCollider2D`静的な表現で  `Rigidbody2D`複合操作=マージ。
- **「Used By Composite」チェックボックスが存在しない、または`usedByComposite`に古びた警告が表示される。** Unity 6で`Collider2D.compositeOperation`に置き換えられました；`usedByComposite = true`は`CompositeOperation.Merge`になります。
- **マージ後の小さな隙間が残ります。** タイルマップコライダー2Dのエクストラージョンファクタを上げることで、隣接する形状がコンポジットの頂点距離内に配置されます。
- **世界座標とセル座標が混同されています。** `SetTile`/`GetTile`は`Vector3Int`セルを取り、`WorldToCell`/`CellToWorld`（または`GetCellCenterWorld`でタイルの中心）で変換します。
- **タイルがスプライトの上に描かれるか、下に描かれるか予測できません。** 各 `TilemapRenderer` の ソートレイヤー と レイヤー順位 を 明示的に設定する；複数のタイルマップには 明示的な順位設定が必要である．
- **ルールやアニメーションされたタイルはスクリプトの編集後に更新されません。** 編集されたセルを `RefreshTile` でリフレッシュする；大きなマップ上で `RefreshAllTiles()` を実行すると スタルする．
- **`cellBounds`は塗りつぶし領域よりも大きい.** Boundsはタイルが削除された際に縮小せず、`CompressBounds()`を呼び出すまで変化しません。
- **塗りつぶしが誤ったレイヤーに適用されます。** タイルパレットは 自分のアクティブなタイルマップに描画する；ドロップダウンを確認するか、コードでタイルマップの参照を明示的に設定する．

## 関連 Skills

- `level-design`: ブロックアウト、進行調節およびレイアウト練習.
- `procedural-gen`: `SetTilesBlock`に渡されるタイルデータの生成.
- `unity-physics`: `Rigidbody2D`の移動およびマージされたコライダーに対する2Dクエリ.
- `platformer`, `roguelike`, `puzzle`: 移動と生成を組み合わせたジャンル.

## バージョンに関する注意

最終確認日: 2026-11-30、Unity 6000.3.29f1 に対して。

- 2D Tilemap Extras 6.0.3 (2026-08-12) は 6.0.x ラインの最新リリースであり、Unity 6000.3 をターゲットとしている。4.1.x は 6000.0 を、9.0.x は 6000.6 を、10.0.x は 6000.7 をターゲットとしている。ソース: Unity パッケージレジストリ、https://packages.unity.com/com.unity.2d.tilemap.extras. パッケージマニュアル:
  https://docs.unity3d.com/Packages/com.unity.2d.tilemap.extras@6.0/manual/index.html
- `Collider2D.CompositeOperation` (`Merge = 1`), `usedByComposite` の非推奨、`Tilemap.GetUsedTilesCount`, `CompressBounds`, `GetSprite`, `CompositeCollider2D.pathCount` はタグ 6000.3.29f1 (`Modules/Physics2D/`, `Modules/Tilemap/`) の Unity C# リファレンスソースで確認された。
- マニュアル: https://docs.unity.com/en-us/engine/6000.3/manual/unity2d/tilemaps/reference/tilemap
- `script eval` は `com.unity.pipeline` コマンドであり、1.0.1 と比較された
  https://docs.unity3d.com/Packages/com.unity.pipeline@1.0/manual/index.html
