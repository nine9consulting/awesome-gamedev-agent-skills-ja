<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot 3Dエッセンシャルズ(4.x)

実行中のゲームで表示されるべき3Dシーンを構築する：現在のカメラ、実際のライト、環境、マテリアル、およびGridMapのブロッキング。ターゲットは**Godot 4.7**；まず`config/features`および`rendering/renderer/rendering_method`を`project.godot`で確認すること。Forward+、Mobileおよび互換モードは描画内容が異なるため

## 作業手順

1. **レンダラーを確認する** (`rendering/renderer/rendering_method`: `forward_plus`, `mobile` または `gl_compatibility`）。モバイルおよび互換性（ウェブ、低性能端末）では SDFGI, SSIL, スクリーンスペース反射、ボリュメトリックフォグが存在せず、モバイルでは SSAO も存在しないため、それらのターゲットには外観を構築しない。リファレンスにはレンダラーテーブルが含まれる。
2. **1つの現在の`Camera3D`がビューポートごとに設定されている** 指定したいノードに `current = true` を設定する。Godot の慣習は -Z 方向が前、+Y が上。
3. **シーン自体で照明を適用する** エディタのビューのプレビュー太陽とプレビュー環境（ツールバーの切り替え）は、実行時には存在しない。メインシーンに `DirectionalLight3D` と `WorldEnvironment` を追加するか、`rendering/environment/defaults/default_environment` を設定する。
4. **`Environment`を設定する** 背景（空または色）、アンビエント光源、トーンマッパー、その後のエフェクト。光エネルギーまたはグロウを調整する前に、トーンマッパーを選びなさい。
5. **マテリアル：** `StandardMaterial3D` が `MeshInstance3D.material_override`（すべての表面）または `set_surface_override_material(i, mat)` に適用される；`ShaderMaterial` でカスタム外観を設定する。
6. **`GridMap`でブロックする** および `MeshLibrary`。
7. **フィニッシュ前に確認する**（パスはこのスキルフォルダに対して相対的）：
   - `godot-nodes-scenes`がインストールされている場合、`python3 ../godot-nodes-scenes/scripts/check_godot_project.py <project>`を実行し、すべての`ERROR`を修正する
   - `godot --headless --path <project> --script <this skill>/assets/check_3d_scene.gd -- res://level.tscn`を実行（シーン引数がない場合はメインシーン）．GPUは不要であり、現在のカメラが存在しない、メッシュに照明が適用されていない、空の背景に`Sky`が存在しない、またはカメラの`cull_mask`によってメッシュが非表示、カメラの後方、または`far`を越えていない場合、終了コード1を返す
   - GPUがなければ、Movie Makerでソフトウェアレンダリングを行う：`xvfb-run -a godot --path <project> --rendering-driver opengl3 --write-movie shots/f.png --quit-after 3 res://level.tscn`は`shots/f00000000.png`から上まで記録され、開いて確認できる。これは互換性レンダラーを使用するため、Forward+の見た目を判断するにはユーザーにスクリーンショットを求める必要がある。

## パターン

### 1. コードから太陽と環境照明

```gdscript
func _ready() -> void:
    var sun := DirectionalLight3D.new()
    sun.rotation_degrees = Vector3(-50, -30, 0)   # pointing down: -X tilt
    sun.shadow_enabled = true
    add_child(sun)

    var env := Environment.new()
    env.background_mode = Environment.BG_SKY
    env.sky = Sky.new()
    env.sky.sky_material = ProceduralSkyMaterial.new()
    env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
    env.tonemap_mode = Environment.TONE_MAPPER_AGX
    var world_env := WorldEnvironment.new()
    world_env.environment = env
    add_child(world_env)
```

たった1つだけ  `WorldEnvironment`世界ごとに適用されます。最初のものは制御を維持し、後の1つはランタイムメッセージなしで無視されます(エディタはノード警告を表示します)。

### 2. コードからマテリアルを適用

```gdscript
func tint(mesh: MeshInstance3D, color: Color) -> void:
    var mat := StandardMaterial3D.new()
    mat.albedo_color = color
    mat.roughness = 0.6
    mesh.material_override = mat   # wins over surface and mesh materials
```

### 3. コードからGridMapを埋める

```gdscript
@onready var grid: GridMap = $GridMap   # mesh_library and cell_size set on the node

func build_floor(width: int, depth: int, item_id: int) -> void:
    for x in width:
        for z in depth:
            grid.set_cell_item(Vector3i(x, 0, z), item_id)   # -1 clears a cell
```

## 注意事項

- **エディタではよく見えるが、ゲームでは暗いまたは平面的な色に見える** → エディタプレビューの太陽光と環境光が照明を行っている。シーンにライトと `WorldEnvironment` を追加する。
- **メッシュが黒い** → 何も照明が行われていない。`Environment` がなければ、Forward+ および Mobile は `rendering/environment/defaults/default_clear_color` からフラットアンビエントを追加するが、Compatibility はまったく追加しないため、デスクトップでは薄い灰色、ウェブでは黒い状態になる。アンビエント `Disabled` または黒色の背景を持つ `Environment` でも同じ結果になる。
- **単色の灰色の画面** → カメラが存在しないため、明るさの色だけが見える；またはカメラがメッシュ内に配置されており、その背面がカリングされている。
- **誤ったカメラがレンダリングされている** → インスタンス化されたサブシーンに存在するカメラも `current = true` を持つ。1つのカメラに `current` を保持する、またはシーンがロードされた後に `make_current()` を呼び出す。
- **メッシュが欠落している** → `layers` の範囲がカメラの `cull_mask` と重複していない、またはカメラが `far` を越えている、またはインポートされたメッシュの法線が反転している（`cull_mode = CULL_DISABLED` でテストする）。
- **`look_at()`エラーが発生し、何もしない**→ ターゲットはノードの位置に等しく、上のベクトルは視界方向と平行である(まっすぐ下を向き) `Vector3.UP`)、またはノードはまだツリー内にありません。  `look_at_from_position()`前に `add_child()`.
- **ローカルとグローバルの混同** → `position`／`rotation` は親相対、`look_at()` および `global_position` はワールドスペース。
- **非一様スケールが衝突判定や照明を歪ませる** → メッシュリソースをスケーリングするか、ボディに一貫したスケーリングを使用する。
- **明るさが薄れたり、ハイライトが過大に表示される** → トーンマッパーは `Linear`（トーンマッピングなし）またはグロウしきい値が低い；AgX または Filmic に切り替え、`glow_intensity` を下げること。
- **GridMapで何も配置されない**→ いいえ  `MeshLibrary`割り当てられた、または項目IDがその中にありません。

## 参考資料

- `references/scene-and-environment.md`を読むことで、Transform3Dの数学、カメラ投影およびピッキング、ライトテーブル（含むAreaLight3Dコスト）、すべての環境オプション、マテリアルフィールド、`MeshLibrary`の構築、および事前計算またはリアルタイムGIについて理解できる。
- `assets/check_3d_scene.gd`はステップ7で使用されるヘッドレスチェックである。

## 関連 Skills

- `camera-systems`：オービット、フォロー、および第一人称カメラの体験。
- `godot-physics`：3Dボディ、CharacterBody3D、エリアおよびレイキャスト。
- `godot-shaders`：空間シェーダー。
- `godot-animation`: 3Dキャラクターや他の3Dオブジェクトの描画に使用されるためのAnimationTree
- `performance-optimization`: レンダリング呼び出し、ライト、LOD、フレーム予算
- `fps-shooter`: これらの要素を組み合わせた完全な3Dゲーム

## バージョンに関する注意

最終確認日: 2026-11-30。Godot 4.7.2バージョンのクラスリファレンス、レンダラーソース、4.7.2のヘッドレス環境およびMovie Makerの実行結果と照合

- Godot 4.7.2（2026年8月）が現在の安定版であり、4.8はリリース候補（RC1、2026年11月27日）。
- `AreaLight3D`および専用のMeshLibraryエディタが4.7で新たに導入された
- AgXトーンマッパーは4.4から存在している
- 環境なしアンビエント：Forward+/Mobileはデフォルトのクリアカラー（`render_scene_data_rd.cpp`）にフォールバック；互換モードはフォールバックを提供しない（`rasterizer_scene_gles3.cpp`）
- 出典: [Godotのリリース](https://github.com/godotengine/godot/releases), [Godot 4.7リリースページ](https://godotengine.org/releases/4.7), [環境とポストプロセス](https://docs.godotengine.org/en/stable/tutorials/3d/environment_and_post_processing.html), [render_scene_data_rd.cpp @ 4. 7. 2](https://github.com/godotengine/godot/blob/4.7.2-stable/servers/rendering/renderer_rd/storage_rd/render_scene_data_rd.cpp), [rasterizer_scene_gles3.cpp @ 4. 7. 2](https://github.com/godotengine/godot/blob/4.7.2-stable/drivers/gles3/rasterizer_scene_gles3.cpp).
