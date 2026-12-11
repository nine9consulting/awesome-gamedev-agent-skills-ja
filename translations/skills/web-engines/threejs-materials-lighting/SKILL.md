<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# three.js マテリアルとライト

three.jsの表面が正しく読み取られるようにする：正しいマテリアル、ライトリグ、動作するシャドウ、イメージベース照明(IBL)。パターンは**r187**をターゲットとする。r155以降、照明は物理ベースになっているため、古いチュートリアルの強度は非常に暗く見える。

## 使いどころ

- メッシュが黒または平面的に表示される場合、マテリアルの選択が必要であり、ライトやシャドウが追加されているか、環境反射(IBL)が設定されているか。
- コード構造が`MeshStandardMaterial`、`DirectionalLight`および類似のもの、または`renderer.shadowMap.enabled`、`scene.environment`、`renderer.toneMapping`を設定している。
- レンダラー、カメラ、ループ(`threejs-scene-setup`), モデルのロード(`threejs-gltf-loading`), カスタムGLSLおよびノードシェーダ(`shader-programming`の技術)については対象外。

## 作業手順

1. **まず、幾何学を除外する。** `MeshNormalMaterial`のマテリアルを交換してください。もしメッシュがまだ見つからない場合は、問題はカメラ、スケール、またはロードにあるのではなく、ライトの設定です。
2. **デフォルトで`MeshStandardMaterial`を使用。** は光や `scene.environment` に反応し、glTF の PBR モデルと一致する。`MeshPhysicalMaterial` はクリアコート、透過、シェンにのみ使用し、`MeshBasicMaterial` は未照明の UI、スプライト、フラットカラーに使用する。
3. **シーンを明るくする**: 環境マップまたは半球補完、さらに1つの方向性のキーライト。キーライトを約2〜3に開始する。
4. **3つの場所でシャドウを有効にする**: レンダラー、ライト、および各メッシュの`castShadow` / `receiveShadow`。その後、ライトのシャドウカメラをプレイエリアに合わせる。
5. **タグカラーテクスチャsRGB** とデータマップ（法線、粗さ、金属度）を線形に保持する。
6. **トーンマッピング曲線を選択**を1回実行し、ポストプロセッシングチェーンの最後に`OutputPass`を適用する。
7. **確認**と[確認](#verify)の組み合わせ

## パターン

### 1. PBRマテリアルをキーで設定し、埋め込む

```js
import * as THREE from 'three';

const material = new THREE.MeshStandardMaterial({
  color: 0xcc4444,
  roughness: 0.5, // 0 = mirror, 1 = matte
  metalness: 0.0, // 0 = plastic, wood, skin; 1 = bare metal
});
scene.add(new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), material));

scene.add(new THREE.HemisphereLight(0xbbddff, 0x443322, 1.0)); // sky, ground, intensity
const key = new THREE.DirectionalLight(0xffffff, 2.5);
key.position.set(5, 10, 7);
scene.add(key);
```

### 2. 色テクスチャ付きの未照明マテリアル

```js
const tex = new THREE.TextureLoader().load('assets/logo.png');
tex.colorSpace = THREE.SRGBColorSpace; // colour maps are sRGB
const logo = new THREE.MeshBasicMaterial({ map: tex, transparent: true }); // ignores lights
```

### 影の設定が適切でない

```js
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;      // soft since r182

const sun = new THREE.DirectionalLight(0xffffff, 3);
sun.position.set(8, 12, 6);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);                // default 512
const cam = sun.shadow.camera;                     // orthographic for a DirectionalLight
cam.near = 1; cam.far = 40;
cam.left = -15; cam.right = 15; cam.top = 15; cam.bottom = -15;
scene.add(sun);
// scene.add(new THREE.CameraHelper(cam));         // draw the frustum while tuning

mesh.castShadow = true;
ground.receiveShadow = true;
```

レベルがシャドウフリスタムを超える場合、ライトとその`target`をプレイヤーと共に各フレームで移動させるようにし、フリスタムを拡大するのではなく、同じマップを広範囲にわたって展開させるのを防ぐ。シーンにターゲットを追加する(`scene.add(sun.target)`)ことで、そのワールドマトリクスが更新される。

### 4. PBRテクスチャセット

```js
const loader = new THREE.TextureLoader();
const colorMap = loader.load('assets/brick_color.jpg');
colorMap.colorSpace = THREE.SRGBColorSpace;
const brick = new THREE.MeshStandardMaterial({
  map: colorMap,
  normalMap: loader.load('assets/brick_normal.jpg'),   // data maps stay linear
  roughnessMap: loader.load('assets/brick_rough.jpg'),
  metalness: 0,
});
```

### 5. HDRファイルから画像ベース照明

```js
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js'; // RGBELoader before r180

new HDRLoader().load('assets/studio.hdr', (hdr) => {
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = hdr; // lights and reflects every PBR material
  scene.background = hdr;  // optional backdrop
});
renderer.toneMapping = THREE.ACESFilmicToneMapping; // default is NoToneMapping
renderer.toneMappingExposure = 1.0;
```

HDRファイルがない？ リファレンスには`RoomEnvironment`から`PMREMGenerator`が示されている。

## 確認

1. `npm run build` (または `npx tsc --noEmit`) が通過する
2. 実行中のページで照明状態をプローブ。`renderer`と`scene`を`window`(`Object.assign(window, { renderer, scene })`)に公開し、Playwrightの`page.evaluate`に文字列として渡すことで、ページ内で実行され、Node（`threejs-scene-setup`内のスモークスクリプト）ではなく実行される、またはユーザーにブラウザコンソールに貼り付けて実行させ、結果を報告してもらう。

```js
(() => {
  const lights = [], casters = [], srgbMissing = [];
  window.scene.traverse((o) => {
    if (o.isLight) lights.push(`${o.type}:${o.intensity}${o.castShadow ? ':shadow' : ''}`);
    if (o.isMesh && o.castShadow) casters.push(o.name || o.type);
    for (const m of [].concat(o.material ?? [])) {
      if (m.map && m.map.colorSpace !== 'srgb') srgbMissing.push(m.name || m.type);
    }
  });
  return {
    lights,
    environment: !!window.scene.environment,
    shadowMap: window.renderer.shadowMap.enabled,
    shadowCasters: casters.length,
    toneMapping: window.renderer.toneMapping, // 0 = NoToneMapping
    colorMapsNotSRGB: srgbMissing,
  };
})();
```

   少なくとも1つのライトまたは環境が必要であり、影を必要とする場合は`shadowMap: true`に`:shadow`ライトと少なくとも1つのキャスターが必要であり、`colorMapsNotSRGB`は空である必要がある。その後、スクリーンショットを撮影し、ハイライトがキーライトに向かっており、影がオブジェクトの下に落ちているかを確認する。

## 注意事項

- **メッシュが純黒** → ライトマテリアルで、ライトと`scene.environment`が存在しない。1つ追加し、`MeshNormalMaterial`で幾何学を確認する。
- **ライトがあっても非常に暗い** → 以前のr155までのチュートリアルの強度値を使用する。キーライトを2〜3程度に上げるか、環境マップを追加する。
- **影がまったく表示されない** → 3つのスイッチのうち1つが欠落している：`renderer.shadowMap.enabled`, `light.castShadow`, またはメッシュ`castShadow` / `receiveShadow`。
- **影が切り取られたり、ブロック状になっている** → 方向性ライトの正交陰影カメラがシーンをカバーしていない、または非常に広い範囲をカバーしている。`left/right/top/bottom/near/far`を調整し、`shadow.mapSize`を上げ、`CameraHelper`で確認する。
- **影アカや浮遊影** → `shadow.bias`（小さな負の値）と`shadow.normalBias`を調整する。
- **色が褪せたり、非常に明るすぎる** → 自分でロードした色テクスチャには`colorSpace = THREE.SRGBColorSpace`が必要であり、データマップは線形である。`GLTFLoader`はすでにglTFテクスチャにタグを付けている。
- **ポストプロセス処理後に暗く、色調が崩れる** → テンポーマップとsRGB変換は、キャンバスに直接レンダリングするときのみ実行される。`EffectComposer`のチェーンの最後に`OutputPass`を終了する。
- **環境光が強すぎるか弱すぎる** → `scene.environmentIntensity`でスケールを調整する。`material.envMapIntensity`は材料自体の`envMap`にのみ影響を与える。
- **`PCFSoftShadowMap`が警告をログ出力** → r182以降、`PCFShadowMap`はすでにソフトであり、`PCFSoftShadowMap`はそれへフォールバックする。
- **点光源の影がフレームレートを消費する** → 各シーンが6回レンダリングされる。1つのシャドウキャスト方向光を維持し、残りを偽装する。

## 参考資料

- [`references/materials-lights-table.md`](references/materials-lights-table.md)をマテリアル選択時や、ライトパラメータや単位の確認、透過のソート、`alphaTest`カットアウトの修正、IBLを`RoomEnvironment`から構築する際のHDRファイルなし、またはポストプロセスでトーンマッピング曲線を選択する際に参照する。

## 関連 Skills

- `threejs-scene-setup`: レンダラ、カメラ、ループ
- `threejs-gltf-loading`: モデルがPBRマテリアルで到着するが、このスキルで調整される
- `shader-programming`: カスタムシェーダー効果としての技術

## バージョンに関する注意

最終確認日：2026-11-11。npm `three@0.187.0`（公開日：2026-10-30）の3回分を確認。

- r155で物理ベースの照明をデフォルトにした；r163で`scene.environmentIntensity`を追加；r180で`RGBELoader`を`HDRLoader`に非推奨にした；r182で`PCFShadowMap`をソフトにした；r183で`RoomEnvironment`を再配置した；r187でキューブレンダーターゲット上でPMREMsを再構築し、`CubeUVReflectionMapping`を削除したため、IBLの外観がアップグレード後にわずかに異なる。
- 影の`mapSize`はr187でもデフォルトで512である。
- ソース： [r187 リリースノート](https://github.com/mrdoob/three.js/releases/tag/r187), [186→187 ミグレーションガイド](https://github.com/mrdoob/three.js/wiki/Migration-Guide#186--187), [r187 ソースコード](https://github.com/mrdoob/three.js/tree/r187/src).
