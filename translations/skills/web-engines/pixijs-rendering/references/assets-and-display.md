<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# PixiJS v8 アセットおよび表示オブジェクト

デプスに関するv8アセットパイプラインと、ディスプレイオブジェクトの種類について`Sprite`。`SKILL.md`は起動パスとシーングラフをカバーしており、このファイルはテクスチャや描画される他の要素を補完する。

コンテンツ：

- `Assets`システム（エイリアス、スプライトシート、背景のロード・アンロード）
- テクスチャ設定
- ディスプレイオブジェクトの種類：`AnimatedSprite`、`Graphics`、`Text`および`BitmapText`、`TilingSprite`、`ParticleContainer`
- フィルタ
- クリーンアップ（破棄オプション、`cacheAsTexture`、アプリ終了、コンテキスト喪失）

## `Assets`システム（v8）

`Assets`はv7の`Loader`を置き換える。URL/エイリアスに基づいてキャッシュされているため、同じソースに対して`Assets.load`を2回呼び出すと、2回目以降は即時解決される。

```js
import { Assets } from 'pixi.js';

// Single asset.
const tex = await Assets.load('assets/hero.png');

// Register aliases up front, load later by name.
Assets.add({ alias: 'hero', src: 'assets/hero.png' });
const hero = await Assets.load('hero');

// Load several at once (object form keeps results keyed).
const sheet = await Assets.load([ 'a.png', 'b.png' ]);

// Background-load without blocking, then `load` resolves instantly when needed.
Assets.backgroundLoad(['level-2-bg.png']);

// Free GPU + CPU memory when a screen is done.
await Assets.unload('hero');
```

サポートされるソースタイプには、画像、スプライトシートJSON（アトラス）、ビットマップフォント、ウェブフォント、およびオーディオ（適切なローダーがインストールされている場合）がある。アトラスは`Spritesheet`としてロードされ、フレームは名前でアクセスできる。

```js
const sheet = await Assets.load('assets/characters.json'); // TexturePacker JSON
const idle = new Sprite(sheet.textures['hero_idle.png']);
const runFrames = sheet.animations['hero_run'];            // Texture[] for animation
```

## テクスチャ設定

```js
import { Rectangle, Texture } from 'pixi.js';

texture.source.scaleMode = 'nearest';  // crisp pixel art ('linear' is the default)
const sub = new Texture({ source: texture.source, frame: new Rectangle(0, 0, 16, 16) });
```

`Texture`は`TextureSource`（GPUリソース）へのビューである。複数の`Texture`が1つのソースを共有できる——これがアトラスが追加のアップロードを回避する仕組みである。

`Texture.from(id)`はv8のアセットキャッシュのみを読み取り、URLをフェッチしない。まず`await Assets.load(url)`を呼び出し（その返り値を使用）、または既にロードされているソースに対して`Texture.from`を呼び出すこと。

## 表示オブジェクトの種類

### AnimatedSprite

```js
import { AnimatedSprite } from 'pixi.js';
const anim = new AnimatedSprite(sheet.animations['hero_run']);
anim.animationSpeed = 0.2;   // fraction of a frame per ticker tick
anim.play();
app.stage.addChild(anim);
```

### グラフィックス（ベクタードライン）

v8はフラuentな保持型APIを使用している：形状を定義し、その後fill/strokeを呼び出す。

```js
import { Graphics } from 'pixi.js';
const g = new Graphics()
  .roundRect(0, 0, 120, 60, 12)
  .fill(0x4488ff)
  .stroke({ width: 2, color: 0xffffff });
app.stage.addChild(g);
```

(v7では順序が`beginFill` → 描画 → `endFill`でした。v8ではまず形状を描画し、その後に塗りつぶしや線を描きます。)

### テキストとBitmapText

```js
import { Text, TextStyle } from 'pixi.js';
const score = new Text({
  text: 'Score: 0',
  style: new TextStyle({ fontFamily: 'Arial', fontSize: 24, fill: '#ffffff' }),
});
```

頻繁に変化する文字列(HUDカウンター)に対して`BitmapText`を使用すると、フォントテクスチャを再利用でき、それぞれの変更に対して新しいテクスチャをラスタライズするのを回避できます。

### TilingSprite（スクロール背景）

```js
import { TilingSprite } from 'pixi.js';
const bg = new TilingSprite({ texture: skyTexture, width: app.screen.width, height: app.screen.height });
app.ticker.add((t) => { bg.tilePosition.x -= 0.5 * t.deltaTime; });
```

### ParticleContainer（多くのシンプルなスプライト）

数千もの安価で同じテクスチャを持つスプライト（弾、粒子）に対して、`ParticleContainer`は子要素ごとの機能を犠牲にしてパフォーマンスを最適化します。v8では、`Particle`インスタンスが`addParticle`で追加され（`Sprite`を介しての`addChild`ではなく）、実行時で変化する各粒子のフィールドを`dynamicProperties`で宣言することで、各フレームで再アップロードする必要があるのはそのフィールドのみになります。

```js
import { ParticleContainer, Particle, Rectangle } from 'pixi.js';

const container = new ParticleContainer({
  // Static fields are uploaded once; mark only what actually changes as dynamic.
  dynamicProperties: { position: true, rotation: true, color: false },
  // It does not measure its particles: give it bounds by hand (see below).
  boundsArea: new Rectangle(0, 0, app.screen.width, app.screen.height),
});
app.stage.addChild(container);

const p = new Particle(bulletTexture);
p.x = 100; p.y = 50;
container.addParticle(p);   // NOT container.addChild(new Sprite(...))
```

パーティクルは軽量な記録であり、完全な表示オブジェクトではありません：子要素なし、個々のパーティクルイベントなし、フィルタなし。すべてのパーティクルを1つの共有テクスチャ（アトラスフレーム）に保持することで、バッチが破れることを防ぎます。

`ParticleContainer`は、作業を節約するために境界を空（0, 0, 0, 0）として報告します。`boundsArea`がなければ、`getBounds()`は空で、コンテナは`cullable`の時点で消滅します。`boundsArea`に粒子がカバーする領域を設定します。そのコンテナ自体のヒットテストもこの空の境界を読み取ります。したがって、コンテナをクリック可能にするには、`hitArea`（たとえば同じ`Rectangle`）を設定する必要があります。

## フィルタ

フィルターは、ディスプレイオブジェクトおよびその子要素に適用されるGPUのポストプロセス効果です。

```js
import { BlurFilter } from 'pixi.js';
container.filters = [new BlurFilter({ strength: 4 })];
```

フィルターはサブツリーを一時的なテクスチャに描画するため、メモリとフィル率を消費します。そのため、使用を控え、必要ない場合はすぐに削除（`obj.filters = null`）してください。

## クリーンアップ

- `removeChild(child)` は離脱するが、**否定** による GPU メモリの解放は行われない。
- `child.destroy()`はディスプレイオブジェクトを解放し、テクスチャも破棄するオプションを渡すことで`sprite.destroy({ texture: true, textureSource: true })`を指定できます。
- `container.destroy({ children: true })`で全体のサブツリーを破壊する；コンテナが`cacheAsTexture()`を解放する際に、キャッシュされたテクスチャを`destroy()`として解放する。 (`cacheAsBitmap` v7 から `cacheAsTexture()` メソッドに名前が変更された。)
- `Assets.unload(urlOrAlias)` がロードされたアセットの GPU/CPU メモリを解放する。
- アプリケーション全体を壊して同じタブ内で再構築する：`app.destroy({ removeView: true, releaseGlobalResources: true })` を使用する。`releaseGlobalResources` がないと、プールされたバッチ/テクスチャが生き残り、次のアプリケーションに腐敗する。
- WebGL/WebGPU コンテキストの喪失時に、テクスチャはその元のソースから復元される；ランタイムで生成されたものについては、ソースを保持するか、再読み込みできるように準備する。
