<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# アダプティブ(ダイナミック)音楽

コンテンツ：
1. 垂直レイヤリング（ステム、`AudioStreamSynchronized`）
2. 水平方向のリシーケンス（バー量子化されたスイッチ、`AudioStreamInteractive`、遷移タイプ）
3. ゲームプレイを濃紗度(スムーシングとヒステリシス)にマッピングする
4. 実用的な注意点（音声時計、ループポイント、ミドルウェア、予算）

ゲームプレイに応じて音楽が変化し、1トラックをループするのではなく、2つの技術が主導し、それらが組み合わさる

- **垂直方向のレイヤリング（再オーケストレーション）** — 多くのステム（ドラム、ベース、メロディ、緊張パッド）が同期して再生され、レイヤーの強度を変化させるためにフェードイン／フェードアウトを行うことで、根本的なループを変更せずに強度を調整できる。これはすべてのレイヤーが同じタイムラインを共有しているため、スムーズである。
- **水平方向のリシーケンス**— 楽曲はセグメント(イントロ、ループA、ループB、戦闘、アウトロ)に分かれており、次にどのセグメントが再生されるかを切り替え、音楽の境界(バー/フレーズ)で遷移することで、変化がビートに着地する。

## 垂直方向のレイヤリング

すべてのレイヤーは同じ長さで同時に開始され、音量のみが変化する

```gdscript
# Keep N stem players in sync (same position), and fade volumes by intensity.
var layers := { "base": p_base, "drums": p_drums, "tension": p_tension }

func start_layers() -> void:
    for p in layers.values():
        p.volume_db = -80.0       # start silent
        p.play()                  # all begin together -> stay sample-aligned
    layers["base"].volume_db = 0.0

func set_intensity(level: int) -> void:   # 0 calm .. 2 combat
    _fade(layers["drums"],   0.0 if level >= 1 else -80.0)
    _fade(layers["tension"], 0.0 if level >= 2 else -80.0)

func _fade(p, target_db: float, t := 0.8) -> void:
    create_tween().tween_property(p, "volume_db", target_db, t)
```

ヒント：作者は同じBPM/長さでステムを生成し、揃えられたバウンスを実現します。約0.5～1.5秒のフェードは音楽的で、即時切断は機械的です。レイヤーが再起動しないので、強度はいつでも変更可能であり、同期を失うことはありません。

Godot4.7 には以下の組み込み機能があります:  `AudioStreamSynchronized`1人のプレイヤーで同時に開始するサブストリームは最大32回まで保持します。  `set_sync_stream_volume(index, volume_db)`レイヤーをフェードします。 茎がサンプルで一致したままである必要がある場合は、複数のプレーヤーよりも優先してください。

## 水平方向のリシーケンス

安全な音楽的ポイントでセグメントを切り替えることで、トランジションが突然ではないようにする

```gdscript
# Request a section change; apply it only at the next bar boundary.
var pending_section := ""
var _last_bar := -1
const BPM := 120.0
const BEATS_PER_BAR := 4
const SEC_PER_BAR := 60.0 / BPM * BEATS_PER_BAR

func request_section(section: String) -> void:
    pending_section = section     # don't switch mid-bar; queue it

func _process(_dt: float) -> void:
    var bar := int(song_time() / SEC_PER_BAR)   # song_time(): see the beat-sync pattern in SKILL.md
    if bar != _last_bar:
        _last_bar = bar
        if pending_section != "":
            crossfade_to(pending_section, 0.2)   # short crossfade across the seam
            pending_section = ""
```

`_process`は最初のフレーム後に境界を認識するため、このスイッチが1フレーム遅れて動作します。Godot 4.7の`AudioStreamInteractive`はオーディオスレッド内でスイッチを実行します：クリップを追加し、各クリップのOgg VorbisまたはMP3ストリーム（`AudioStreamWAV`にはビートデータがありません）に`bpm`/`bar_beats`を設定し、`add_transition(from, to, TRANSITION_FROM_TIME_NEXT_BAR, ...)`で遷移を定義し、プレイヤーに対して`get_stream_playback().switch_to_clip_by_name(&"combat")`を呼び出します。

トランジションの戦略は、精度が増す順に概ね以下の通り：

- **即時クロスフェード**— ボリュームの簡単なブレンド。低リスクな変化にも効果があります。
- **量子化された切り替え**— 次の拍動/バー/フレーズを待ってから、切り替えます。 「時間内に保存する」音楽のデフォルト設定。
- **トランジションセグメント** — A→B を音楽的につなぐ短いブリッジクリップ。
- **ストンガー** — イベント（ボス登場、秘密発見など）にレイヤーされる一時的な音楽アクセント。ループを変更しない。

## ゲームプレイを強度にマッピング

強度値をそのままのイベントではなく、滑らかな強度値から音楽を動かす

```gdscript
# Combine signals into 0..1, smooth it, then map to layers/sections with hysteresis.
var intensity := 0.0

func intensity_from_state(enemies_near: int, player_hp01: float, dt: float) -> float:
    var raw := clampf(enemies_near / 5.0, 0.0, 1.0) * (1.0 - 0.4 * player_hp01)
    # Frame-rate-independent smoothing; a fixed lerp(…, 0.05) per frame would settle
    # twice as fast at 120 FPS as at 60.
    intensity = lerpf(intensity, raw, 1.0 - exp(-3.0 * dt))
    return intensity

# Hysteresis: require crossing different thresholds up vs down so the music
# doesn't oscillate when intensity hovers at a boundary.
func level_from_intensity(i: float, current: int) -> int:
    if current < 1 and i > 0.6: return 1
    if current >= 1 and i < 0.4: return 0
    return current
```

## 実用的な注意点

- **オーディオクロックからタイミングを決定** ではなく、フレーム差ではなく、出力遅延を考慮してスケジュールを行う。
- **ループポイント** はサンプル精度でなければならない。ギャップやクリックがシームを暴露する。作者はバーの境界に到達した際にループを確認し、巻き戻しをテストする。
- **ミドルウェア** (FMOD, Wwise) はレイヤー、量子化された遷移、パラメータ駆動型の強度を本質的に実装しているため、音楽システムが数本のステムやセグメントを超えるようになる場合に活用すべきである。
- **予算**：複数のステムが同時に動作すると、声帯とメモリを消費するため、長時間の音楽をストリーミングする際は、低性能ターゲット向けにステムの数を控えめにすべきである。
