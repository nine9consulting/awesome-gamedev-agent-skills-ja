<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot 音声 (4.x)

音声をGodotのプレイヤーノードおよび`AudioServer`を通じて再生・ルーティング・制御し、バス接続をヘッドレスチェックで検証します。ターゲットは**Godot 4.7**であり、まず`config/features`を`project.godot`で確認します。

## 作業手順

1. **バスのレイアウトをまず確認してください。** は `audio/buses/default_bus_layout` が指定するファイル（デフォルトは `res://default_bus_layout.tres`）に存在します。各 `bus/N/name` はバスです。シーンやコード内のバス名は、それと正確に一致しなければなりません。
2. **ノードを選択してください。** `AudioStreamPlayer` を音楽、UI およびグローバル SFX に使用；`AudioStreamPlayer2D`/`3D` は距離やパンが重要な場合に使用します。
3. **すべてのプレイヤーに対してルーティングを行います。** を `bus` を設定することで（たとえば `&"SFX"`）。バスを追加するには、レイアウトファイル、オーディオドック、または `AudioServer.add_bus()` で実行時に行います。
4. **音量はデシベルで表されます。** 0〜1スライダーの場合は、プレイヤー側の `volume_linear` および `AudioServer.set_bus_volume_linear()` を使用し、自動的に変換します。
5. **ループはインポート設定です。** ループは `.ogg`/`.mp3`/`.wav` のインポート（または `AudioStreamWAV.loop_mode`）に設定し、プレイヤーに設定しないでください。
6. **フィニッシュ前に確認する**（パスはこのスキルフォルダに対して相対的）：
   - `godot --headless --path <project> --script <this skill>/assets/check_audio_buses.gd` を実行する。実際のバス構成が読み込まれ、定義されていない `bus = "..."` または `get_bus_index("...")` の名前に対してすべて失敗する。ファイル名と行番号を表示する。
   - `godot-nodes-scenes` がインストールされている場合、`python3 ../godot-nodes-scenes/scripts/check_godot_project.py <project>` を実行して、定義されていないストリームファイルを検出する。
   - 再生ロジックはヘッドレスでテスト可能：Dummyドライバーがリアルタイムで再生されるため、`playing`、`get_playback_position()`、`finished` が正しく動作する（実行環境については `godot-gdscript-headless-testing` を参照）。ただし、音量やミックスは確認できない：ユーザーに聴かせ、音量、クリップ、聴こえない音などすべてを報告してもらう。

## パターン

### 1. 一度だけ実行される SFX で重なりが可能

```gdscript
@onready var sfx: AudioStreamPlayer = $Sfx   # stream assigned in the scene

func _ready() -> void:
    sfx.max_polyphony = 4                      # default 1: a retrigger cuts the last play

func play_hit() -> void:
    sfx.pitch_scale = randf_range(0.95, 1.05)
    sfx.play()
```

多くのバリエーションでは、コードではなく `AudioStreamRandomizer` をストリームとして使用する

### 2. バスにVolumeスライダーとミュート機能

```gdscript
func set_bus_volume(bus_name: StringName, value_0_to_1: float) -> void:
    var bus := AudioServer.get_bus_index(bus_name)
    if bus == -1:
        push_error("No audio bus named %s" % bus_name)
        return
    AudioServer.set_bus_mute(bus, value_0_to_1 <= 0.0)   # mute at 0 instead of -inf dB
    if value_0_to_1 > 0.0:
        AudioServer.set_bus_volume_linear(bus, value_0_to_1)
```

### 3. 2つの音楽プレイヤー間のクロスフェード

```gdscript
@onready var a: AudioStreamPlayer = $MusicA
@onready var b: AudioStreamPlayer = $MusicB

func crossfade_to(stream: AudioStream, secs := 1.5) -> void:
    b.stream = stream
    b.volume_db = -40.0
    b.play()
    var tw := create_tween().set_parallel(true)
    tw.tween_property(a, "volume_db", -40.0, secs)
    tw.tween_property(b, "volume_db", 0.0, secs)
    tw.chain().tween_callback(a.stop)   # bound to the old player now
    var old := a
    a = b
    b = old
```

### 4. 曲時間によるビート同期

```gdscript
@onready var music: AudioStreamPlayer = $Music

func song_time() -> float:
    # playback position only updates once per mix; add the time since then, minus latency.
    return music.get_playback_position() + AudioServer.get_time_since_last_mix() \
        - AudioServer.get_output_latency()
```

ビートタイムと `song_time()` を比較；`audio-design` は量子化およびプレルをカバー

## 注意事項

- **マスターに音が再生され、そのバスの音量を無視します。** → その `bus` 名前が存在しません。Godot はエラーなくマスターバスにフォールバックし、`player.bus` を読み戻すと `Master` が返され、`get_bus_index()` は -1 を返します（後の `AudioServer` 呼び出しで -1 は範囲外エラーを発生させます）。バスチェックを実行してください。
- **半分の体積でもまだ音が大きすぎる** → `volume_db = 0.5` は +0.5 dB。線形ヘルパーまたは`linear_to_db()`を使用する。
- **フェードアウト後に静音となった後の NaN または音量が停止** → `linear_to_db(0.0)` は `-inf` であり、`set_bus_volume_linear(bus, 0.0)` には `-inf` も保存されている。パターン2のようにゼロでミュートする。
- **急激な SFX の切り替えが互いに遮断** → `max_polyphony` のデフォルト値は 1 に設定されている.
- **音楽がループしない** → ループはインポート設定でオフまたは`loop_mode`。
- **3D音声が無音** → 現在の`Camera3D`または`AudioListener3D`が存在しない、`max_distance`が小さすぎる、または`unit_size`がシーンのスケールに合わない。
- **Area2D / Area3D のリバーブバスオーバーライドは無効（4.7+）** → 位置情報を持つプレイヤーの `area_mask` は、現在 0 にデフォルト設定されている。プレイヤーの `area_mask` にエリアのレイヤーをチェックする。
- **ビート同期された視覚がずれたりジャッジしたりする** → `get_playback_position()` は1つのミックスチャンクごとに1ステップ進む。パターン4を使用する。ヘッドレス実行では出力遅延が0と報告されるため、実際のデバイスで遅延を調整する。
- **バス効果、リバーブ、ドッペル、または AudioStreamGenerator はWebビルドでのみ静音のみ** → 4.3 以降、Web 出力ではブラウザの Web Audio API（「サンプル」再生）を使用し、それらをスキップする。プレイヤーの `playback_type` を Stream に設定するか、プロジェクト全体の `audio/general/default_playback_type.web` を Stream に設定することで対応できるが、遅延が増える。

## 参考資料

- `references/buses-and-effects.md` を参照してレイアウトファイル形式、完全な `AudioServer` API、効果リスト、サイドチェーン圧縮、`AudioStreamPolyphonic`、`AudioStreamInteractive` など、ポジショナルオーディオ設定、および `AudioStreamGenerator` を確認
- `assets/check_audio_buses.gd` はステップ6で使用されるヘッドレスバスチェックを指す

## 関連 Skills

- `audio-design`：ミックスレベル、ダッキング、アダプティブ音楽およびビート同期技術
- `godot-ui-control`: パターン2を呼び出すスライダーとトグルです。
- `godot-animation`: フェード用のツイーンです。
- `godot-gdscript-headless-testing`: CIでの再生テスト実行です。

## バージョンに関する注意

最終確認日: 2026-11-11。Godot 4.7.2版のクラスリファレンスおよび4.7.2のヘッドレス実行をもとに確認。

- Godot 4.7.2（2026年8月）が現在の安定版であり、4.8はリリース候補（RC1、2026年11月27日）。
- `volume_linear`がプレイヤーに、`AudioServer.set_bus_volume_linear()`が存在するのは4.4以降です。
- ウェブエクスポートでは、4.3以降、デフォルトでサンプル再生（ウェブオーディオAPI）を使用しています。
- 4.7で`area_mask`が`AudioStreamPlayer2D`/`3D`にデフォルトで0に変更されました（GH-107679）。
- 出典: [Godotのリリース](https://github.com/godotengine/godot/releases), [Godot 4.7 へのアップグレード](https://docs.godotengine.org/en/stable/tutorials/migrating/upgrading_to_godot_4.7.html), [オーディオバス](https://docs.godotengine.org/en/stable/tutorials/audio/audio_buses.html), [Web向けエクスポート：音声再生](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html), [AudioServer](https://docs.godotengine.org/en/stable/classes/class_audioserver.html).
