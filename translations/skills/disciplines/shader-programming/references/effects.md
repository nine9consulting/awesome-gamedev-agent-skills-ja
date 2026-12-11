<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# シェーダー効果とGLSL↔HLSLのマッピング

コンテンツ：GLSL-to-HLSLのクイックリファレンス（マトリクスの順序とクリップスペースの注記を含む）；2Dスプライトのアウトライン；ビンゲッテ；カラーバランス；エンジンごとの注記（Godot, Unity URP, Unreal, three.js, PixiJS, WGSL におけるブラウザ）；パフォーマンスチェックリスト。

## GLSL ↔ HLSLのクイックリファレンス

| GLSL | HLSL | 注意 |
|---|---|---|
| `vec2/3/4`, `mat3/4` | `float2/3/4`, `float3x3/4x4` | ベクトルとマトリクス |
| `mix(a, b, t)` | `lerp(a, b, t)` | 線形補間 |
| `fract(x)` | `frac(x)` | 小数部分 |
| `mod(a, b)` | `a - b * floor(a / b)` | HLSL `fmod` は切り捨て処理を行うため、負の値では異なる |
| `texture(samp, uv)` | `tex.Sample(samp, uv)` | sampler は HLSL において独立したオブジェクト |
| `inversesqrt(x)` | `rsqrt(x)` | |
| `atan(y, x)` | `atan2(y, x)` | 2引数の逆正接関数 |
| `M * v` | `mul(M, v)` | 同じ数学的処理；`v * M` ↔ `mul(v, M)` |
| `gl_Position` / `out` による色計算 | `SV_Position` / `SV_Target` | セマンティクスを用いたステージ出力 |
| `dFdx/dFdy` | `ddx/ddy` | スクリーンスペースの微分 |

マトリクスの順序は、エンジンがマトリクスを構築・アップロードする方法に関するものであり、言語の問題ではない：Unity の SRP シェーダーライブラリは `mul(GetObjectToWorldMatrix(), float4(positionOS, 1.0))` の順序で記述しており、これは GLSL の `M * v` と同じ順序である。移植時に、元のエンジンが使用していた乗算順序を維持し、定数バッファのパッキング（`row_major` / `column_major`）を確認するようにするべきである。

また、クリップ空間の深度範囲（OpenGL `-1..1`；Direct3D、Vulkan、Metal および WebGPU `0..1`）および Y 方向（Vulkan のクリップ空間 Y は下向き；テクスチャおよびフレームバッファの原点はAPIによって異なる）に注意が必要である。エンジンは通常、これを正規化するが、原始シェーダーを移植する際には表面化する場合がある。

## 2Dスプライトのアウトライン（アルファの近傍をサンプル）

```glsl
// Draw an outline where a transparent pixel is adjacent to an opaque one.
uniform sampler2D tex;
uniform vec2 texel_size;     // (1/width, 1/height) of the texture
uniform vec4 outline_color;
in vec2 uv;
out vec4 frag;
void main() {
    vec4 c = texture(tex, uv);
    if (c.a > 0.5) { frag = c; return; }          // inside the sprite: unchanged
    // sample 4 neighbors; if any is opaque, this empty pixel is on the border
    float a = max(max(texture(tex, uv + vec2( texel_size.x, 0)).a,
                      texture(tex, uv + vec2(-texel_size.x, 0)).a),
                  max(texture(tex, uv + vec2(0,  texel_size.y)).a,
                      texture(tex, uv + vec2(0, -texel_size.y)).a));
    frag = (a > 0.5) ? outline_color : vec4(0.0);  // border pixel -> outline
}
```

厚いまたは滑らかなアウトラインを実現するには、8つの隣接ピクセル（対角線を含む）をサンプルするか、小さな距離フィールド処理を行う。2つの注意点：アウトラインはスプライトの四角形の内部のみに描画できるため、テクスチャにはアウトライン幅以上の透過領域が必要（あるいはエンジンが四角形をパッドする必要がある）；アタラスの場合、フレームの端部での隣接サンプルは次のスプライトを読み取るため、UVをフレームにクリップする必要がある。Godot では `TEXTURE_PIXEL_SIZE` が `texel_size` を直接提供する；PixiJS フィルタでは、提供された `uInputClamp` でクリップする。3Dでは通常、別な方法でアウトラインを実現する：ノーマル方向にスケーリングされた背面を描画する、または深度／ノーマルの不連続性をポストプロセスでエッジを検出する。

## ビンゲッテ（画面の端を暗くする）—— ポストプロセス

```glsl
// Darken pixels by distance from screen center. screen_uv is 0..1 across the view.
uniform sampler2D screen_tex;
uniform float strength = 0.6;   // 0 = none, 1 = strong
uniform float radius = 0.75;    // full darkness at this distance
in vec2 screen_uv;
out vec4 frag;
void main() {
    vec3 c = texture(screen_tex, screen_uv).rgb;
    float d = distance(screen_uv, vec2(0.5));      // 0 center .. ~0.707 corner
    float v = 1.0 - smoothstep(radius * 0.5, radius, d); // 1 in center, ->0 at edges
    frag = vec4(c * mix(1.0 - strength, 1.0, v), 1.0);
}
// smoothstep needs edge0 < edge1; smoothstep(radius, radius * 0.5, d) is undefined.
```

## コントラストや明るさ、飽和度を曲線で調整（カラーバランス）

```glsl
// Order matters: contrast around 0.5, then saturation, then brightness.
uniform sampler2D screen_tex;
uniform float brightness = 0.0;   // additive
uniform float contrast   = 1.0;   // multiplicative around mid-gray
uniform float saturation = 1.0;
in vec2 screen_uv;
out vec4 frag;
void main() {
    vec3 c = texture(screen_tex, screen_uv).rgb;
    c = (c - 0.5) * contrast + 0.5;                       // contrast
    float luma = dot(c, vec3(0.2126, 0.7152, 0.0722));    // Rec.709 luminance
    c = mix(vec3(luma), c, saturation);                   // saturation
    c += brightness;                                      // brightness
    frag = vec4(clamp(c, 0.0, 1.0), 1.0);
}
```

明るさの重み `(0.2126, 0.7152, 0.0722)` は Rec.709 の係数である — グリーンが視覚的に感じられる明るさを支配している。LUT ベースのグレード処理では、ピクセルの RGB でインデックスされたカラーテキストをサンプルする。

## エンジンごとの注記

- **Godot (4.x) — `gdshader`.**Godotシェーディング言語は GLSL- あると同じような  `shader_type`( `canvas_item`2Dについて  `spatial`3D用) 組み込み型を提供します: `UV`, `COLOR`, `TIME`, `TEXTURE`,  `TEXTURE_PIXEL_SIZE`(2D) `NORMAL`,  `VIEW`(3D)。 4.0以降、画面は内蔵されていません( `SCREEN_TEXTURE`削除されました: 宣言する  `uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;`でサンプリングしてください `SCREEN_UV`. 書く  `fragment()`/  `vertex()`関数。 地図を地図に表示  GLSL組み込みの例をここに示す。 参照 `godot-shaders`.
- **Unity 6.3 — ShaderLab + HLSL.**シェーダーたちはここに住んでいる  `.shader`ファイル ( ShaderLabブロック)またはシェーダーグラフ。 コードは HLSL: `float4`, `lerp`, `SV_Target`. で URP以下を含む `Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl`宣言する `TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);`サンプル付き  `SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv)`すべての物質的な財産を一つにまとめる  `CBUFFER_START(UnityPerMaterial)`ブロックする  SRPバッチ処理はバッチ処理可能です。 `tex2D`/ `sampler2D`組み込みレンダーパイプラインシェーダーに属しています。
- **Unreal 5.8 — マテリアルエディタ（ノードグラフ）＋ HLSL.** 多くの作成は視覚ノードで行われ、カスタムノードはHLSLを埋め込む。UV、FresnelをFresnelノードで実現、UVスクロールを実現するPannerといった概念は、ここに示されたパターンに直接対応する。
- **three.js r187.**`WebGLRenderer`ランニング  GLSL通す  `ShaderMaterial`( three.js制服や以下のような特徴をあらかじめ設定しています `projectionMatrix`, `position`, `uv`; 次のようにコンパイル  GLSLES 3.00 オン  WebGL2)または  `RawShaderMaterial`(あなたはすべてを宣言する)。  `WebGPURenderer`(`three/webgpu`) ノードのマテリアルのみを実行:エフェクトを次のように記述する  TSL(`three/tsl`) にコンパイルするもの  WGSL上  WebGPUそして、  GLSLその上で  WebGL2 失敗。
- **PixiJS 8フィルタ**`Filter.from({ gl: { vertex, fragment }, resources })`と、  GLSLES 3.00 フラグメントシェーダー(`in vec2 vTextureCoord; uniform sampler2D   uTexture; out vec4 finalColor;`) に頂点シェーダーを加算します  WebGLレンダラー。Pixイの自体は次のようにエクスポートされています `defaultFilterVert`. ザ  WebGPUレンダラーには、  WGSLプログラムは次のように可決された `gpu`.  `vTextureCoord`です  **否定**スプライト上の0.1:フィルターの入力テクスチャをカバーするため、スプライトレラティブエフェクト(ビネット、UVで溶解)を計算する  `vTextureCoord * uInputSize.xy / uOutputFrame.zw`(両方を次のように宣言する) `uniform vec4`フィルターシステムがそれらを満たします。
- **WGSL/  WebGPUブラウザで。** のサポートは現在のChrome、Edge、Safari、FirefoxでWindowsおよびApple Silicon Mac上でデフォルトで有効ですが、LinuxおよびAndroidではまだ不完全です。各ブラウザのバージョンについてはSKILL.md バージョンノートに記載されています。ウェブゲームではWebGL 2パスを保持してください。

## パフォーマンスチェックリスト

- テクスチャサンプルを最小化する。これは主なコストであり、サンプルを再読み込みするのではなく、再利用する。
- 数学を好む(`smoothstep`, `mix`) に、そして `discard`.
- ピクセル精度が不要な場合、頂点ごとに重い計算を行い、補間する。
- モバイルで適切な精度を使用してください( `mediump`色用、UV/時間用に高値)。
- 低性能GPUでは可能であれば、別のテクスチャから読み取った値を使ってテクスチャサンプルを行うのを避ける。
