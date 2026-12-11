<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# AnimationTree と Tween の参照 (Godot 4.7)

`godot-animation`の深さ補助。

コンテンツ：AnimationPlayer の基本；AnimationTree のノード；ルートモーション；AnimatedSprite2D（スプライトシート）；Tween (create_tween) の詳細。

## AnimationPlayer の基本

- エディタのアニメーションパネルに作者がカットを記録；各カットはノードのプロパティを時間軸に沿ってキーする。
- トラックタイプ：**プロパティ**（最も一般的）、**3D 位置／回転／スケール**、**ブレンドシェイプ**、**メソッドを呼び出す**（キーフレームで関数を呼び出す）、**ベジェ曲線**（曲線値）、**オーディオ再生**、**アニメーション再生**（別のAnimationPlayerのクリップを再生）。
- 再生：`play("name")`, `play_backwards("name")`, `stop()`, `pause()`, `seek(time, true)`, `speed_scale`, `queue("next")`.
- シグナル：`animation_finished(name)`, `animation_started(name)`, `current_animation_changed(name)`.
- パネルでクリップのループモードを設定（なし／線形／ピングポング）

**メソッドトラックを呼び出す**がキーされたノードに関数を呼び出す——攻撃フレームに正確にヒットボックスをスポーンさせるのに最適です。シグナルトラックは存在しません：フレームでシグナルを発行するには、そのシグナルを発行するメソッドをキーしてください。メソッドキーは、エディタでアニメーションをプレビューするときに実行されません（安全規則のため）、実際のゲームでテストしてください。

## AnimationTree のノード

`AnimationTree.tree_root` を次のいずれかに設定：

- `AnimationNodeStateMachine` — 名前付き状態と遷移を備えたもので、再生オブジェクト（下記の最初の例）によって駆動されます。遷移は**即時**、**同期**、または**終了時**に設定され、**進捗条件**（設定したブール値）または進捗式で制御されます。
- `AnimationNodeBlendSpace1D`/  `BlendSpace2D`— クリップをポイントに設置する。設定  `"parameters/blend_position"`ブレンド空間が根であるとき、または  `"parameters/<name>/blend_position"`名前の付けられた子供向け(e.g. 指向性移動)。
- `AnimationNodeBlendTree` — ブレンド／加算／ワンショットノードのグラフで、名前付き出力を持つ。
- `AnimationNodeOneShot` — ベースアニメーション上の一時的な (e.g. ヒット反応) を発火する

```gdscript
func drive_tree(tree: AnimationTree) -> void:
    var sm: AnimationNodeStateMachinePlayback = tree.get("parameters/playback")
    sm.travel("attack")          # finds a path through transitions to "attack"
    sm.start("idle")             # jump immediately, ignoring transitions
    print(sm.get_current_node()) # current state name
    tree.set("parameters/conditions/is_dead", true)   # an advance condition
    # A OneShot node named "Shot" inside a blend tree:
    tree.set("parameters/Shot/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
```

パラメータパスは `"parameters/"` から始まり、パスに沿って各名前付き子要素とプロパティを追加する。ルート自体には名前を付けない：ルートのブレンド位置は `"parameters/blend_position"`；ルートのステートマシン再生は `"parameters/playback"` である

## ルートモーション

キャラクターをスケルトンで移動させるアニメーションの場合：`AnimationTree.root_motion_track` にモーショントラックを設定し、各物理フレームで `tree.get_root_motion_position()`（および回転）をボディに適用する。これはカーニバルやアニメーション駆動型の移動に有効である

## AnimatedSprite2D (スプライトシート)

```gdscript
@onready var spr: AnimatedSprite2D = $AnimatedSprite2D   # uses a SpriteFrames resource

func face(dir: float) -> void:
    spr.flip_h = dir < 0.0
    spr.play("walk")          # animation names defined in the SpriteFrames editor
    # spr.frame, spr.speed_scale, signal animation_finished, frame_changed
```

`SpriteFrames` は名前付きアニメーションを保持しており、各アニメーションは FPS とループフラグをもつテクスチャフレームのリストである。あるいは、`AnimationPlayer` におけるキーフレーム `frame` / `region_rect` を使用する

## Tween (create_tween) の詳細

```gdscript
var tw := create_tween()
tw.tween_property(obj, "position", target, 0.5)        # interpolate a property
tw.tween_property(obj, "modulate:a", 0.0, 0.3)         # sub-property
tw.tween_interval(0.2)                                 # wait
tw.tween_callback(func(): print("done"))               # call a function
tw.tween_method(_set_progress, 0.0, 1.0, 1.0)          # call setter over time
tw.tween_await(dialog.closed).set_timeout(5.0)         # 4.7+: pause until a signal fires

tw.set_parallel(true)        # subsequent tweens run together (default is sequential)
tw.set_loops(3)              # repeat (0 = infinite)
tw.set_trans(Tween.TRANS_SINE)
tw.set_ease(Tween.EASE_IN_OUT)
await tw.finished            # signal when complete
tw.kill()                    # cancel early
```

トランジション：`TRANS_LINEAR/SINE/QUINT/QUART/QUAD/EXPO/ELASTIC/CUBIC/CIRC/BOUNCE/BACK/SPRING`。エイズ：`EASE_IN/OUT/IN_OUT/OUT_IN`。返された `PropertyTweener` にチェーンメソッドを適用：`.set_delay(0.1)`、`.from(start)`、`.from_current()`、`.as_relative()`

`Node.create_tween()` はTweenをそのノードにバインドする：ノードがツリー外にある間は停止し、ノードが解放されたときには終了する。`get_tree().create_tween()` はバインドされていないTweenを生成し、ノードの状態に関わらず常に実行される

`tween_await(signal)` (4.7+) はシグナルが発行されるまでシーケンスを保持する — キャットシーンや対話に有効。返された `AwaitTweener` に `set_timeout(seconds)` を適用することで、シグナルが来ない場合でもTweenが継続される
