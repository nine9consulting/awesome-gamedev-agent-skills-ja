<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# オーディオデザイン

ゲーム音声はミキシンググラフと音楽システムの組み合わせ。すべての音は設定スライダーとドックに作用する小さなバスセットに流入し、音楽はレイヤーとセグメントを介して再生され、1つのループではなく複数のループで反応する。このスキルがその決定を所有している；`godot-audio`、UnityのAudioMixerまたはFMOD/Wwiseが提供するAPI。

## 使いどころ

- バスのレイアウトを設計し、音量スライダー、グループ効果、および音量目標を設定する。
- 声や大きな衝撃に応じて音楽とアンビエンスを下げること。
- 適応型音楽、SFXの変動、またはビート量子化されたゲームプレイを構築。

**このスキルではない：**Godotノード、バス、ストリーム  API質問は `godot-audio`設定メニューのレイアウトは、 `game-ui-ux`ヒット音から音を誘発するのが通る `game-feel`フィードバックバンドル。

## 作業手順

1. **インベントリを最初に設計する。** をすべてリストアップし、`AudioSource` およびその出力するバスまたはミキサーグループを記録；マスターまたはグループが設定されていないものはスライダーを無視する。
2. **バスのレイアウトを構成する。**: `Master ← Music ← MusicDuck`, `SFX`, `Ambience`, `UI`, `Voice`. スライダーはバスゲインにマッピングされ、各クリップのボリュームは手動で設定されない。
3. **スライダーをデシベルにマップする。**: 0..1 のスライダーを二乗し、`linear_to_db` で変換し、0 ではミュートする。
4. **ヘッドホン余裕と音量目標を設定する。**: 最大ピークが -1 dBTP 以下であり、コンソール／PC 用のテレビやスピーカー向けには統合された音量が -24 LUFS（±2）で、手動およびモバイル向けには -18 LUFS（±2）である。ストリーミング音楽のターゲット（例：-14 LUFS）はゲーム用のターゲットではない。
5. **音を下げること。** 音声を声に側チェーン圧縮または専用のダックバスを用いて制御するか、別途用意されたダックバスをトゥイニングする。
6. **音楽を適応させる。**: 強度を垂直に、バー線で切り替わる水平セグメントを用いて状態変化を表現し、一時的なイベントにはストンガーを用いる（参照を参照）。
7. **繰り返されるSFXを変化させる。** とサンプルプールおよび小さなピッチとボリュームオフセット。
8. **測定し、実際に聴く。** 代表的な2〜5分のセッションを録音し、メーターを確認する。
   - Godot: `xvfb-run -a godot --path . --write-movie capture.avi --fixed-fps 60 --quit-after 9000` (レンダラーが必要；Movie Maker では `--headless` でクラッシュする)。他のエンジン：ユーザーにゲームの出力を WAV に記録させ、パスを共有してもらう。
   - `ffmpeg -hide_banner -nostats -i capture.avi -vn -af ebur128=peak=true:framelog=quiet -f null -` は統合音量 (`I:`) と真ピーク (`Peak:`) を表示する。ステップ4と比較する。
   - 次に、ユーザーにヘッドフォンとスピーカーで聴き、ダンピングが聞こえてもパッキングが聞こえないか、そして音楽のトランジションがビートに合っているかを報告してもらуйください。

## パターン

スニペットは Godot 4.7 GDScript；Unity 6.3 LTS およびミドルウェアの相当物はそれぞれのスニペットに続く。

### 1. バスルーティングとスライダーからゲインへのマッピング

```gdscript
# Route sounds to named buses; control GROUPS, not individual clips.
sfx_player.bus = &"SFX"
music_player.bus = &"Music"

# Map a 0..1 settings slider to bus gain. Squaring the slider first spreads the
# audible change over the whole travel; a raw linear-amplitude slider puts most of
# the change in the bottom fifth.
func set_bus_volume(bus_name: StringName, slider01: float) -> void:
    var idx := AudioServer.get_bus_index(bus_name)
    var gain := clampf(slider01, 0.0, 1.0)
    AudioServer.set_bus_mute(idx, gain <= 0.0)             # true silence at 0
    AudioServer.set_bus_volume_linear(idx, gain * gain)    # = set_bus_volume_db(idx, linear_to_db(gain * gain))
# WRONG: AudioServer.set_bus_volume_db(idx, slider01): "0.5" is +0.5 dB (no audible
# change) and 0 is 0 dB (full volume).
```

Unity 6.3 LTS：グループの音量をミキサーのパラメータとして公開し、`mixer.SetFloat("MusicVolume", 20f * Mathf.Log10(Mathf.Max(gain * gain, 0.0001f)))`（ミキサーのフロアは -80 dB）を行う。出力グループが空の `AudioSource` はミキサーグループの外に存在するため、カテゴリスライダーまたはスナップショットが影響しない。すべてのソースをルートする。

### 2. サイドチェインによるダンピング（音楽が声の下に落ちる）

音楽バスに設置された圧縮器で、声バスにキーを設定し、対話が再生される間は音楽を下げ、その後解放する。初期値：声信号のしきい値は約 -30 dB、比率は 4:1 から 8:-1、攻撃は効果が許容する範囲でできるだけ速い（最大約 10 ms）、解放は 300-500 ms。

```gdscript
# Godot 4.7: AudioEffectCompressor reads its sidechain bus for threshold detection.
func _ready() -> void:
    var duck := AudioEffectCompressor.new()
    duck.sidechain = &"Voice"      # the bus that triggers the dip
    duck.threshold = -30.0         # dB, range -60..0
    duck.ratio = 8.0               # range 1..48
    duck.attack_us = 2000.0        # MICROseconds, range 20..2000 (2 ms is the maximum)
    duck.release_ms = 400.0        # milliseconds, range 20..2000
    AudioServer.add_bus_effect(AudioServer.get_bus_index(&"Music"), duck)

# No-compressor alternative: tween a dedicated "MusicDuck" bus that sits between
# Music and Master, so ducking never overwrites the player's Music slider.
func duck_music(active: bool) -> void:
    var idx := AudioServer.get_bus_index(&"MusicDuck")
    var from := AudioServer.get_bus_volume_db(idx)
    var to := -12.0 if active else 0.0
    create_tween().tween_method(
        func(db: float) -> void: AudioServer.set_bus_volume_db(idx, db), from, to, 0.25)
```

Unity 6.3 LTS: 音楽グループに **ダンピング音量** エフェクト、声グループに **送信** エフェクトを追加し、そのターゲットを設定する。FMOD スタディオおよびWwiseではバスに側チェーン／自動ダックが存在するため、既にミドルウェアを使用している場合は、スクリプトによるトゥイニングよりも優先する。

### 3. SFX の変化（「マシンガン」リピートを終了）

```gdscript
# Godot 4.7: AudioStreamRandomizer picks a take (no immediate repeats by default)
# and randomizes pitch and volume on every play. No per-shot node allocation.
func make_footsteps(samples: Array[AudioStream]) -> void:
    var rnd := AudioStreamRandomizer.new()
    for s in samples:
        rnd.add_stream(-1, s)                 # -1 appends; optional third arg = weight
    rnd.random_pitch_semitones = 1.0          # up to +/-1 semitone (about 6%)
    rnd.random_volume_offset_db = 2.0         # up to +/-2 dB
    $Footsteps.stream = rnd
    $Footsteps.max_polyphony = 4              # overlapping steps without new players
```

Unity 6.3 LTS: タイムラインを **オーディオランダムコンテナ** アセット（ランダムまたはシャッフル再生、繰り返しを避ける、音量およびピッチのランダム化）に配置し、`AudioSource` のオーディオリソースに割り当てる（`AudioSource.resource`）。各 `Play()` が新しいタイムラインを選択する。完全なスクリプト制御が必要な場合は、クリップの配列を保持し、前回と異なるものを選択し、`pitch` を小さな範囲で設定し、プールされた `AudioSource` に対して `PlayOneShot` を呼び出す。

### 4. ビート同期イベント（音楽グリッドに量子化）

```gdscript
# Schedule gameplay/visuals on musical time, not frame time, so they land on beat.
const BPM := 120.0
const SECONDS_PER_BEAT := 60.0 / BPM

# What the player HEARS now: playback position, plus time since the last mix
# (the position only updates once per mixed chunk), minus output latency.
func song_time() -> float:
    return ($Music.get_playback_position() + AudioServer.get_time_since_last_mix()
            - AudioServer.get_output_latency())

func current_beat() -> int:
    return floori(song_time() / SECONDS_PER_BEAT)  # negative means beat 0 is not audible yet

# Quantize an action to the NEXT beat boundary instead of firing immediately.
func time_until_next_beat() -> float:
    var time := song_time()
    if time < 0.0:
        return -time                             # pre-roll: wait for the first audible beat
    return SECONDS_PER_BEAT - fposmod(time, SECONDS_PER_BEAT)
# At an exact non-negative beat boundary, NEXT means one full beat later.
```

Unity 6.3 LTS：`AudioSettings.dspTime` を読み取り、`AudioSource.PlayScheduled(dspTime)` でサンプル精度の開始をスケジュールする。

## 注意事項

- **スライダー値を dB として使用。** `set_bus_volume_db(idx, 0.5)` は +0.5 dB であり、0 はフルボリュームである。スライダーを変換し、まず平方または立方する：線形振幅スライダーはほとんどすべての範囲で変化が少なく、最後に急激に減少する。
- **ミックスをバイパスするソース** 出力が空の Unity `AudioSource` または Godot プレイヤーが `Master` に残っている場合、カテゴリスライダーおよびスナップショットを無視する。
- **スライダーの操作を上書きするダンピング** ミュージックバスを0にTweenし、dBはその設定を破棄する。ミュージックとマスターの間にある別バスをダックする、またはコンプレッサーを使用する。
- **Godot `attack_us` はマイクロ秒** (20-2000)、一方で`release_ms`はミリ秒である；10 という値は 10 µs を意味し、10 msではない。
- **ポンプ操作。** リリースが速いまたは比が大きいと、各行の後に音が呼吸のように聞こえる。リリース時間を長く（30及500 ms）または比を下げる。
- **マスターをクリップ。** 合計された音が0dBFSを越え、歪む。余裕を確保し、マスターにリミターやを設けるのは安全網であり、ミキサーではない。
- **フレームタイムによるビート同期** は数秒以内にずれてしまう。再生位置に加え、最後のミックスまでの時間から出力遅延を引く（Unity：`AudioSettings.dspTime` および `PlayScheduled`）。
- **複数プレイヤーが開始したステム** が長期間のループで離れていく。1つの同期ストリーム（Godot `AudioStreamSynchronized`）またはミドルウェアを使用する。
- **バー量子化されたスイッチが `AudioStreamWAV` に設定されている** 量化を行わない：Ogg Vorbis およびMP3ストリームのみが`bpm`および`bar_beats`を携帯し、`AudioStreamInteractive`を提供する。
- **制限なしのワンショットプレイヤー** が漏れ、スタックする。`max_polyphony`、ランダム化ストリーム、またはプールを使用し、`finished` で解放する。
- **エディタ内で測定** だけのメーター。エディターメーターはバスごとのピーク値を表示しており、セッション全体の統合音量を示さない；ステップ8の通り、キャプチャをメーターで測定する。

## 参考資料

- `references/adaptive-music.md`: レイヤードまたはセグメント化された音楽の構築時に読み込まれる（ステム同期、バー量子化されたスイッチ、`AudioStreamSynchronized`、`AudioStreamInteractive`、ストンガーや強度値にヒステリシスを含む）。

## 関連 Skills

- `godot-audio`: Godotプレイヤー、バス、エフェクトおよびインポート設定。
- `game-feel`: インパクト音をトリガーするフィードバックバンドル。
- `game-ui-ux`: ボリュームスライダーを保持する設定画面。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- loudness targets: Sony ASWG-R001 v1.10 (August 2013), -24 (±2) LKFS home, -18 (±2) LKFS portable かつ true peak は -1 を超えない dBTP、ITU-R BS.1770 で測定。Sony は PDF をホストしていない；コピーは https://gameaudiopodcast.com/ASWG-R001.pdf にあり、要約は
  https://audiomediainternational.com/mobile-loudness-an-adaptive-approach.
- Godot 4.7: `AudioServer.set_bus_volume_linear`, `AudioEffectCompressor.sidechain`/`attack_us`/ `release_ms`, `AudioStreamRandomizer`, `AudioStreamSynchronized` (`MAX_STREAMS` = 32), `AudioStreamInteractive` で `TRANSITION_FROM_TIME_NEXT_BAR`；`bpm`/`bar_beats` は `AudioStreamOggVorbis` および `AudioStreamMP3` にのみ存在（Godot 4.7.2 クラスリファレンス）。`--headless` における Movie Maker はローカル 4.7.2 テスト中にクラッシュしたが、`xvfb-run` では正常に動作した。
- Unity 6.3 LTS: Audio Random Container は `AudioSource.resource` で割り当て；ミキサーのフロア -80 dB；`AudioSettings.dspTime` と `AudioSource.PlayScheduled`。
- ffmpeg `ebur128` フィルタで `peak=true` が BS.1770 統合loudnessおよびtrue peakを報告（https://ffmpeg.org/ffmpeg-filters.html#ebur128）；ffmpeg 6.1 でテスト。
