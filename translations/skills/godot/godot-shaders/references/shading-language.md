<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot シェーダーリファレンス (Godot 4.7)

深度付き`godot-shaders`。この言語はGLSLに似ており、エンジンのビルトイン関数を備えている。

コンテンツ：シェーダーの種類とプロセッサ関数 · 一般的なビルトイン関数 · ユニフォームヒント · レンダーモード · バリアント · バーテックス()ディスプレースメント · カスタムライト() · 2Dノーマルマップ · ビジュアルシェーダー · パフォーマンスノート

## シェーダーの種類とプロセッサ関数

| `shader_type` | 使用されるもの | 主要関数 | キー出力書き込み |
|---------------|---------|----------------|-------------------|
| `canvas_item` | 2D `CanvasItem`マテリアル | `vertex`, `fragment`, `light` | `COLOR` |
| `spatial` | 3D `Mesh`/表面マテリアル | `vertex`, `fragment`, `light` | `ALBEDO`, `EMISSION`, `ALPHA`, `ROUGHNESS`, `METALLIC`, `NORMAL_MAP` |
| `particles` | `GPUParticles`プロセス | `start`, `process` | `VELOCITY`, `TRANSFORM`, `COLOR` |
| `sky` | `Sky` マテリアル | `sky` | `COLOR` |
| `fog` | `FogVolume` | `fog` | `DENSITY`, `ALBEDO`, `EMISSION` |
| `texture_blit` | `DrawableTexture2D` (4.7+) | `blit` | `COLOR0`–`COLOR3` |

## 一般的なビルトイン関数

canvas_item: `UV`, `COLOR`, `TEXTURE`, `TEXTURE_PIXEL_SIZE`, `SCREEN_UV`, `SCREEN_PIXEL_SIZE`, `VERTEX`, `TIME`, `POINT_COORD`, および `vertex()` `MODEL_MATRIX`, `CANVAS_MATRIX`, `SCREEN_MATRIX` (3.x の `MODELVIEW_MATRIX` はもう存在しない)

spatial: `VERTEX` (モデル/ローカル), `NORMAL`, `TANGENT`, `UV`, `UV2`, `VIEW`, `ALBEDO`, `ALPHA`, `EMISSION`, `ROUGHNESS`, `METALLIC`, `SPECULAR`, `NORMAL_MAP`, `TIME`, `CAMERA_POSITION_WORLD`, `MODEL_MATRIX`, `VIEW_MATRIX`, `PROJECTION_MATRIX`, `FRAGCOORD`

## ユニフォームヒント (4.x)

```glsl
uniform float speed : hint_range(0.0, 1.0) = 0.5;
uniform float gain  : hint_range(0.0, 2.0, 0.01);     // min, max, step
uniform vec4 col    : source_color = vec4(1.0);       // sRGB color picker
uniform sampler2D tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform sampler2D depth_tex  : hint_depth_texture;
uniform sampler2D normal_rough : hint_normal_roughness_texture;
group_uniforms Movement;                               // Inspector grouping
uniform float amplitude = 1.0;
```

サンプラー フィルタ/繰り返し指定: `filter_nearest`, `filter_linear`, `filter_nearest_mipmap`, `filter_linear_mipmap`, `repeat_enable`, `repeat_disable`

コードから設定: `material.set_shader_parameter("name", value)`; `get_shader_parameter("name")` で読み取る

## レンダーモード

タイプの後に、カンマ区切りで記述される1行の修飾子：

- spatial: `unshaded`, `cull_disabled`, `cull_front`, `depth_draw_opaque`, `depth_test_disabled`, `blend_add`, `blend_mul`, `diffuse_toon`, `specular_toon`, `world_vertex_coords`, `vertex_lighting`, `shadows_disabled`, `ambient_light_disabled`.
- canvas_item: `blend_mix` (デフォルト), `blend_add`, `blend_sub`, `blend_mul`, `blend_premul_alpha`, `unshaded`, `light_only`

```glsl
shader_type spatial;
render_mode unshaded, cull_disabled;
```

## バリアント (頂点からフラグメントへのデータを渡す)

```glsl
varying vec3 world_pos;
void vertex()   { world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() { ALBEDO = fract(world_pos); }
```

## 頂点関数の変位

```glsl
void vertex() {
    VERTEX.y += sin(VERTEX.x * 4.0 + TIME * 2.0) * 0.1;   // wave the mesh
}
```

## カスタムライト()（トーンランプ例、spatial）

```glsl
void light() {
    float ndl = dot(NORMAL, LIGHT);
    float ramp = step(0.0, ndl);                 // hard two-tone
    // LIGHT_COLOR already includes energy * PI, and Godot multiplies
    // DIFFUSE_LIGHT by ALBEDO after light(), so leave ALBEDO out here.
    DIFFUSE_LIGHT += LIGHT_COLOR / PI * ramp * ATTENUATION;
}
```

`AreaLight3D` (4.7 で新規) については、`LIGHT_IS_AREA` に分岐し、`LIGHT_AREA_DIFFUSE_MULTIPLIER * ATTENUATION * LIGHT_COLOR` を追加する。公式の例も同様である

## 2D法線マップ

lit 2D の場合、`NORMAL_MAP` を `canvas_item` フラグメントに記述（またはノードに法線マップを割り当てる）し、シーンに `Light2D`/`PointLight2D` を追加する。`light()` が反応を制御する

## ビジュアルシェーダー

`VisualShader` はノードごとにグラフを構築し、この言語にエクスポートできる。反復処理に便利であり、生成されたコードは標準的な Godot シェーディング言語である。正確な制御が必要またはソースでバージョン管理が必要な場合は、テキスト `.gdshader` に変換する

## パフォーマンスに関するメモ

- テクスチャのフェッチと`discard`は最もコストの高い一般的な操作です；両方を最小化してください。
- 一時変数による分岐（描画ごとに定数）は安価だが、ピクセルごとの値による分岐は遅い。
- 値が三角形内を線形である場合、事前に`vertex()`で計算し、`varying`を介して渡してください。
- 1ピクセルあたりの選択において、`mix()`、`step()`、`smoothstep()`、`clamp()`を優先し、`if`を避けましょう。
