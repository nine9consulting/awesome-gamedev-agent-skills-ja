<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# pygame コア

pygame ゲームをビルド・デバッグする。新しいコードは**pygame-ce 2.5.8**、メンテナンスされたコミュニティフォークをターゲットとしており、`pygame-ce` にインストールされ、`pygame` としてインポートされる。古い`pygame` 2.6コードはほとんど変更なしに動作するが、pygame-ceのみのAPI（`FRect`および`get_frect()`）はフォークが必要であり、その存在が`getattr(pygame, "IS_CE", False)`で検出される。

## 使いどころ

- pygameゲームの開始、ループの調整、入力、描画、スプライトグループ、衝突判定、音声、テキストの設定を行う
- `import pygame`を含むプロジェクト、そのパッケージによって提供されるコンテンツ

**使用しない場合：**Pythonに関する質問とは無関係 pygame;3D;以下の関連スキルが所有するポータブルデザイン作業。

## 作業手順

1. **インストールを確認してください。** `python -c "import pygame; print(pygame.version.ver,    getattr(pygame, 'IS_CE', False))"`。プロジェクトのパッケージを維持し、新しいプロジェクトでは `pip install pygame-ce` を使用してください。
2. **論理をテスト可能に保つこと。** クラスや関数にルールを置く。その関数は`dt`と入力スナップショットを受け取り、ウィンドウなしでテストが可能になるようにする。テストは画面に直接アクセスする必要がない。ループのみがディスプレイにアクセスする。
3. **1フレームごとに1ループ：**排水イベント、クランプ付きで更新 `dt`描き、 `flip()`. 1秒あたりのピクセルを使用し、位置を浮かぶ( `FRect`または `Vector2`)
4. **`set_mode`のアセットをロードする**それから  `convert()`/  `convert_alpha()`それぞれ1回。
5. **ヘッドレスを確認してください。** テストを実行し、ダミードライバーで短いスクリプト実行を行い、保存されたPNGを開く。実行された内容を報告する。フィードバック、音声、実際の入力は人間の介入が必要である。ユーザーに1分間プレイしてもらい、速度、コントロール、音声の状態を報告してもらう。

## パターン：ヘッドレスで実行可能なループ

```python
import argparse
import pygame

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=0, help="quit after N frames (0 = run)")
    ap.add_argument("--shot", help="save the last frame to this PNG")
    args = ap.parse_args(argv)

    pygame.init()
    screen = pygame.display.set_mode((320, 180), pygame.SCALED)  # before any convert()
    clock = pygame.time.Clock()
    sprites = pygame.sprite.Group(Player((160, 90)))

    frame, running = 0, True
    while running:
        dt = min(clock.tick(60) / 1000, 0.05)          # clamp stalls (window drag, debugger)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        sprites.update(dt, pygame.key.get_pressed())
        screen.fill((18, 18, 28))
        sprites.draw(screen)
        pygame.display.flip()
        frame += 1
        if args.frames and frame >= args.frames:
            if args.shot:
                pygame.image.save(screen, args.shot)
            running = False
    pygame.quit()
```

```python
class Player(pygame.sprite.Sprite):
    def __init__(self, pos):
        super().__init__()
        self.image = pygame.image.load("player.png").convert_alpha()
        self.rect = self.image.get_frect(center=pos)   # FRect keeps sub-pixel positions
        self.speed = 120                               # pixels per second

    def update(self, dt, keys):
        move = pygame.Vector2(keys[pygame.K_RIGHT] - keys[pygame.K_LEFT],
                              keys[pygame.K_DOWN] - keys[pygame.K_UP])
        if move.length_squared():                      # zero vectors cannot be scaled
            move.scale_to_length(self.speed * dt)      # same speed on diagonals
        self.rect.center += move
```

`KEYDOWN`または`MOUSEBUTTONDOWN`イベントを使用して一時的な動作（ジャンプ、一時停止、クリック）を実行し、`key.get_pressed()`を使用して持続的な移動を処理する。`pygame.SCALED`は小さな論理的なスクリーンを大きなウィンドウに描画し（ピクセルアートに便利）、マウスイベントを論理座標に戻す；ドキュメントではまだ実験的と呼んでいる。

## 実行するためのチェック

```sh
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python -m unittest -v
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python main.py --frames 120 --shot frame.png
```

ユニットテストは、`import pygame`の前に同じ変数を設定し、`pygame.init()`および`pygame.display.set_mode((1, 1))`を`setUp`内で呼び出し、`convert_alpha()`が機能することを確認し、偽のキーフレームを渡し、固定回数の`update(1 / 60, keys)`呼び出し後の位置を検証する。PNGは論理サイズ（ここでは320×18及）を持ち、スケーリングされたウィンドウサイズではない。仮の実行により、ループ、ロード、描画が正常に動作することを確認できるが、フレームペースや入力の感覚を示すことはできない。

## 注意事項

- **ウィンドウがフリーズするか、「応答なし」と表示される** → イベントキューは毎フレームドレインされません。メニュー画面やロードスクリーンでも、毎フレーム1回呼び出す`pygame.event.get()`（または`pygame.event.pump()`）を実行してください。
- **より速いマシンでゲームがより速く動作する** → 1フレームあたりの移動量に変更。`dt`を`clock.tick()`でスケーリングしてください。
- **ウィンドウをドラッグまたはブレークポイントで動作を停止した後に、オブジェクトが壁を通過またはジャンプする** → 次の`clock.tick()`はストール全体を返します。それをカーネルしてください：`min(clock.tick(60) / 1000, 0.05)`。
- **遅い移動が止まってしまうか、ジャッターする** → `Rect`は整数を保存し、各更新時に切り捨てます（`rect.x += 0.5`は移動しません）。`get_frect()` / `FRect`（pygame-ce；グループおよび衝突判定がこれを受け入れます）を使用するか、`Vector2`の位置を保持し、`rect.center`をその位置から割り当ててください。
- **`ValueError: Can't normalize Vector of length zero`**（または`Cannot scale a vector with   zero length`) → `normalize()` / `scale_to_length()` はキーを保持していない状態で実行された。まず`length_squared()`を確認する。
- **`pygame.error: No convert format has been set`** → `convert()` / `convert_alpha()` は`display.set_mode()`の前に実行された。ウィンドウを開いた後に画像を読み込む。
- **ブリットが遅い** → 画像は一度も変換されませんでした。読み込み時に1つずつ変換してください。
- **`pygame.error: mixer not initialized`**サーバー上で、  CIあるいは音のない機械で  `pygame.init()`モジュールが失敗したときに昇収しない。戻ります  `(passed,   failed)`ミキサーを外してください。 セット  `SDL_AUDIODRIVER=dummy`ヘッドレスランニング用、またはチェック用  `pygame.mixer.get_init()`音声をスキップしてください。
- **テキストのレンダリングがフレーム予算を消費する** → 1フレームごとに`font.render`を呼び出します。表面をキャッシュし、文字列が変更されたときだけ再描画してください。
- **`import pygame`が誤ったバージョンを提供する、または`module 'pygame' has no attribute   'version'`**→  `pygame`そして  `pygame-ce`両方とも一つの環境にインストールされた。それらは共有している  `pygame`フォルダは最後のインストールで勝ち、どちらかを削除するともう一方が壊れます。 走る `pip uninstall -y pygame pygame-ce`それから `pip install pygame-ce`.
- **何も表示されない** → `display.flip()`は存在しません、または`screen.fill()`が描画後に実行されます。描画はバックから前へ：背景、ワールド、スプライト、HUD。

## 参考資料

- 読む  `references/sprites-and-collision.md`ゲームに複数のものが必要なとき `Group`:  `GroupSingle`そして  `LayeredUpdates`z-order、円およびマスク(ピクセルパーフェクト)の衝突、スプライトシートのスライス、フレームアニメーション、効果音と音楽、キャッシュされたテキスト。

## 関連 Skills

- `input-systems`、`save-systems` — エンジンに依存しない再バインドと保存。
- `platformer`、`roguelike` — 本ループに紐づくジャンルルール。
- `love2d-core` — LÖVE内の同じループ；`bevy-ecs` — プロジェクトがpygameを超えたとき。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- pygame-ce 2.5.8（2026-08-09にリリース）は最新バージョンであり、Python 3.10以上が必要であり、CPython 3.10から3.15およびPyPy 3.11向けのwheelを提供する。SDL 2.32.10がバンドルされている。
- legacy pygameの最新リリースは2.6.1（2024-09-29）であり、wheelはCPython 3.13までサポートしているため、Python 3.14以降では`pip install pygame`はソースアーカイブのビルドに切り替わる。
- 上記のループ、スプライト、テスト、ヘッドレスコマンド、注意事項のエラーテキスト、および pygame/ pygame-ceインストールの競合は実行されました  pygame-cePython 3.12 に関する 2.5.8 と  SDLダミードライバー。
- ソース：[pygame-ce による PyPI の実行](https://pypi.org/project/pygame-ce/)、[pygame-ceのリリース](https://github.com/pygame-community/pygame-ce/releases)、[pygame-ce ドキュメント](https://pyga.me/docs/)、[pygame による PyPI の実行](https://pypi.org/project/pygame/)。
