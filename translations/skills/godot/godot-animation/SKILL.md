<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot アニメーション (4.x)

Godot が期待するようにクリップ、ブレンド、ツイーンを実行し、名前と状態をヘッドレステストで確認。ターゲットは **Godot 4.7** であり、最初に `project.godot` で `config/features` を確認する。

## 作業手順

1. **1つの所有者を各プロパティに割り当てます。** `AnimationPlayer` にキーフレーム付きのクリップを格納する。アクティブな `AnimationTree` はそのクリップを再生し、トラックを所有しており、コードはそのツリーにアクセスする。`Tween` は短いコード駆動の動き（UI のポップ、フェード、一時的な動き）に使う。
2. **キャラクター：** が `AnimationPlayer` に格納されたクリップを保持し、`AnimationTree` が `anim_player` をそのへ向け、`active = true` および `AnimationNodeStateMachine` またはブレンドスペースとして `tree_root` を設定する。スプライトシート：`AnimatedSprite2D` + `SpriteFrames`、またはクリップ内のキー `frame`。
3. **ゲームプレイ状態からの移行** は入力ではなく：速度と床のチェックを毎フレーム実行し、`travel()` を呼び出し、`parameters/` パスを通じてブレンド位置を設定する。
4. **イベント：** `animation_finished` はループしないクリップに適用され、Call Method はフレーム精度でヒットや足音を追跡する。
5. **フィニッシュ前に確認する**（パスはこのスキルフォルダに対して相対的）：
   - `godot-nodes-scenes` がインストールされている場合、`.tscn` ファイルを編集した後、`python3 ../godot-nodes-scenes/scripts/check_godot_project.py <project>` を実行する必要があります。この実行は破損したリソースパスや`parent=` ノードパスをキャッチします。以下のヘッドレステストは`anim_player`をカバーしています。
   - シーンをヘッドレスで実行し、ログを確認してください。なぜなら、Godot は以下のエラー後に終了コード 0 を返します：`godot --headless --path <project> --quit-after 300 res://player.tscn > run.log 2>&1`、その後`grep -nE "SCRIPT ERROR|^ERROR:" run.log`。"アニメーションが見つかりません"、"そのようなノードが存在しません"（不良`travel()`ターゲット）および"Tweenersが開始時になし"はすべてこれに該当します。
   - `assets/test_animation_states.gd` を`res://tests/`にコピーし、コードが使用するクライップおよびステート名をリストアップし、`godot --headless --path <project> --script res://tests/test_animation_states.gd` で実行します。終了コード 0 が返された場合、すべてのクライップが存在し、ツリーがアクティブで接続されており、各ステートが到達可能であることを意味します。CI 接続：`godot-gdscript-headless-testing`.
   - タイミングや見た目が目立つ場合、ユーザーにシーンをプレイして、異常な動きやスライド、タイミングのずれなど一切の異常を報告してもらうこと。

## パターン

### 1. クlipを再生し、終了後に継続

```gdscript
@onready var anim: AnimationPlayer = $AnimationPlayer

func attack() -> void:
    anim.play("attack")                 # must not loop, or the signal never comes
    await anim.animation_finished
    anim.play("idle")
```

### 2. ステートマシン：状態間を移動

```gdscript
@onready var tree: AnimationTree = $AnimationTree
@onready var playback: AnimationNodeStateMachinePlayback = tree.get("parameters/playback")

func _physics_process(_delta: float) -> void:
    var moving := velocity.length() > 5.0
    playback.travel(&"run" if moving else &"idle")   # follows the graph's transitions
```

`travel()` は有効な遷移の最短経路を進み、`start(&"state")` はその場所に即座にジャンプします。`travel()` を毎ターン呼び出しして、すでにそのステートにいる場合でも、ステートが再起動されません。

### 3. ブレンド空間：2Dパラメータで走行方向をブレンド

```gdscript
# tree.tree_root is an AnimationNodeBlendSpace2D with idle/run points placed in it.
func update_locomotion(input_dir: Vector2) -> void:
    tree.set("parameters/blend_position", input_dir)
# If the blend space is instead a child named "Move" in a blend tree/state machine,
# its parameter is "parameters/Move/blend_position".
```

### 4. Tween: UI 要素をプッシュ

```gdscript
func pop_in(node: Control) -> void:
    node.pivot_offset_ratio = Vector2(0.5, 0.5)       # scale from the centre, even after resizes
    node.scale = Vector2.ZERO
    node.modulate.a = 0.0
    var tw := create_tween().set_parallel(true)
    tw.tween_property(node, "scale", Vector2.ONE, 0.2) \
        .set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
    tw.tween_property(node, "modulate:a", 1.0, 0.2)   # sub-property via ":"
```

## 注意事項

- **アニメーションが一切発生せず、`travel()` は何もしない** → `AnimationTree.active` が偽または`anim_player`が空または誤ったノードを指している場合。
- **`await anim.animation_finished` は返り値を返さない** → クlipがループしているため、ループしているクリップはそれを発行しません。ループしていないクリップを待つか、ループの終端にCall Methodキーを設置してください。
- **`play("run")` はクライップを再起動しない** → すでに再生中のクリップを再生すると、現在の位置から継続します。まず`stop()`または`seek(0.0, true)`を呼び出して再スタートしてください。
- **ツリーとコードの戦い** → `AnimationTree` がアクティブな間、同じクリップの`AnimationPlayer.play()`は上書きされる。状態はツリーを通じて変更される。
- **誤ったパラメータパス** → ルートパラメータは初期値として`parameters/`（`parameters/playback`、`parameters/blend_position`）を設定；名前付きの子ノードはその名前（`parameters/Move/blend_position`）を追加する。ツリーのInspectorはそれらをパラメータの下にリスト表示する。
- **`Tween (bound to ...): started with no Tweeners`** → `create_tween()` が呼び出され、そのフレームで何らかの追加が行われなかった。多くの場合、早期終了を返すブランチ内での呼び出し。ステップを追加する前にツイーンを生成する。
- **`Infinite loop detected`そして、その2人は死ぬ** → `set_loops()`（0 = 永遠）を、ステップに時間がかかるようなTweenに設定する。例えば、`tween_callback()` だけの場合。`tween_interval()` を追加する。
- **Tweenが停止** → `node.create_tween()` ノードがツリー外にある間は一時停止し、ツリーから解放されたら死滅し、`get_tree().create_tween()` はバインド解除される。Tweenは一時的なもの：各アニメーションごとに新しいものを生成し、古いものを`kill()`して、2つが競合しないようにする。
- **スケールまたは回転を2つに  `Container`子どもがすぐに元へ戻る** → コンテナの子要素のトランスフォームがリセットされる。4.7以降では`offset_transform_enabled = true`とTween`offset_transform_scale`/`_rotation`/`_position`を設定し、これらは視覚的にのみ影響する。
- **トゥイニング  `modulate`他のチャンネルを上書きする** → Tween`"modulate:a"`に変更する。
- **3.xコード** → `Tween` ノードが存在せず、`yield` も存在しない；`create_tween()` と `await anim.animation_finished` を使用する。

## 参考資料

- 読む  `references/animation-tree-and-tween.md`遷移や進化条件、ルート動作、ワンショットおよびブレンドツリーノード、コールメソッドの追跡、 `SpriteFrames`そして、完全なトゥイーン  API4.7を含む `tween_await()`.
- `assets/test_animation_states.gd`ステップ5で使用されたヘッドレステストです。

## 関連 Skills

- `godot-2d-movement`アニメーションを選択する速度と床の状態。
- `game-feel`どの緩和、スカッシュ、および使用するタイミング。
- `godot-ui-control`:  UIそのことがアニメートの2つになる。
- `godot-3d-essentials`3Dキャラクターシーンが駆動 AnimationTree.
- `godot-gdscript-headless-testing`アニメーションテストの実行 CI.

## バージョンに関する注意

最終確認日: 2026-11-30。Godot 4.7.2クラスリファレンスおよび4.7.2のヘッドレス実行による確認。

- Godot 4.7.2（2026年8月）が現在の安定版であり、4.8はリリース候補（RC1、2026年11月27日）。
- 4.7で新たに追加された `Tween.tween_await()` と `AwaitTweener.set_timeout()`、およびコントロール `offset_transform_*` プロパティ。
- `Control.pivot_offset_ratio` (パターン4) は4.6から存在する。それ以前はレイアウト後に `pivot_offset = size / 2` を設定する必要があった。
- ソース：[Godotのリリース](https://github.com/godotengine/godot/releases)、[Godot 4.7リリースページ](https://godotengine.org/releases/4.7)、[AnimationTree](https://docs.godotengine.org/en/stable/classes/class_animationtree.html)、[Tween](https://docs.godotengine.org/en/stable/classes/class_tween.html)。
