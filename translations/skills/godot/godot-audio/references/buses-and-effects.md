<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# オーディオバスとエフェクトの参照 (Godot 4.7)

`godot-audio`の深さ補助。

## バスレイアウト

バスはエディタの**音声**パネル（下部ドック）で構成され、バスレイアウトリソースとして保存される（`default_bus_layout.tres`がデフォルト；プロジェクト設定 > 音声で設定）。

- **マスター**は常に存在し、最終出力となります。他のすべてのバスはマスター（または**送信**を介して別のバス）にルートされます。
- `Music`、`SFX`、`UI`、`Ambience` といったバスを追加。各プレイヤーノードの `bus` を設定して、バスにルートを設定する。
- バスごとに：**音量 (dB)**, **ミュート**, **ソロ**, **エフェクトのバイパス**、およびその連鎖効果。

## AudioServer API

```gdscript
var i := AudioServer.get_bus_index("Music")
AudioServer.set_bus_volume_db(i, linear_to_db(0.8))
AudioServer.set_bus_volume_linear(i, 0.8)    # same thing, converts for you
AudioServer.set_bus_mute(i, true)
AudioServer.set_bus_solo(i, true)
AudioServer.get_bus_count()
AudioServer.add_bus(at_position)              # runtime bus creation
AudioServer.set_bus_send(i, "Master")
AudioServer.add_bus_effect(i, AudioEffectReverb.new())
AudioServer.get_bus_effect(i, effect_idx)
AudioServer.set_bus_effect_enabled(i, effect_idx, false)
AudioServer.get_output_latency()
AudioServer.get_time_since_last_mix()
```

音量補助関数: `linear_to_db(linear)` と `db_to_linear(db)`。

## エフェクト

バスに `AudioEffect*` リソースを追加（エディタまたは `add_bus_effect` で）：

- `AudioEffectReverb`, `AudioEffectDelay`, `AudioEffectChorus`, `AudioEffectDistortion`.
- `AudioEffectEQ6/EQ10/EQ21`, `AudioEffectLowPassFilter`, `AudioEffectHighPassFilter`.
- `AudioEffectCompressor`、`AudioEffectHardLimiter`（マスタリング用；古い `AudioEffectLimiter` は非推奨）。
- `AudioEffectPitchShift`、`AudioEffectSpectrumAnalyzer`（ビジュアライザーやビート検出用）。
- `AudioEffectCapture` / `AudioEffectRecord`（バス出力の読み取り／記録）。

## サイドチェーンドッキング（音楽が対話やSFXの下に落ちる）

1. 音楽を`Music`バスに載せ、`AudioEffectCompressor`を追加する。
2. コンプレッサーの設定  **サイドチェイン**バスへ、うるささがダッキングを引き起こすべきである(e.g. `Voice`) いつ  `Voice`大きいと、圧縮機が低くなる `Music`.
3. しきい値／比率／アタック／リリースを調整し、自然なディップと回復を実現する。

## ポリフォニーとインタラクティブな音楽

- `AudioStreamPolyphonic` — 1人のプレイヤーが複数の重なり合うストリームを再生できる；`get_stream_playback()`から`AudioStreamPlaybackPolyphonic`を取得し、`play_stream(...)`を呼び出す。
- `AudioStreamInteractive` — セクション間の切り替えをトリガーで制御するためのクリップとトランジションを定義（4.3以降）。`AudioStreamSynchronized`は複数のステムを重ねて再生し、`AudioStreamPlaylist`はストリームのリストを順番またはシャッフルで再生する。
- `AudioStreamRandomizer` — 各再生時にランダムなストリーム/ピッチを選択（足音に最適）。

## 位置情報音声（2D／3D）

- `AudioStreamPlayer2D`: `max_distance`, `attenuation`, `panning_strength`, `area_mask`. 4.7以降、`area_mask`は位置ベースのプレイヤーで`0`にデフォルトするため、`Area2D`/`Area3D`のオーディオバスオーバーライドは、プレイヤーのマスクにレイヤーをチェックするまで無視される。現在の`AudioListener2D`がなければ、聴取ポイントは画面中央となる；`make_current()`を追加し、別の場所から聴取できるようになる。
- `AudioStreamPlayer3D`: `unit_size`, `max_distance`,  `attenuation_model`(逆/逆四角/ログ/非機能) `panning_strength`プレイヤーまたはカメラを介してドップラー。 A  `Camera3D`デフォルトのリスナーとして機能します。  `AudioListener3D`オーバーライドする。

## プロシージャル／生成音声

`AudioStreamGenerator` + `AudioStreamGeneratorPlayback.push_frame(Vector2)` により、合成用の原始ステレオサンプルを送信できる。`mix_rate`と`buffer_length`を設定し、`_process`でバッファを常に満たすようにする。

## ビートに同期するレシピ

```gdscript
const BPM := 120.0
var sec_per_beat := 60.0 / BPM
var last_beat := -1

func _process(_d: float) -> void:
    var t := music.get_playback_position() + AudioServer.get_time_since_last_mix() \
             - AudioServer.get_output_latency()
    var beat := int(t / sec_per_beat)
    if beat != last_beat:
        last_beat = beat
        _on_beat(beat)        # spawn, flash, or step a rhythm here
```
