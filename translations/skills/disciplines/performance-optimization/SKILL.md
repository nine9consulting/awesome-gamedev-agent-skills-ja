<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# パフォーマンス最適化

ループ：**予算を設定し、測定し、1つのボトルネックを特定し、それを修正し、再度測定し、結果を報告する.** は通常、誤ったシステムをターゲットにしているため、プロファイラーまたはフレームタイムキャプチャがどこに時間がかかるかを示すまで何も変化しない。このスキルは、エンジン間の共通手法および繰り返される修正に該当し、以下に各エンジンのプロファイラーがリストされている。

## 使いどころ

- フレームレートが低いまたは不均一であり、または目標 (60 FPS デスクトップ、モバイルでは30または60) が達成されていない
- ハITCH：初回効果、ゲーム進行中の読み込み、周期的なGC停止、大きな戦闘.
- 最適化対象の選定、予算の設定、または CI にパフォーマンスチェックを追加

**このスキルではない：** 物理安定性 (`physics-tuning`), インストールまたはダウンロードサイズ (`unity-build-size`), ネットワーク遅延 (`roblox-networking`, `godot-multiplayer`), シェーダー数学 (`shader-programming`).

## コアワークフロー

1. **不満を数字に変える.** ターゲット FPS は予算を提供する：60 FPS は 16.67 ms、30 は 33.3 ms、120 は 8.33 ms。再現可能な最悪ケースのシーンを特定し、それを保存する（テストレベル、記録された入力、固定シード）
2. **測定する前に上限を設定する.** VSyncおよびフレームキャップは余裕を隠す：4 msフレームと15 msフレームの両方で60 FPSが表示される。Godot `--disable-vsync`（および`--max-fps 0`）；Unity `QualitySettings.vSyncCount = 0` はデスクトップで`Application.targetFrameRate = -1`が有効な場合；Unreal `r.VSync 0` および `t.MaxFPS 0`。その後、ms単位のフレーム時間の読み取りを行う。FPSではなく。
3. **ターゲットハードウェア上でリリースに近いビルドをプロファイリングする.** エディタおよびデバッグビルドはオーバーヘッドを生じ、コンパイラオプティマイゼーションをスキップする；Godotリリースエクスポート、Unity開発ビルドにプロファイラーを接続、またはUnrealの開発またはテストビルドを使用する。
4. **CPU を GPU から分離** メインスレッド、レンダリングスレッド、およびGPUの時間を比較する。フレーム時間に最も近い側がボトルネックであり、他の側を改善しても何も変わらない。
5. **最も大きなコストを解決する** で、作業量を減らす（キャッシュ、パーティションスペース、頻度を減らす）ことのほうが、熱いラインを磨くことよりも優先する。その後、以下の修正を適用する。
6. **同じシーンを同じマシン上で再測定する** 3回実行し、数値に基づいて保持または取り消す。
7. **バジェットの設定** ご各サブシステムおよびアセットごとに設定し、修正が永続的に残るようにし、エンジンが許容する範囲でCIにフレーム時間チェックを追加する。
8. **報告** シーン、ハードウェア、ビルドタイプ、前後（平均およびp95またはp9及びフレーム時間）、ボトルネックおよび修正内容を記録し、ヘッドレスまたはエディタ環境で測定されたものと、ユーザーのデバイスでまだ必要とされるものについて説明する。

## パターン

### 1. フレームバジェットの分割

```text
@60 FPS = 16.67 ms. The slower of CPU frame and GPU frame sets the frame rate.
Example sub-budgets: gameplay/scripts ~5 ms · physics ~3 ms · render submit ~4 ms · UI ~2 ms · slack.
Mobile: keep 20-30% headroom so the game survives thermal throttling.
```

### 2. 各エンジンが分割を報告する場所

```text
Godot 4.7     : Debugger > Profiler (script and physics), Visual Profiler (CPU vs GPU render time
                per pass), Monitors (FPS, draw calls, memory, pipeline compilations).
                Performance.get_monitor(TIME_PROCESS) is the worst frame of the last second in
                SECONDS, refreshed once a second; time frames yourself for per-frame spikes.
Unity 6.3 LTS : Profiler window + Frame Debugger. ProfilerRecorder on "CPU Main Thread Frame Time"
                and "GPU Frame Time" (release players need Frame Timing Stats in Player Settings).
Unreal 5.8    : stat unit (Frame / Game / Draw / RHIT / GPU), stat scenerendering (draw calls),
                Unreal Insights; `csvprofile frames=600` writes a CSV capture you can read.
Roblox        : MicroProfiler (Ctrl+F6 in Studio and the desktop client; mobile via its web UI).
# Game and Draw are CPU threads; GPU is the graphics card. Whichever is nearest Frame wins.
```

**Roblox:** モデルを中程度のスマートフォンでプロファイリングする。デスクトップの上限値が問題を隠しているため。スタジオアシスタントでは、Roblox の内蔵 `rbx-perf-profiling` (MicroProfiler キャプチャを読み込み) および `rbx-scene-analysis` (レンダリングコスト、メモリ、漏れインスタンス) により実際のデータを得ることができる。スタジオで `roblox-studio-workflow` を実行してチェックを行い、`roblox-physics` でアセンブリおよびシミュレーションコストを確認し、`roblox-networking` では「遅延」がネットワーク遅延である場合に使う

### 3. ヘッドレス CPU フレームタイムチェック (Godot)

```gdscript
# tools/frame_stats.gd: CPU frame time of one scene, headless (no GPU work is measured).
# godot --headless --path . --script res://tools/frame_stats.gd -- res://levels/worst.tscn 600 16.6
extends SceneTree

func _initialize() -> void:
    var args := OS.get_cmdline_user_args()
    var scene_path := args[0] if args.size() > 0 else "res://main.tscn"
    var frames := int(args[1]) if args.size() > 1 else 600
    var budget_ms := float(args[2]) if args.size() > 2 else 16.6
    OS.low_processor_usage_mode_sleep_usec = 0          # headless otherwise sleeps ~6.9 ms a frame
    root.add_child(load(scene_path).instantiate())
    for i in 60:                                       # skip loading and first-use spikes
        await process_frame
    var ms := PackedFloat64Array()
    var last := Time.get_ticks_usec()
    for i in frames:
        await process_frame
        var now := Time.get_ticks_usec()
        ms.append((now - last) / 1000.0)               # whole frame: scripts, physics, engine
        last = now
    ms.sort()
    var avg := 0.0
    for v in ms:
        avg += v / ms.size()
    var p95 := ms[int(ms.size() * 0.95)]
    var p99 := ms[int(ms.size() * 0.99)]
    var over := ms.size() - ms.bsearch(budget_ms, false)
    print("FRAME avg=%.2fms p95=%.2fms p99=%.2fms max=%.2fms over_budget=%d/%d"
            % [avg, p95, p99, ms[-1], over, ms.size()])
    quit(1 if p95 > budget_ms else 0)
```

p95が予算を超えると1を離脱するため、ゲートが切れる  CIスクリプトおよび物理コストのため。 ヘッドレスモードにはレンダラーが存在しないため、何も表示できません  GPU通話の時間や描画時間。その場合、ユーザーにゲームを実行させるように依頼してください  `--disable-vsync --print-fps`または、Visual Profiler を開いて、  CPUそして  GPU同じシーンで話題になります。 共有または混雑したマシンはノイズを追加するため、1台のマシンで実行を比較できます。

### 4. オブジェクトプーリング（ホットループ内で割り当てと解放を停止）

```gdscript
var _pool: Array[Node2D] = []                     # Node3D for 3D; both have `visible`
func acquire() -> Node2D:
    var n: Node2D = _pool.pop_back() if not _pool.is_empty() else bullet_scene.instantiate()
    n.set_process(true); n.visible = true
    return n
func release(n: Node2D) -> void:
    n.set_process(false); n.visible = false       # disable + hide; don't free
    _pool.append(n)
# Pre-warm at load. Also reset velocity, timers and signal connections on release.
```

### 5. ドラーコールとステート変更を削減

```text
- Atlas textures and share materials so sprites and meshes batch.
- Identical meshes: GPU instancing (Unity; under URP/HDRP the SRP Batcher or GPU Resident Drawer
  takes over), MultiMesh/MultiMeshInstance (Godot), Instanced Static Mesh (Unreal).
- Static geometry: static batching or baking. Bake lighting that does not move.
- Overdraw: fewer large overlapping transparent and particle layers.
- Fill-rate bound: lower render resolution or scale (2x pixel ratio is 4x the pixels).
Measure draw calls and GPU ms before and after; both should drop.
```

### 6. 1フレームあたりの割り当てを削除（GCのピークが周期的な遅延を引き起こす）

```csharp
// Unity 6.3 LTS. Steady state should be 0 B "GC Allocated In Frame".
void Update() {
    _hits = Physics.RaycastNonAlloc(ray, _hitBuffer);   // reuse a preallocated array
    for (int i = 0; i < _hits; i++) { /* ... */ }
}   // hit order is undefined and a full buffer may miss the nearest hit: size it, sort if needed
// No LINQ, string building or FindObjectsByType in Update. Cache references once.
// GDScript: reuse Arrays/Dictionaries instead of building new ones each _process.
```

## 注意事項

- **VSyncを有効にした場合の測定** フレームレートは、フレームが予算を超えていない限り、リフレッシュレートに固定されるため、修正が何もしていないように見える。上限を解除し、msを読み取る。
- **`TIME_PROCESS` を毎フレーム Godot で読み込む** は過去1秒の最後のフレームであり、1秒ごとに更新されるため、フレームごとのサンプルは1つの値を繰り返す。時間フレームは直接的に扱われる。
- **シェーダーおよびパイプラインのコンパイル遅延** 1回目の実行時に効果、敵、または素材が出現するが、2回目の実行ではドライバーがキャッシュしたため消えてしまう。Godot 4.4以降：パイプラインのコンパイルモニタを確認し、機能を早期にロードし、シーンにスポーンされた効果の隠されたインスタンスを維持する。Unity 6：`GraphicsStateCollection`（実験的）でPSOをウォームアップまたは、古いAPIではシェーダー変体をウォームアップする。Unreal：PSOのプレキャッチとバンドルされたPSOキャッシュを活用。
- **スマートフォンでの熱制限**: 60 FPSを2分間実行し、その後急降下。ユーザーにデバイス上で15分間のセッションを実行させ、開始時と終了時のフレーム時間を報告させ、フレームレートを上限に設定し、余裕を確保する。
- **Unity Android および iOS はデフォルトで 30 FPS で動作** (`targetFrameRate = -1`）。`Application.targetFrameRate` を呼び出す前に意図的に設定する必要がある。これがパフォーマンス問題になる。
- **間違った側面を修正する**CPUマイクロ最適化は、何のためでもない GPU-バウンドフレーム、および逆。
- **ホットループ内でインスタンス化および解放** はタイミングを歪め、ビルド時に引用する必要がある。
- **Unity 「Enable GPU Instancing」を有効にしても効果なし** が URP/HDRP において：SRP バッチャーコンポーネントが互換性のあるシェーダーに対して優先される。フレームデバッガーを確認し、多くの同じメッシュを使用する場合、GPU レジデントドレッカー（フォワード+、計算能力を持つAPI、OpenGL ES ではない）を使用する。
- **深層プロファイリングまたはエディタの数値が結果として報告されている** はタイミングを歪め、ビルド時に引用する必要がある。
- **予算が存在しない** は、サブシステムごとのミリ秒制限やアセット制限がないと、パフォーマンスが静かに低下する。
- **プロトタイプの最適化** が、ゲームが楽しいか、測定される前に加わると、複雑さが生じ、それが捨てられる可能性がある。

## 参考資料

- `references/profiling-and-budgets.md`：プロファイラーのエンジンごとのウォークスルー、CPU と GPU のトラブルシューティングステップ、汎用プールの事前暖房とオーバーフローポリシー、エンジンごとのバッチングおよびインスタンシングルール、C# および GDScript のアロケーションルール、少ない作業技術（LOD、カリング、タイムスライシング）またはアセット予算の開始方法を考慮

## 関連 Skills

- `physics-tuning`：固定ステップコスト、眠っているボディ、ブロードフェーズレイヤー
- `shader-programming`：エフェクトのピクセルコスト；`godot-shaders` における Godot シェーダーのコンパイルコスト
- `godot-export`、`unity-build-pipeline`、`unreal-packaging`：リリースビルドの構築時にプロファイリングを行う
- `procedural-gen`、`game-ai`：一般的な CPU ホットスポット（生成、パスファインディング）を遅延またはスライスする

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- Godot 4.7：`TIME_PROCESS` および `TIME_PHYSICS_PROCESS` は `main/main.cpp` で設定された秒単位の最大値；ヘッドレスでは `low_processor_usage_mode_sleep_usec` ごとに睡眠が行われる（`core/os/os.cpp`）；CLI `--disable-vsync`、`--max-fps`、`--print-fps`。パイプラインの事前コンパイルとそのモニタリングは 4.4 で導入され、シェーダー・ベーカーは 4-5 で導入（https://docs.godotengine.org/en/stable/tutorials/performance/pipeline_compilations.html）。フレーム時間スクリプトは 4.7.2 ヘッドレスで実行された
- Unity 6.3：`targetFrameRate` のデフォルト値および 30 FPS モバイルデフォルト（https://docs.unity.com/en-us/engine/6000.3/script-reference/unityengine/application/targetframerate）；`GraphicsStateCollection` は実験的（https://docs.unity.com/en-us/engine/6000.3/manual/materials-and-shaders/shaders/shader-troubleshooting/shader-reduce-stalling/shader-prevent-stutter/shader-pso-trace-warming/shader-pso-introduction）
- アンリアル：PSO プリキャッシュ (https://dev.epicgames.com/documentation/unreal-engine/pso-precaching-for-unreal-engine); `csvprofile` (https://dev.epicgames.com/documentation/unreal-engine/csv-profiler?application_version=4.27; ページには5.xバージョンが存在せず、`CsvProfile` がまだリストされている
  https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-console-commands-reference?application_version=5.8).
- Roblox：MicroProfiler ショートカットとモバイルウェブ UI (https://create.roblox.com/docs/performance-optimization/microprofiler.md); 内蔵アシスタントスキル `rbx-perf-profiling` および `rbx-scene-analysis` (https://create.roblox.com/docs/assistant/skills.md).
- RenderDoc 1.47 (2026-10-031), Tracy 0.15.0 (2026-11-05), Unity Project Auditor パッケージ 3.2.0 (2026-11-03): GitHub リリースおよびUnity パッケージレジストリ.
