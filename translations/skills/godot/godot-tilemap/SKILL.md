<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot TileMap (4.7 TileMapLayer)

`TileMapLayer` と `TileSet` を使用してタイルレベルを作者が作成し、各タイルの衝突判定とデータを付加し、地形との自動タイル化を実現し、実時間でセルを編集できる。**Godot 4.7** にターゲットを設定し、`TileMapLayer` が廃止された `TileMap` ノードに置き換わっている（バージョンノートを参照）。

## 使いどころ

- 2Dレベルをタイルグリッド上で構成し、`TileSet`（衝突判定、ナビゲーション、カスタムデータ、地形）を設定するか、コードからタイルを読み書きする場合。
- `TileMap`ノード（1ノード、複数レイヤー）を`TileMapLayer`ノードに移行する場合。

***否定* を使用する場合：** プレイヤーをタイル間で移動させる → `godot-2d-movement`；一般的なボディやレイキャスト → `godot-physics`；生成アルゴリズム → `procedural-gen`；デザイン練習 → `level-design`；3Dグリッド → `godot-3d-essentials` (GridMap）。

## コアワークフロー

1. **1つの`TileMapLayer`ごとに1レイヤー**(背景、壁、手前)、グループ化して `Node2D`. すべてのレイヤーは1つを共有します  `TileSet`外部として保存されます `.tres`.
2. **TileSetを構築する。**ザ  TileSetエディタはクリック制なので、エディタを運転できない場合は、  `.tres`ヘッドレスツールスクリプト(パターン1)を使って、そのスクリプトをレポに保存してください。 それ以外の場合は、ユーザーにエディタの変更を依頼し、ソースID、atlas座標、レイヤー名を報告してください。
3. **TileSetにデータレイヤーを追加する。**: 物理レイヤー（衝突多角形およびその衝突レイヤー/マスクビット）, ナビゲーションレイヤー, 透過, およびタイプごとのカスタムデータレイヤー (`damage: int`, `is_ladder: bool`).
4. **コードからタイルを配置** と `set_cell`, `set_cells_terrain_connect`, `set_cells_terrain_path`。`.tscn` のセルはエンコードされた `tile_map_data` バイト配列なので、手動で編集しないでください。生成スクリプトを作成するか、ユーザーにエディタで塗りつぶすように指示する。
5. **レイヤごとの衝突判定／ナビゲーション** はデフォルトで有効（`collision_enabled` / `navigation_enabled` = `true` それぞれの `TileMapLayer`）; 装飾レイヤーで衝突やナビゲーションを必要としない場合は無効にする。
6. **終了前に確認する必要があります**
   - `godot-nodes-scenes`スキルの`scripts/check_godot_project.py <project-dir>`を実行して、テクスチャやスクリプトパスが破損しているTileSet`.tres`をキャッチする。
   - パターン4でタイルがヘッドレステストで正しく動作することを確認する：新規チェックアウトの状態でまず`godot --headless --path . --import`を実行し、タイルテクスチャがインポートされるようにし、次に`godot --headless --path . --script res://tests/test_tiles.gd`を実行し、終了コードを確認する。Godotバイナリ（`godot`、`godot4`、または`$GODOT_BIN`）がない場合、ユーザーにそれを実行して出力結果を貼り付けてもらう。視覚的な確認のために、ユーザーに`godot --path . --debug-collisions`を実行させ、壁が形状を表示しているかどうかを報告してもらう。

## パターン

### 1. コード内でTileSet `.tres`を生成する

```gdscript
# res://tools/make_tileset.gd
# Run: godot --headless --path . --script res://tools/make_tileset.gd
extends SceneTree

func _initialize() -> void:
    var tile_set := TileSet.new()
    tile_set.tile_size = Vector2i(16, 16)
    tile_set.add_physics_layer()
    tile_set.set_physics_layer_collision_layer(0, 1 << 1)   # bit 2 ("walls")
    tile_set.add_custom_data_layer()
    tile_set.set_custom_data_layer_name(0, "damage")
    tile_set.set_custom_data_layer_type(0, TYPE_INT)

    var atlas := TileSetAtlasSource.new()
    atlas.texture = load("res://art/tiles.png")
    atlas.texture_region_size = Vector2i(16, 16)
    tile_set.add_source(atlas, 0)                  # add before creating tiles
    atlas.create_tile(Vector2i(2, 1))              # column 2, row 1 of the texture
    var wall := atlas.get_tile_data(Vector2i(2, 1), 0)
    wall.add_collision_polygon(0)
    wall.set_collision_polygon_points(0, 0, PackedVector2Array([
        Vector2(-8, -8), Vector2(8, -8), Vector2(8, 8), Vector2(-8, 8)]))  # cell-centred
    wall.set_custom_data("damage", 0)

    var err := ResourceSaver.save(tile_set, "res://tiles/world_tileset.tres")
    print("saved tileset: ", error_string(err))
    quit(0 if err == OK else 1)
```

TileSetに`create_tile`を追加することで、タイルデータがTileSetの物理性およびカスタムデータレイヤーを知ることができる。ポリゴンのポイントはセルセンターに対して相対的に指定される。

### 2. マウス位置からセルに変換し、カスタムデータを読み取る

```gdscript
extends TileMapLayer

func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventMouseButton and event.pressed:
        # event.position is in viewport pixels and ignores Camera2D scroll/zoom.
        var local_event := make_input_local(event) as InputEventMouseButton
        var cell := local_to_map(local_event.position)
        var data := get_cell_tile_data(cell)       # TileData or null
        if data:
            var dmg: int = data.get_custom_data("damage")
            print("Cell %s deals %d damage" % [cell, dmg])
```

### 3. 実行時における配置、削除および自動タイル処理

```gdscript
func place_wall(cell: Vector2i) -> void:
    set_cell(cell, 0, Vector2i(2, 1))     # source 0, atlas tile at column 2, row 1

func dig(cell: Vector2i) -> void:
    erase_cell(cell)                      # same as set_cell(cell, -1)

func fill_with_grass(cells: Array[Vector2i]) -> void:
    set_cells_terrain_connect(cells, 0, 0, true)   # terrain set 0, terrain 0
```

### 4. ヘッドレステスト：配置された壁が衝突判定およびデータを持つ

```gdscript
# res://tests/test_tiles.gd
extends SceneTree

func _initialize() -> void:
    var layer := TileMapLayer.new()
    layer.tile_set = load("res://tiles/world_tileset.tres")
    root.add_child(layer)
    layer.set_cell(Vector2i(0, 0), 0, Vector2i(2, 1))
    var data := layer.get_cell_tile_data(Vector2i(0, 0))
    var failed := 0
    if data == null:
        failed += 1
        push_error("wall tile missing: wrong source id or atlas coords?")
    elif data.get_collision_polygons_count(0) == 0:
        failed += 1
        push_error("wall tile has no collision polygon on physics layer 0")
    print("Results: %d failed" % failed)
    quit(1 if failed > 0 else 0)
```

## 注意事項

- **`TileMap`ノードは4.3以降で廃止されています。** 1つのレイヤーごとに1つの`TileMapLayer`を使用する。古い呼び出しで先頭に`layer`引数が指定されたもの（`set_cell(layer, ...)`）は、`TileMapLayer` に適用されない。
- **`local_to_map`はレイヤーローカル座標を必要とします。** を `to_local(...)` で世界座標に変換する。マウスイベントの `position` はビューのピクセル単位なので、`Camera2D` がスクロールまたはズームされたら即座に破綻する；`make_input_local(event)` または `get_local_mouse_position()` を使う。
- **`get_cell_tile_data`は`null`を返します** はセルが空またはアタスソースでない場合に使用；`get_custom_data` 以前に確認する。
- **カスタムデータは型と名前で指定されている** で存在しないレイヤー名を読み取るとエラーが発生する; まず TileSet にレイヤーを定義する。
- **"タイルを作成できません。タイルがテクスチャの範囲外です..."** → アタラスにテクスチャがまだ存在しない、または座標がアタラスの範囲外にある、または既にその領域にタイルが配置されている。`texture` および `texture_region_size` を `create_tile` 以前に設定してください。
- **地形はすべての組み合わせが定義されている必要があります。** `set_cells_terrain_connect` が TileSet の視界部分が不完全な場合、不正またはプレースホルダーのタイルが配置される。
- **実行時編集はバッチ処理されます** をフレームの終わりまで待つ。更新された内部状態を即座に読み取る必要がある場合のみ `update_internals()` を呼び出してください（ループ内ではコストが高くなる）。
- **衝突判定が動作していませんか？** がレイヤー上で `collision_enabled` を確認し、タイルが物理レイヤーにポリゴンを持っていること、および物理レイヤーのビットがボディのマスクと一致していることを確認してください。

## 参考資料

- `references/tileset-and-terrains.md`が必要な場合、アタスとシーンコレクションのソース、各タイルデータレイヤーのタイプ、地形セットモードおよび塗装、座標補助関数、Yソート、実行時のタイルデータオーバーライド、またはTileMapからTileMapLayerへの移行手順を読み取る。

## 関連 Skills

- `godot-2d-movement`でこれらのタイル上を歩くキャラクターを設定する。
- `godot-physics`で、これらのタイルが参加する衝突レイヤー／マスクを設定する。
- `procedural-gen`でセルレイアウトを生成する。
- `create-game-assets` を使用してタイルシートを描画する。
- `level-design` / `roguelike` を使用してデザイン練習やグリッドベースのジャンルに適用する。

## バージョンに関する注意

2026-11-03 まで確認済み。Godot 4.7.2-stable（2026-08-18 にリリース）に対応。

- 4.3以降、`TileMap` は `TileMapLayer` に置き換えられている。
- `TileMapLayer.tile_map_data` はシーン内で `PackedByteArray` として保存されている。

出典: [TileMapLayer @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/doc/classes/TileMapLayer.xml), [TileSet @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/doc/classes/TileSet.xml), [TileSetAtlasSource @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/doc/classes/TileSetAtlasSource.xml), [tile_map_layer.cpp @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/scene/2d/tile_map_layer.cpp), [TileMapsを使用する](https://docs.godotengine.org/en/stable/tutorials/2d/using_tilemaps.html).
