<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# 3Dシーンと環境の参考 (Godot 4.7)

`godot-3d-essentials`の深さ補助。

コンテンツ: Transform3D; Camera3D; ライト; 環境とポストプロセス; マテリアル; GridMap & MeshLibrary; 焼き込み照明とプローブ。

## Transform3D

`Node3D`は`Transform3D` = `Basis` (3x3回転/スケール) + `origin` (Vector3)を持つ。

```gdscript
global_position = Vector3(1, 0, 2)
rotate_y(deg_to_rad(90))                 # rotate about local Y
rotation_degrees = Vector3(0, 45, 0)
look_at(target_global_pos, Vector3.UP)   # global-space orientation
transform = transform.translated_local(Vector3.FORWARD * 2.0)  # move along local -Z
basis = basis.orthonormalized()          # fix drift after many rotations
```

Godot 3D規約：**-Zが前方**、+Yは上、+Xは右。

## Camera3D

- `projection`: `PROJECTION_PERSPECTIVE` (視野角)または`PROJECTION_ORTHOGONAL` (サイズ)。
- `fov`, `near`, `far`, `current`, `make_current()`, `clear_current()`.
- `project_ray_origin(screen_pos)` / `project_ray_normal(screen_pos)` によるクリックからワールドへの選択 (物理レイキャストと組み合わせ)。
- `unproject_position(world_pos)` → スクリーン位置 (e.g. フロートヘルスバー)。
- フォローやオービットの場合、カメラをピボット `Node3D` に親しめ、ピボットを回転させる。

## ライト

| ノード | ロール | キープロパティ |
|------|------|-----------|
| `DirectionalLight3D` | 太陽（平行線） | `shadow_enabled`, `light_energy`, `directional_shadow_mode` |
| `OmniLight3D` | 点光源 | `omni_range`, `light_energy`, `shadow_enabled` |
| `SpotLight3D` | コンエ | `spot_range`, `spot_angle`, `shadow_enabled` |
| `AreaLight3D` (4.7+) | 矩形（スクリーン、ライトパネル） | `area_size`, `area_range`, `area_attenuation`, `area_texture` |

共通設定: `light_color`, `light_energy`, `light_indirect_energy`, シャドウバイアス設定。影を投げるライトが多すぎるとパフォーマンスに悪影響を及ぼす — 静的照明は可能な限りバケーションする。`AreaLight3D` はオミニ／スポットライトよりコストが高い：Forward+では、1つの可視エリアライトがすべてレンダリングされたオブジェクトにコストを加え、互換性レンダラーはそのシャドウを描画できない。近景や高品質ターゲット向けに使用する。

## 環境とポストプロセッシング

`WorldEnvironment.environment`(an)  `Environment`リソース:

- **背景：** `BG_CLEAR_COLOR`, `BG_COLOR`, `BG_SKY` （with a `Sky` + `ProceduralSkyMaterial`/`PanoramaSkyMaterial`).
- **アンビエント：** `ambient_light_source`（空き/色/無効）、`ambient_light_color`、`ambient_light_energy`。
- **トネマップ：** `tonemap_mode` (`TONE_MAPPER_LINEAR`, `_REINHARDT`, `_FILMIC`, `_ACES`, `_AGX`), `tonemap_exposure`, `tonemap_white`.
- **ポストプロセッシング：**`glow_enabled`(+ 開花/レベル) `ssao_enabled`, `ssil_enabled`,  `sdfgi_enabled`(リアルタイムGI) `fog_enabled`/`volumetric_fog_enabled`,  `adjustment_enabled`(明るさ/コントラスト/飽和+色補正)。

`CameraAttributes` リソース（実用的／物理的）は DOF、自動エクスポージャー、エクスポージャー制御を追加する。`Camera3D.attributes` または `WorldEnvironment` ノードの `camera_attributes` に割り当て、`Environment` リソースに割り当てない。

レンダラサポート（4.7ドキュメント、「レンダラの概要」）：

| 機能 | 互換性 | モバイル | フォワード＋ |
|---|---|---|---|
| SSAO | はい | なし | はい |
| SSIL, SSR, SDFGI, ボリュメトリックフォグ | なし | なし | はい |
| フェージ、グロー、トネマップ、調整 | はい | はい | はい |

## マテリアル

`StandardMaterial3D`(PBR) キーフィールド: `albedo_color`/`albedo_texture`, `metallic`, `roughness`, `normal_enabled`+`normal_texture`, `emission_enabled`+`emission`,  `transparency`(`TRANSPARENCY_ALPHA`/`ALPHA_SCISSOR`) `cull_mode`,  `shading_mode`( `SHADING_MODE_PER_PIXEL`/ `UNSHADED`) 応募してください  `MeshInstance3D.material_override`(すべての表面)または  `set_surface_override_material(i, mat)`(表面あたり)。  `ORMMaterial3D`閉塞性/ラフネス/金属を一つのテクスチャに詰め込む。

## GridMap & MeshLibrary

1. シーンを構築し、各子要素にメッシュ＋オプションの衝突判定を設定し、それを `MeshLibrary`（シーン > 出力として > MeshLibrary）としてエクスポートする。4.7以降では、専用の `MeshLibrary` エディタ（2D `TileSet` エディタのようなもの）が用意されており、アイテムの追加や編集が大幅に速くなる。
2. `MeshLibrary` を `GridMap.mesh_library` に割り当て、`cell_size` を設定する。
3. エディタで塗りつぶす、またはコード（下記）から実行する。方向は `GridMap.get_orthogonal_index_from_basis(basis)` から取得される。

```gdscript
func gridmap_calls(grid: GridMap, cell: Vector3i, item_id: int, orientation: int) -> void:
    grid.set_cell_item(cell, item_id, orientation)
    print(grid.get_cell_item(cell))          # -1 if empty (GridMap.INVALID_CELL_ITEM)
    print(grid.get_used_cells())
    var centre := grid.map_to_local(cell)    # cell -> local position of its centre
    print(grid.local_to_map(centre) == cell) # position -> cell
    grid.clear()
```

## 焼き込み照明とプローブ

- `LightmapGI` — 静的GIをライトマップに焼き入れる。焼き入れ済みのメッシュは`gi_mode = GI_MODE_STATIC`（デフォルト）とUV2レイヤーを必要とする；インポートされたシーンでは、インポートドックの**メッシュ > 明るさの焼き込み**を**静的ライトマップ**に設定し、再インポートを行う。
- `ReflectionProbe` — ある領域におけるローカルキューブマップの反射
- `VoxelGI` / `SDFGI` — ダイナミックGI（重い）。船品質の静的シーンには事前計算されたライトマップを使用し、動的ニーズにはリアルタイムGIを用いる
