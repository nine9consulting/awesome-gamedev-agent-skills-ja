<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# TileSet と地形が参照する (Godot 4.7)

`godot-tilemap`の深さ補助。

## TileSet ソース

`TileSet`は1つ以上の**ソース**を保持し、それぞれに整数`source_id`を持つ：

- **アタスソース**（`TileSetAtlasSource`）— 1つのテクスチャをタイルのグリッドに切り分けたもの。最も一般的。タイルは`atlas_coords: Vector2i`（列、行）でアドレス化される。
- **シーンコレクションソース**（`TileSetScenesCollectionSource`）— シーン全体をタイルとして配置する（e.g。粒子エミッタが含まれるタイル）。`atlas_coords`は常に`Vector2i(0,0)`であり、`alternative_tile`がシーンを選択する。

コード内で `set_cell(coords, source_id, atlas_coords, alternative_tile)` はタイルを完全に識別する。`alternative_tile` は定義したフリップ／ローテーションまたは代替タイルを選択する。

## タイルごとのデータレイヤ

TileSet エディタで設定され、各レイヤーは描画されたすべてのタイルに適用される：

- **物理レイヤ** — タイルごとの衝突多角形。TileSetはレイヤーインデックスと衝突レイヤー/マスクを定義し、`TileMapLayer.collision_enabled`はノードレベルでそれらを切り替える。
- **ナビゲーションレイヤ** — パスファインディング用のナビゲーション多角形。ドキュメントでは、組み込みのタイルナビゲーションには制限があると警告しており、大きなマップには`NavigationRegion2D`を事前に作成することを検討する。
- **遮蔽レイヤ** — 1タイルあたりのライト遮断多角形
- **カスタムデータレイヤ** — 名前と型を持つ値 (`String`, `int`, `bool`, `Vector2`, ...)。`tile_data.get_custom_data("name")`で読み取る。ゲームプレイメタデータに最適 (`is_ladder`, `friction`, `damage`, `is_spawn`)

## 地形（自動タイル）

1. TileSet で、**テラインセット**（マッチモード：角と辺、角のみ、辺のみ）を設定する：
2. そのセットに1つまたは複数の **地形** を追加する：
3. 地形 **ペアリングビット** を各タイルのエッジ／コーナーに塗布し、Godot がタイルの接続を認識できるようにする：
4. TileMap パネルの**地形**タブで、**接続**（レイヤー上の隣接ノードに自動接続）または**パス**（現在のストロークにのみ接続）で塗布する：

コードから：

```gdscript
set_cells_terrain_connect(cells, terrain_set, terrain, ignore_empty_terrains)
set_cells_terrain_path(path_cells, terrain_set, terrain, ignore_empty_terrains)
```

どちらも TileSet に必要なビット組み合わせがすべて定義されている必要がある。組み合わせが欠落するとプレースホルダーまたは異常なタイルが生成される。

## 座標変換

```gdscript
local_to_map(local_pos: Vector2) -> Vector2i   # pixel (local) -> cell
map_to_local(cell: Vector2i)     -> Vector2     # cell -> centered local pixel pos
get_neighbor_cell(cell, TileSet.CELL_NEIGHBOR_RIGHT_SIDE)
get_surrounding_cells(cell)                     # all edge neighbors
```

グローバル座標では `to_local()` / `to_global()` (Node2D メソッド) でラップする。

## Yソート（上から下の深さ）

`TileMapLayer` に `CanvasItem.y_sort_enabled` を有効にし、各タイルの `y_sort_origin`（およびレイヤーの `y_sort_origin`）を設定することで、高さの異なるタイルやキャラクターが正しく重なり合うようにする。Yソートされたレイヤーではレンダリングクォーターロジックが無効化され、タイルはYでグループ化される。

## ランタイムタイルデータオーバーライド

共有 TileSet を編集せずにランタイムでタイルデータを変更するには、`TileMapLayer` サブクラス上でオーバーライドを行う：

```gdscript
extends TileMapLayer

func _use_tile_data_runtime_update(coords: Vector2i) -> bool:
    return get_cell_atlas_coords(coords) == Vector2i(3, 0)   # only these tiles

func _tile_data_runtime_update(coords: Vector2i, tile_data: TileData) -> void:
    # Duplicate sub-resources before editing — they are shared with the TileSet!
    tile_data.modulate = Color(1, 0.6, 0.6)
```

`_use_tile_data_runtime_update` の結果が変化する場合に `notify_runtime_tile_data_update()` を呼び出す。これらの更新は計算コストが高いので、変更が必要なタイルを極力限定する。

## TileMapノードから移行

廃止された`TileMap`ノードがN層の場合、N個の`TileMapLayer`ノードに分割されます。該当ノードを選択し、TileMapの下部パネルを開き、その右上隅にあるツールボックスアイコンをクリックして、「TileMapレイヤーを個別TileMapLayerノードに抽出」を選択します。抽出後、スクリプトを更新してください：セル呼び出しの先頭に`layer`引数を削除し、特定の`TileMapLayer`ノードをターゲットにします。
