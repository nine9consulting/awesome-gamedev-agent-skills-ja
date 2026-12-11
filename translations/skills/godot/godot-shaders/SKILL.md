<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot シェーダー（4.x）

Godot シェーディング言語で`.gdshader`ファイルを書く、マテリアルに接続し、コンパイルが成功することを確認する。対象は**Godot 4.7**（バージョンノートを参照）。溶解、アウトライン、トーンランプなどの効果の技術は`shader-programming`に存在する。このスキルはGodotの文法、ビルトイン関数、パイプラインをカバーする。

## 使いどころ

- `.gdshader`コードの書き出しまたは移植、`SHADER ERROR`の修正、`ShaderMaterial`の接続、レンダーモードの選択、またはコードからユニフォームの設定

***否定*を使う場合：** クロスエンジンシェーディング技術 → `shader-programming`；`StandardMaterial3D`、ライトおよび環境 → `godot-3d-essentials`。`GPUParticles`ノードプロパティ（`particles`シェーダーとは異なり）はこのスキルの範囲外。

## コアワークフロー

1. **シェーダーのタイプを選択** 1行目：`shader_type canvas_item;` はすべての `CanvasItem`（Sprite2D、TextureRect、Control）に対して、`shader_type spatial;` は3Dメッシュに対して。`particles`、`sky`、`fog`、`texture_blit`（4.7以降、`DrawableTexture2D` で存在）も存在する。
2. **出力タイプが期待する形式で記述する：** `COLOR` に `canvas_item`; `ALBEDO`, `EMISSION`, `ROUGHNESS`, `METALLIC` は `spatial` に属する。`vertex()` が幾何学的データを移動し、`light()` は照明を置き換える。
3. **`uniform`としてチューニブルを公開** にヒント（`source_color` は色、`hint_range` はスライダー）を設定することで、インスペクタに表示され、色管理が行われます。
4. **マテリアルを接続する。** `.tscn` においては、これはテキストなので、Inspector のクリックは不要：

   ```ini
   [ext_resource type="Shader" path="res://fx/scroll.gdshader" id="1_fx"]

   [sub_resource type="ShaderMaterial" id="ShaderMaterial_fx"]
   shader = ExtResource("1_fx")
   shader_parameter/scroll_speed = 0.5

   [node name="Water" type="Sprite2D" parent="."]
   material = SubResource("ShaderMaterial_fx")
   ```

   コードから: `material.set_shader_parameter("scroll_speed", 0.5)`
5. **終了前に確認する必要があります**
   - パターン4でヘッドレスですべてのシェーダーをコンパイルし、ログをgrepする

     ```bash
     godot --headless --path . --script res://tests/compile_shaders.gd > shaders.log 2>&1
     grep -nE "SHADER ERROR|Shader compilation failed" shaders.log   # no output = pass
     ```

     ヘッドレスはダミーレンダラーを使用しており、そのレンダラーはGodotのシェーダーコンパイラを実行するため、構文エラー、未定義のビルトイン、出力変数の誤り、またはヒントの不適切さなどが表示されます。ただし、GPUドライバーは実行されませんので、ユーザーにプロジェクトのレンダラー（フォワード＋、モバイル、または互換性）でシーンを開いてもらい、表示結果や出力パネルのエラーを報告してもらいます
   - `.tscn`にマテリアルを接続した場合は、`godot-nodes-scenes`スキルの`scripts/check_godot_project.py <project-dir>`を実行して、`ext_resource`パスが正しく設定されているかを確認してください
   - Godotバイナリ（`godot`、`godot4`、`$GODOT_BIN`）がない場合、ユーザーに上記のコマンドを実行して`shaders.log`を貼ってください

## パターン

### 1. canvas_item: タイントとスクロールUV

```glsl
shader_type canvas_item;

uniform vec4 tint : source_color = vec4(1.0);
uniform float scroll_speed : hint_range(0.0, 2.0) = 0.3;

void fragment() {
    vec2 uv = UV + vec2(TIME * scroll_speed, 0.0);
    COLOR = texture(TEXTURE, uv) * tint;          // TEXTURE = the node's own texture
}
```

ノードのテクスチャが繰り返し設定されている必要があり、スクロールが巻き戻るようになります：`texture_repeat`をCanvasItemに設定するか、自らの`uniform sampler2D tex : repeat_enable;`をサンプリングしてください

### 2. spatial: 不透明材質にエミッシブリムを適用

```glsl
shader_type spatial;

uniform vec4 base_color : source_color = vec4(0.2, 0.5, 1.0, 1.0);
uniform vec3 rim_color : source_color = vec3(0.6, 0.8, 1.0);
uniform float rim_power : hint_range(0.5, 8.0) = 3.0;

void fragment() {
    ALBEDO = base_color.rgb;
    float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), rim_power);  // view space
    EMISSION = rim_color * rim;                   // no ALPHA write: stays opaque
}
```

### 3. スクリーン読み取りポストエフェクト（4.xヒント、SCREEN_TEXTUREではない）

```glsl
shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform float blur : hint_range(0.0, 4.0) = 1.0;

void fragment() {
    vec2 px = SCREEN_PIXEL_SIZE * blur;
    vec4 c = texture(screen_tex, SCREEN_UV);
    c += texture(screen_tex, SCREEN_UV + vec2(px.x, 0.0));
    c += texture(screen_tex, SCREEN_UV - vec2(px.x, 0.0));
    COLOR = c / 3.0;
}
```

### 4. ヘッドレスコンパイルチェック（すべての`.gdshader`）

```gdscript
# res://tests/compile_shaders.gd
extends SceneTree

func _initialize() -> void:
    var paths := _find("res://", "gdshader")
    for path in paths:
        print("compiling ", path)                 # a SHADER ERROR prints right after this
        var shader := load(path) as Shader
        shader.get_shader_uniform_list()         # forces the compile; load() alone is lazy
    print("Compiled %d shaders" % paths.size())
    quit(0)

func _find(dir: String, ext: String) -> PackedStringArray:
    var found := PackedStringArray()
    for file in DirAccess.get_files_at(dir):
        if file.get_extension() == ext:
            found.append(dir.path_join(file))
    for sub in DirAccess.get_directories_at(dir):
        if not sub.begins_with("."):             # skips .godot/ and other hidden folders
            found.append_array(_find(dir.path_join(sub), ext))
    return found
```

シェーダーが埋め込まれた  `.tscn`(`[sub_resource type="Shader"]`)はファイルではなく、そのシーンを煙で覆って覆う(`--scene res://... --quit-after 10`) と同じ方法でのしのり。

## 注意事項

- **3.x → 4.xのリネーム** `SCREEN_TEXTURE` および `DEPTH_TEXTURE` は削除され、`uniform sampler2D x : hint_screen_texture;`（または `hint_depth_texture`) を宣言し、`SCREEN_UV` でサンプリングする。Forward+ は `hint_normal_roughness_texture` を提供する。`hint_color`/`hint_albedo` → `source_color`; `hint_white`/`hint_black` → `hint_default_white`/`hint_default_black`。`canvas_item` `vertex()` における 3.x の `MODELVIEW_MATRIX` は現在 `MODEL_MATRIX` / `CANVAS_MATRIX` / `SCREEN_MATRIX` に変更された。
- **出力変数が誤っている**空間的に `fragment()`,  `COLOR`読み取り専用の頂点色なので、それに割り当てるのはコンパイルエラーです。 `ALBEDO`.
- **`source_color`なしのカラー・ユニフォーム** は原始的な線形値として扱われ、色が薄れたり暗いように見えます。
- **描画順が間違っているオブジェクトは、陰影を投げず、またはSSAO（3D）をスキップする** は空間シェーダーが `ALPHA` を読み取りまたは書き込みし、その値が常に `1.0` であっても、全体のマテリアルを透過パイプラインに移動させます。硬いカットアウトの場合には `ALPHA_SCISSOR_THRESHOLD` を設定し、オパクリパスに留めます。
- **UVが[0,1]範囲外のサンプリングでクリップされている** サンプラーのユニフォームが `repeat_enable`（あるいは、`TEXTURE` におけるノードの `texture_repeat` がオン）の場合を除く。
- **エフェクトが1時間ごとにジャンプする** → `TIME` は `rendering/limits/time/time_rollover_secs` で巻き戻される（デフォルトは3600）。ロールオーバーを割り切る周期を選択するか、自作の時間ユニフォームを提供する。
- **`load()`はシェーダーをコンパイルしない** は `Shader` が初めて使用時に GPU サイドのオブジェクトを生成するため、パターン4で `get_shader_uniform_list()` が呼び出されます。
- **`discard`は早期の深度テストを破る** は一部のGPUでコストが高くなり、ブレンドモードが許容する場合にアルファを優先してください。

## 参考資料

- 読む  `references/shading-language.md`シェーダータイプ、レンダリングモード名、サンプラーフィルター/リピート修飾関数ごとに組み込みインが必要な場合は、 `varying`,  `vertex()`変位、習慣  `light()`関数、2D 通常マップ、またはパフォーマンスルール。

## 関連 Skills

- 効果技術（溶解、アウトライン、フレネル、ヴィンゲット）に用いる`shader-programming`
- マテリアル、環境、および空間シェーダーが存在する場所に用いる`godot-3d-essentials`
- UIにシェーダーを適用するための`godot-ui-control`
- CIでパターン4を実行するための`godot-gdscript-headless-testing`

## バージョンに関する注意

2026-11-03 まで確認済み。Godot 4.7.2-stable（2026-08-18 にリリース）に対応。

- ヘッドレス（ダミー）レンダラーはエンジンのシェーダーコンパイラを使ってシェーダーをコンパイルし、`SHADER ERROR:`行を出力する；`Shader`リソースは最初に使用されたときに遅延的にコンパイルされる
- 4.7.2の`shader_types.cpp`に記載されているレンダーモードおよびビルトインが存在する

出典: [ダミー material_storage.cpp @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/servers/rendering/dummy/storage/material_storage.cpp), [shader.cpp @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/scene/resources/shader.cpp), [shader_types.cpp @ 4.7.2-stable](https://github.com/godotengine/godot/blob/4.7.2-stable/servers/rendering/shader_types.cpp), [シェーディング言語](https://docs.godotengine.org/en/stable/tutorials/shaders/shader_reference/shading_language.html), [Godot 3バージョンから4バージョンへのアップグレード](https://docs.godotengine.org/en/stable/tutorials/migrating/upgrading_to_godot_4.html).
