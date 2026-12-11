<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# three.js マテリアル、ライト及び IBL リファレンス（r155以降）

マテリアルとライトスキルの詳細およびルックアップテーブル

コンテンツ：

- マテリアルのチェックシートおよび PBR の直感
- ライトの種類、初期強度、ライトタイプごとのシャドウカメラ
- 透過性とソート順
- IBL に HDR ファイルがない場合：PMREM + RoomEnvironment、トーンマッピング、`OutputPass`

## マテリアルのクイックリファレンス

| 素材 | ライトされているか？ | 使い用 | キーパラメータ |
|----------|:----:|---------|-----------|
| `MeshBasicMaterial` | なし | UI、フラットカラー、ビルボード、デバッグ | `color`, `map`, `wireframe` |
| `MeshStandardMaterial` | はい（PBR） | 最もリアルな表面 | `roughness`, `metalness`, `map`, `normalMap`, `roughnessMap`, `metalnessMap`, `aoMap`, `emissive` |
| `MeshPhysicalMaterial` | はい（PBR+） | 車の塗装、ガラス、コーティング | `clearcoat`、`transmission`、`ior`、`sheen` を追加 |
| `MeshPhongMaterial` | はい（legacy） | 安価な光沢仕上がり、古いチュートリアル | `shininess`, `specular` |
| `MeshLambertMaterial` | はい（legacy） | 安価なマット仕上がり | `color`, `map` |
| `MeshNormalMaterial` | なし | デバッグ用方向（照明なしでも可能） | — |
| `MeshDepthMaterial` | なし | デバッグ用深度／カスタム深度 | — |
| `MeshToonMaterial` | はい | セルシェーディング仕上がり | `gradientMap` |

デフォルトで`MeshStandardMaterial`を使用する。ライト**および**`scene.environment`に反応し、glTFのPBRモデルと一致し、インポートされたアセットに対して安全な選択肢となる。

### 一般的な PBR の直感

- `metalness`：非金属（プラスチック、木材、皮）は 0、裸の金属は 1。中間値は、変化（錆、摩耗）の際以外は避ける。
- `roughness`：0 は鋭い鏡面反射、1 は完全に散乱。実際の表面の多くは 0.3 から 0.8 の範囲にある。
- 金属の色は albedo (`color`/`map`) から得られる；ダイエレクトリクは環境に近い白を反射する。

## 照明タイプ

| ライト | 方向／形状 | 影を投げること | 補足 |
|-------|-----------------|:-------------:|-------|
| `AmbientLight(color, intensity)` | 一様、どこでも | なし | フラットフィル；形状なし |
| `HemisphereLight(sky, ground, intensity)` | 天から地へと傾くグラデーション | なし | 高価ではない室外フィル |
| `DirectionalLight(color, intensity)` | 平行な光線（太陽） | はい（正射影） | 通常のキー／シャドウライト |
| `PointLight(color, intensity, distance, decay)` | 点光源からのオムニライト | はい（6× のコスト） | ランプ、ランプの光 |
| `SpotLight(color, intensity, distance, angle, penumbra, decay)` | コンーサイド | はい（パースペクティブ） | フラッシュランプ、ステージ |
| `RectAreaLight(color, intensity, w, h)` | ソフトな矩形 | なし | ソフトボックス、スクリーン（初期化ヘルパーが必要） |

r155 以降、物理的に正確な照明がデフォルトになっているため、以前のスイッチ (`physicallyCorrectLights`、その後 `useLegacyLights`) は現在のリリースでは存在しなくなり、古いチュートリアルの明るさが暗く見える。実用的な初期明るさ：キーライト `DirectionalLight` は 2 から 3、`HemisphereLight` および `AmbientLight` のフィルは 0.5 から 1.5。`PointLight` および `SpotLight` は逆二乗 `decay`（デフォルト 2）を使用するため、急激に減衰する — ライトが暗く見える場合は明るさを増加または `decay` を減少させる。

### 光の種類に応じたシャドウカメラ

- `DirectionalLight` → `OrthographicCamera`；`left/right/top/bottom/near/far` を設定する。正確にフィットさせる；大きすぎるフォストムはシャドウマップの解像度を浪費する。
- `SpotLight` → `PerspectiveCamera`；`fov` はスポット `angle` に従い、アスペクト比は自動で設定される。
- `PointLight` → 6 レンダリング（キューブの面）；`near` および `far` が重要であり、これは最もコストが高いシャドウの種類。

チューニングカーブ：`light.shadow.mapSize`（デフォルト512×512；エッジの鋭さを高めるために1024または2048に設定するが、メモリ消費が増える）、`light.shadow.bias`（肌のニキビを修正するため、わずかに負の値を設定）、`light.shadow.normalBias`、および`renderer.shadowMap.type`（`BasicShadowMap`、`PCFShadowMap`、`VSMShadowMap`）。`PCFShadowMap`はr182以降、ソフトに設定されており、`PCFSoftShadowMap`は現在、その設定に自動的に切り替わるがコンソールに警告を表示する。視覚的にフォストゥムを確認するには`new THREE.CameraHelper(light.shadow.camera)`を使用する。

## 透過性とソート順

- ブレンド透過を実現するには`material.transparent = true`と`material.opacity`を設定する。three.jsにより透過オブジェクトをバックから前へ並べるが、交差する幾何学的構造の並び順が誤りを生じる場合がある。
- バイナリカットアウト（葉、チェーンリンク）の場合、`material.alphaTest = 0.5`と`transparent = false`を優先する。これは深度情報を書き込み、並び順のアーティファクトを回避する。
- `material.side` = `FrontSide`（デフォルト）、`BackSide`（内部空間／スカイボックス）、または`DoubleSide`（平面、葉）。
- 重なり合う加算／透過効果（粒子）に対して`depthWrite = false`を適用することで、互いに遮蔽されないようになる。

## IBLを適用し、HDRファイルが存在しない場合：PMREM + RoomEnvironment

`.hdr`が存在しない場合、プロシージャルに中立的なスタジオ環境を生成する。

```js
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const pmrem = new THREE.PMREMGenerator(renderer);
const room = new RoomEnvironment();
scene.environment = pmrem.fromScene(room, 0.04).texture;
room.dispose();   // the room's own geometry/materials are no longer needed
pmrem.dispose();  // the generated texture stays valid
```

`RoomEnvironment`はr183で再配置されたため、そのリリース以降にアップグレードされたプロジェクトでは照明がわずかに異なるため、露出と`scene.environmentIntensity`を再確認する。r187ではPMREMsがキューブレンダーターゲットに再構築され、`CubeUVReflectionMapping`が削除されたため、IBLもr187以降にアップグレードされた場合にわずかにずれる。上記のコードは変更されていない。

`PMREMGenerator`は、環境（HDR、RoomEnvironment、またはレンダリングされたシーン）をミップマップ形式にプリフィルタし、PBRのマテリアルが異なる粗さで反射をサンプルする。その結果を`scene.environment`に代入することで、`MeshStandardMaterial`／`MeshPhysicalMaterial`ごとに照明を適用し、明示的な照明を追加しない（r183以降、`WebGLRenderer`、`MeshLambertMaterial`、[[及び`MeshPhongMaterial`]もこの設定を採用）。

フォトリアクションを実現するには、IBLとトーンマッピングを組み合わせる。`renderer.toneMapping`を`THREE.ACESFilmicToneMapping`、`THREE.AgXToneMapping`、または`THREE.NeutralToneMapping`（Khronos 3D Commerce曲線、商品の色を作者が設定した値に近づけるように設計）に設定し、`renderer.toneMappingExposure`を調整する。デフォルトは`NoToneMapping`。

レンダラーは、キャンバスに直接描画する場合にのみ、`toneMapping`を適用し、sRGBの出力変換を実行する。`EffectComposer`ポストプロセスの場合は、チェーンの最後に`OutputPass`（`three/addons/postprocessing/OutputPass.js`から）を追加する（sRGB入力が必要なパス、例えばFXAAは、それの後に配置する）、そうでなければ画像が非常に暗く、色調が崩れる。

すべてのIBLを一度に`scene.environmentIntensity`（r163+）でスケーリングする。`material.envMapIntensity`は、マテリアル自体の`envMap`のみをスケーリングする。
