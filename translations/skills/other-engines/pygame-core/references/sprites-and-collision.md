<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# pygame スプライト、衝突判定およびメディア (pygame-ce 2.5+)

pygame コアスキルの奥深さ：バリエーショングループ、ピクセル精度の衝突判定、スプライトシート、アニメーション、音声/テキスト。

## コンテンツ

- [グループバリエーション](#group-variants): `GroupSingle`, `LayeredUpdates`, `RenderUpdates`
- [衝突関数](#collision-functions): レクト、円、比率および「任意」テスト
- [マスクによるピクセル完全衝突](#pixel-perfect-collision-with-masks)
- [スプライトシートを切り抜く](#slicing-a-spritesheet) と [シンプルなフレームアニメーション](#simple-frame-animation)
- [音声](#audio) と [テキスト](#text)

## グループバリエーション

`pygame.sprite` は複数のコンテナを提供しています；必要に応じて選択してください：

| クラス | 使い用 |
|-------|---------|
| `Group` | 一般的なケース；`update(*args)` + `draw(surface)` |
| `GroupSingle` | 1つのスプライトを保持するスロット（e.g. プレイヤー） |
| `LayeredUpdates` | スプライトごとに z オーダーで描画を行うグループ（`_layer` による） |
| `RenderUpdates` | 部分画面再描画のために汚れた領域をトラッキング |

```python
from pygame.sprite import LayeredUpdates
world = LayeredUpdates()
world.add(background, layer=0)
world.add(player, layer=10)        # higher layer draws on top
world.add(ui, layer=20)
world.update(dt)
world.draw(screen)
```

スプライトが自らをそこから取り除く  **all**グループ付き `self.kill()`. メンバーシップは双方向です: `group.has(sprite)`, `sprite.groups()`.

## 衝突関数

`spritecollide` と `groupcollide` はデフォルトで矩形の重なりを判定します。オプションの `collided` コールバックにより、より正確なテストが行われます：

```python
import pygame
from pygame.sprite import collide_rect, collide_circle, collide_mask

# Circle collision (set sprite.radius, or it's derived from the rect):
pygame.sprite.spritecollide(player, rocks, False, collide_circle)

# Pixel-perfect via masks (see below):
pygame.sprite.spritecollide(player, spikes, False, collide_mask)
```

その他の支援者:  `pygame.sprite.collide_rect_ratio(0.75)`(縮小された直腸)  `spritecollideany`(高速でブール値っぽい「任意のヒット」)、および  `Rect`メソッド `colliderect`, `collidepoint`, `collidelist`, `collidelistall`.

## マスクによるピクセル完全衝突

矩形衝突判定はゆるいです；厳密なヒットボックスを構築するには、各スプライトのアルファ値から `Mask` を生成し、重なりをテストしてください：

```python
class Bullet(pygame.sprite.Sprite):
    def __init__(self, image, pos):
        super().__init__()
        self.image = image.convert_alpha()
        self.rect = self.image.get_rect(center=pos)
        self.mask = pygame.mask.from_surface(self.image)  # build once

# collide_mask uses each sprite's .mask:
if pygame.sprite.collide_mask(bullet, enemy):
    enemy.kill()
```

スプライトの画像が変更された場合（e.g. 各アニメーションフレーム）、マスクを再構築するか、各フレームごとのマスクリストを保持してください。

## スプライトシートを切り抜く

```python
def load_frames(path, frame_w, frame_h):
    sheet = pygame.image.load(path).convert_alpha()
    cols = sheet.get_width() // frame_w
    rows = sheet.get_height() // frame_h
    frames = []
    for r in range(rows):
        for c in range(cols):
            rect = pygame.Rect(c * frame_w, r * frame_h, frame_w, frame_h)
            frames.append(sheet.subsurface(rect))   # view into the sheet, no copy
    return frames
```

## シンプルなフレームアニメーション

```python
class AnimatedSprite(pygame.sprite.Sprite):
    def __init__(self, frames, fps, pos):
        super().__init__()
        self.frames = frames
        self.frame_time = 1 / fps
        self.timer = 0.0
        self.index = 0
        self.image = frames[0]
        self.rect = self.image.get_rect(center=pos)

    def update(self, dt):
        self.timer += dt
        while self.timer >= self.frame_time:
            self.timer -= self.frame_time
            self.index = (self.index + 1) % len(self.frames)
            self.image = self.frames[self.index]
```

## 音声

```python
pygame.mixer.init()                       # or rely on pygame.init()
jump_sfx = pygame.mixer.Sound("jump.wav") # short SFX, fully loaded
jump_sfx.set_volume(0.5)
jump_sfx.play()

pygame.mixer.music.load("theme.ogg")      # streamed music (one track at a time)
pygame.mixer.music.set_volume(0.3)
pygame.mixer.music.play(loops=-1)         # -1 = loop forever
```

`.ogg`/`.wav` を優先し、短い効果は `Sound` として、長期間のトラックは単一の `music` ストリームに保持してください。

## テキスト

```python
font = pygame.font.Font(None, 36)         # None = default font; or a .ttf path
# Antialiased text is slow to render — cache the Surface, re-render only on change.
label = font.render(f"Score: {score}", True, (255, 255, 255))
screen.blit(label, (10, 10))
```

毎フレームテキストを再描画するのはパフォーマンスの罠である。一度描画し、文字列が変更された場合のみ再描画を行うこと。
