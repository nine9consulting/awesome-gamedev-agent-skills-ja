<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# パズルボードモデルと解像度（深さ）

`SKILL.md`に関する詳細。エンジンに依存しない擬似コード。ボードの座標は`(y, x)`で、`(0,0)`が左上であり、`y`が下向きに増加（ほとんどのタイルマップと一致）

コンテンツ：
1. マッチ3フル解像度
2. 死ロック検出とリシェイフ
3. カスケードスコア
4. ソクオバーンとプッシュパズル
5. ルールベースおよび論理パズル
6. アンダーオーバー戦略
7. 解けるパズルの生成およびスライドタイルの奇偶性
8. 入力ロックと表示

## 1. マッチ3フル解像度

リゾリューションループは：マッチの検出 → スコア計算 → 削除 → 重力適用 → 再補充 → 安定するまで繰り返す。

```python
def apply_gravity(board):
    for x in range(W):
        # Compact non-empty cells downward within each column.
        column = [board[y][x] for y in range(H) if board[y][x] is not EMPTY]
        pad = [EMPTY] * (H - len(column))
        for y in range(H):
            board[y][x] = (pad + column)[y]      # empties on top, pieces settle to the bottom

def refill(board, rng):
    for y in range(H):
        for x in range(W):
            if board[y][x] is EMPTY:
                board[y][x] = random_piece(rng)  # seeded RNG for reproducibility
```

**再補充時にマッチをスポーンしない** あなたが即時連鎖を自由にさせたくない場合：配置時に、直ちにラインを完成させる色を拒否する、または、スコアリングの一部としてその連鎖を意図的に解決する。

**初期ボード：**を生成する際には**事前存在するマッチなし**が存在するが**少なくとも1つの有効な移動がある**（デッドロック参照）を確保する。一般的な手法：ランダムに埋める、初期のマッチを削除し、その後、移動が存在することを確認する。

## 2. デッドロック検出とリシェル（マッチ-3）

可能なマッチング移動がないボードはソフトロックである。これを検出し、反応する：

```python
def has_valid_move(board):
    # Try every adjacent swap; if any creates a match, a move exists.
    for y in range(H):
        for x in range(W):
            for dy, dx in ((0, 1), (1, 0)):
                if in_bounds(y+dy, x+dx):
                    swap(board, (y, x), (y+dy, x+dx))
                    ok = bool(find_matches(board))
                    swap(board, (y, x), (y+dy, x+dx))   # swap back
                    if ok: return True
    return False
# If not has_valid_move(board): reshuffle existing pieces (keep counts) until a move exists
# AND find_matches(board) is empty (a reshuffle must not hand out free matches), or end the
# level, depending on your rules. Cap the attempts and fall back to a fresh board.
```

## 3. キャスケードスコアリング

深さのあるセットアップを体感しやすくするため、連鎖を報酬として与える：

```python
def score_for(matches, chain):
    base = len(matches) * 10
    return base * chain            # linear in chain; or base * 2**(chain-1) for exponential
# Bonus for larger single matches (4 = line-clear piece, 5 = color bomb, etc.) is a common
# layer on top — special pieces created by 4+/5+ matches add strategy.
```

## 4. ソコバーン／プッシュパズル

異なるルールファミリー：プレイヤーがブロックを押す；目標はブロックをターゲットに配置すること。解決は合法性チェックであり、連鎖反応ではない。

```python
def try_push(board, player, dir):
    ahead  = player + dir
    beyond = player + dir * 2
    if is_wall(board, ahead): return False
    if is_block(board, ahead):
        if is_wall(board, beyond) or is_block(board, beyond):
            return False                       # can't push two blocks or into a wall
        move_block(board, ahead, beyond)
    move_player(board, player, ahead)
    return True
# Win when every target cell holds a block. Undo is essential — sokoban is unforgiving.
# Detect dead states (a block pushed into a corner that isn't a target) to hint a restart.
```

## 5. ルールベース／論理パズル

論理グリッド（非ノーマルパズル、スライディングタイル、回路/フローパズル）では、通常「解像度」は各操作後に**妥当性＋勝利判定**のみで、連鎖反応は発生しない。ルールチェックは純粋かつ完全に保つべきである：与えられたボードに対して、解決済み／未解決／無効を返す。ここで重要なのは、アンダーオーバー機能と「現在の制約」を明示することであり、アニメーションよりも重要である。

## 6. 逆転戦略

| 戦略 | ストア | メリット | デメリット |
|----------|--------|------|------|
| スナップショット | 全盤面＋各手のカウンター | 単純で正確 | 大きな盤面におけるメモリ |
| コマンド | 移動 + 逆データ | コンパクト | 各ルールごとに逆算を実装しなければならない |
| リドースタック | 未来のスナップショット/コマンド | リドー機能 | 追加のメタデータ管理 |

何を選んでも、元に戻すには復元しなければならない  **すべて**それはプレーに影響を与える:ボード、スコア、左の動き  RNG州およびあらゆる特殊部品状態。 移動前および取り消し後にフル状態をハッシュ化することで、一致する必要があります。

## 7. 生成可能なレベル

生成されたレベルは解決可能でなければならない。プレイヤーが不正な死胡同に突入しないようにするため。

- **生成・検証：** カンディデートを生成し、ソルバーを実行（BFS/DFS/A\* をボード状態に適用して、プッシュ/スライドパズルやマッチ3の移動存在を判定；移動または時間制限内で解ける場合のみ保持。シードを設定して、レベルを再現可能にする。
- **逆生成：** 解かれたボードからランダムに *法的逆算* を適用；そのシャッフル結果は、元の操作を逆に適用することで解けることが保証される。スライディングやソケボンパズルに特に有効（ソケボンの場合、逆操作はプレイヤーが後退し、ブロックをドラッグする *取得* となる）。
- **スライディングタイルのパリティ：** N×Mのスライディングパズルのタイルをランダムに配置すると、ちょうど半分の確率で解けないボードが生成される。空白の目標位置が右下角の場合、*逆転数*（行ごとに読み、空白を無視した数字タイルの順番が間違っているペアの数）を数える。奇数幅：インバージョンが偶数であれば解ける。偶数幅：インバージョンに加えて、空白の行を下から数えて（1 = 最下行）加算した結果が奇数であれば解ける。シャッフルが失敗した場合、任意の2つの数字タイルを交換してパリティを反転させる。
- 各レベルにシードと意図された難易度をタグ付けし、進行曲線を調整可能にし、不良レベルを再現・修正できるようにする。

## 8. 入力ロックと表示

ボードモデルは即座に解決され、アニメーションはその解決プロセスを時間軸に沿って再生する。**ボードが安定するまで入力をロックする** これにより、プレイヤーが中間のカスケードボード上で行動できないようにする。視覚表現は、解決プロセスによって生じる状態変化のシーケンス（クリア/落下/スポーンのリスト）から導く。半更新されたボードを再読み込みするのではなく。
