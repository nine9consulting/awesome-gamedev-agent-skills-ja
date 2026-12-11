<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# シェーダープログラミング (クロスエンジン)

シェーダーはGPU上で頂点ごとおよびピクセルごとに実行される。パイプライン、座標空間、UVのトリック、そして一般的な効果の背後にある数学は、エンジン間で共通しており、単に言語表現や組み込み関数名が異なるだけである。このスキルはGLSLにおいてHLSLの同等技術を所有している。スキルのロード（`godot-shaders`、`threejs-materials-lighting`、`pixijs-rendering`）を行うことで、文法、組み込み関数、およびマテリアルの接続方法を確認できる。

## 使いどころ

- 効果の数学設計またはデバッグ：tint、scroll、dissolve、outline、rim、vignette、grading.
- 段階、空間、補間、精度についての考慮事項.
- エンジン間のシェーダー移植（GLSLとHLSLの間、またはエンジン間）

**このスキルではない：** Godot シェーディング言語構文およびパイプライン（`godot-shaders`）、three.js `ShaderMaterial` と TSL（`threejs-materials-lighting`）、PixiJS フィルタ（`pixijs-rendering`）、パーティクルシステム（`unreal-niagara`）、ポストプロセススタック設定（エンジンのレンダラードキュメント）、プロファイラーにおけるパレルコスト（`performance-optimization`）

## コアワークフロー

1. **段階を名前付ける.** バージョンステージは頂点をクリップ空間へ移動し、データを伝搬；フラグメントステージは1ピクセルごとに実行され、色を出力する。ほとんどのゲーム効果はフラグメントステージの処理である。
2. **一つの空間を選択** による照明計算（ワールドまたはビュー）で、すべてのベクトルを変換する。
3. **UV、uniforms および時間を使って効果を制御する.** UVは0〜1；ユニフォームは描画ごとに一定；ヴァリーリングは頂点からフラグメントまで補間される。
4. **`mix`、`step`、`smoothstep`、`clamp`をブランチに優先する** におけるピクセル値：ピクセルは同期して動作するため、隣接するピクセル間で分岐が異なる場合、両側を実行する。一様変数上の分岐はコストが低い。
5. **テクスチャサンプルを少なく保つ**；これらは通常、主なコストである。
6. **コンパイルしてから確認**（「確認」を参照）。
7. **ターゲットデバイスでの視覚チェックを依頼する** に関する特定の質問

## パターン

デスクトップ用`#version 330`向けのGLSLフラグメントスニペット；各スニペットは`glslangValidator`のヘッダー下でコンパイルされる。GLSL ES 3.00（WebGL 2、three.js `ShaderMaterial`、PixiJSフィルタ）では`precision highp float;`を追加し、コードから一時的なデフォルト値を設定する：ESは"この種のクオリファイアを初期化できない"と`uniform float edge = 0.05;`を拒否するが、Godotのシェーディング言語はそれを受け入れる。HLSLフォームおよび長時間の効果は`references/effects.md`に存在する。

### 1. サンプル、トーン、結合

```glsl
uniform sampler2D tex;
uniform vec4 tint;          // multiply tints without clipping; (1,1,1,1) is unchanged
in vec2 uv;
out vec4 frag;
void main() {
    vec4 c = texture(tex, uv);   // HLSL: tex.Sample(samp, uv)
    frag = c * tint;
}
```

### 2. スクロールUV、フレームレートに依存しない

```glsl
uniform sampler2D tex;
uniform float time;          // seconds since start, supplied by the engine
uniform vec2 scroll_speed;   // UV units per second
in vec2 uv;
out vec4 frag;
void main() {
    vec2 scrolled = fract(uv + scroll_speed * time);  // HLSL: frac(...)
    frag = texture(tex, scrolled);
}
// Drive with an absolute time uniform, not a per-frame accumulator. With mipmaps, fract()
// leaves a thin seam where the UV jumps from 1 to 0; prefer a repeat sampler and drop fract().
```

### 3. 光り輝くエッジで溶解

```glsl
// Hide pixels where noise < threshold; tint a thin band at the boundary.
uniform sampler2D tex;
uniform sampler2D noise_tex;     // grayscale noise, 0..1
uniform float amount;            // 0 = fully visible, 1 = fully dissolved
uniform float edge = 0.05;       // width of the glowing edge band
uniform vec4 edge_color;
in vec2 uv;
out vec4 frag;
void main() {
    vec4 c = texture(tex, uv);
    float n = texture(noise_tex, uv).r;
    float cut = amount * (1.0 + edge) - edge;  // edge band starts below 0 -> none at amount 0
    if (n <= cut) discard;                     // cut away dissolved pixels (all of them at 1)
    float e = smoothstep(cut, cut + edge, n);  // 0 at the edge -> 1 inside; keep edge > 0
    frag = mix(edge_color, c, e);              // HLSL: lerp(edge_color, c, e)
}
// WRONG: thresholding at `amount` directly — at amount 0 every pixel with
// n < edge is still tinted, so the "fully visible" sprite shows glowing specks.
```

### 4. フレネルリムライト

```glsl
in vec3 world_normal;        // world space, interpolated from the vertex stage
in vec3 view_dir;            // surface -> camera, world space
uniform float power = 3.0;
uniform vec3 rim_color;
out vec4 frag;
void main() {
    // Interpolation does not preserve unit length, even with normalized vertex outputs.
    vec3 normal = normalize(world_normal);
    vec3 view = normalize(view_dir);
    float f = pow(1.0 - clamp(dot(normal, view), 0.0, 1.0), power);
    frag = vec4(rim_color * f, 1.0);   // add to lighting; f peaks at the silhouette
}
```

## 確認する

1. **すべてのGLSLファイルをコンパイルする** と `glslangValidator path/to/effect.frag`（ステージはサフィックスから来ている：`.vert`、`.frag`）。Web向けに配布される場合、ESバリアントもコンパイルする：`#version 300 es`と`precision highp float;`をトップに配置する。WGSLについては`naga path/to/shader.wgsl`を実行し、Godotの`.gdshader`ファイルについては`godot-shaders`のヘッドレスコンパイルチェックを使用する。
2. **数値的にエンドポイントを確認する** で効果にパラメータがある：溶解の `amount` 0 ではエッジカラーが表示されず、1 ではすべてを削除する。ビンゲットの `strength` 0 では画像が変化しない。コードから数学を読み取るか、エンジン内でテストクォードをレンダリングし、ピクセルを読み取る
3. **ターゲットハードウェアでユーザーに確認を依頼する** と特定の項目を報告してください：「0で溶解が斑点を表示するか？スプライトの境界でアウトラインが切断されるか？スマホで効果がひらりと輝くか、帯状に見えるか？テクスチャが逆さまか？」デスクトップドライバーはモバイルGPUが許容しないことに対処します。

## 注意事項

- **混合された座標空間**（世界空間の法線がビュー空間の光で照らされる）は、わずかな色の誤差を生じます。すべてを一つの空間に変換してください。
- **未正規化された補間ベクトル** は頂点間を短くし、`dot()` がずれることになります。フラグメント段階で正規化してください。
- **エンジンまたはAPI間でVが反転する** テクスチャとフレームバッファの原点が異なり、移植された効果が逆さままたは鏡像に見えることがあります。
- **逆方向の`smoothstep`エッジ**ザ  GLSLスペック・リリーフ  `smoothstep(e0, e1, x)`未定義のとき `e0 >= e1`だから  `smoothstep(1.0, 0.5, d)`うまくいくかもしれません  GPUそして、他のものではない。 書く `1.0 - smoothstep(0.5, 1.0, d)`.
- **`discard`が早期の深度テストを無効にする** およびタイルモバイルGPUではコストが高くなる可能性がある；効果が許容される場合はアルファブレンドを使用する。
- **モバイルでの精度を確保する** `mediump`時間または大きなUVが揺れ、ステップする。`highp`を使用して座標と時間の値を指定し、エンジン内で時間の値が大きくなる前にラップする。
- **GLSLはHLSLではない** `mix`/`lerp`, `fract`/`frac`, `texture()`/`.Sample()`, `vec2`/`float2`, `M * v`/`mul(M, v)`, および `mod` と `fmod` は、負の数に対して異なる。元のエンジンの乗算順序を維持し、演算子を反転させない。
- **四角形の境界でアウトラインが切り取られる**：スプライトには、アウトラインと同じ幅の透過マージンが必要であり、アタスフレームにはUVのクラミングが必要であり、隣接するフレームが境界に飛び出してしまう可能性がある。
- **GLSL `ShaderMaterial` は three.js `WebGPURenderer` において何も描画しない**: そのレンダラーは、その2つのバックエンドの両方でノードマテリアル(TSL)のみを実行する。`WebGLRenderer` を保持し、原始的な GLSL を使用するか、効果を TSL に移植する。
- **PixiJS 8 GL フィルタは、フラグメントシェーダーのみが与えられている状態で使用される**: `GlProgram` オプションには、`vertex` ストリングが必要である。Pixiのデフォルトフィルタ頂点シェーダ（エクスポートされた`defaultFilterVert`）または自作のシェーダを使用する。

## 参考資料

- `references/effects.md`: GLSL から HLSL へのマッピングテーブルを読み取る必要がある場合、クリップスペースおよびマトリクスの順序に関する注意点、2Dのアウトライン、ヴィンゲット、カラーリングシェーダー、各エンジンに関する注意点 (Godot, Unity URP, Unreal, three.js, PixiJS), またはパフォーマンスチェックリストを参照

## 関連 Skills

- `godot-shaders`: Godot シェーディング言語、ビルトイン関数、レンダーモードおよびコンパイルチェック
- `threejs-materials-lighting`, `pixijs-rendering`: ウェブマテリアルおよびフィルタの接続
- `procedural-gen`: 溶けた状態やプロセッジアルテクスチャを動かすためのノイズ
- `performance-optimization`: エフェクトが1フレームあたりどれだけコストをかけているかを測定

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- このスキルおよびその参照に含まれるすべての7つのGLSLブロックは、glslangValidator 16.6.0環境下で`#version 330`においてコンパイルされ、`#version 300 es`において一時的な初期化が削除された後も正常に動作する。初期化が存在する場合、ESコンパイルでは"この型のクオリファイアを初期化できません"というエラーが発生する (https://github.com/KhronosGroup/glslang/releases/tag/16.6.0).
- three.js r187 (npm 0.187.0): `WebGPURenderer` はノードマテリアルのみを実行する
- PixiJS 8.23.0: `Filter.from` が `gl` を `GlProgram.from` に渡し、そのオプションの型が `vertex` および `fragment` を必要とする。`defaultFilterVert` は `src/filters/index.ts` からエクスポートされている (https://github.com/pixijs/pixijs/tree/v8.23.0/src/filters).
- WebGPU におけるブラウザ（GPUWeb実装状況）：Windows x64でChromeおよびEdge 113以降、macOSおよびChromeOS；Android 12以降ではChrome 121以降（ARM、Qualcomm、Intel）およびImaginationでAndroid 16以降では139以降；LinuxではIntel Gen12以降でChrome 144以降、Waylandで147以降（NVIDIA）が対応、その他はフラグで非公開；Safari 26でmacOS、iOS、iPadOSおよびvisionOS；Firefox 141以降（Windows）、145以降（macOS 26）およびすべてのApple Siliconで147以降（macOS）；LinuxおよびAndroidでのFirefoxはまだstable版に到達していない（https://github.com/gpuweb/gpuweb/wiki/Implementation-Status）。ウェブゲーム用にWebGL 2パスを維持する。
