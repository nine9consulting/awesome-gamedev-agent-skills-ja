<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# プロファイリングと予算

ターゲット  Godot4.7、  Unity6.3  LTSそして現実 5.8。

コンテンツ：
1. CPU-vs- GPUトリアージ
2. エンジン対応プロファラーのクイックスタート(Godot, UnityUnreal、外部ツール
3. プーリングマネージャー
4. バッチングとインスタンス化ルール
5. アセットの割り当てとGCに関するガイド
6. やらない技術（Do-less techniques）
7. アセットの予算とモバイルの熱状態

## 1. CPU-vs- GPUトリアージ(直す前に決定)

```text
1. Read total frame time vs your budget (16.67 ms @60).
2. Compare CPU-frame time and GPU-frame time:
     GPU >> CPU  → GPU-bound  → overdraw, shader cost, resolution, lights/shadows.
     CPU >> GPU  → CPU-bound  → inspect main AND render threads: scripts, physics, pathfinding,
                                allocations/GC, draw submission and render-state changes.
     Both high / alternating → find the per-frame spike in the timeline (one function/system).
3. Within the bound side, sort costs descending and attack the top one only.
4. Re-measure. If it didn't move the frame time, you fixed the wrong thing — revert and re-triage.
```

測定されたボトルネックを最適化する。 ドローコールや州の変更を減らすことは、低下する可能性がある  CPU提出時にフレームが制限されている場合のレンダリングコストは、たとえ  GPU予備容量があります。 バッチ処理やインストールにもコストがかかるため、メインスレッド、レンダリングスレッド、および  GPU変更前後の時間。 より高速なスクリプトだけでは、通常、フレームが制限されるのを助けません  GPU仕事。

## 2. エンジンごとのプロファイラーの初期設定

**Godot 4.7**
- 編集者:  **デバッガー ▸ プロファイラー**(関数スクリプト1本あたり+物理演算時間、フレーム時間)  **デバッガー ▸ ビジュアルプロファイラー**( CPUそして  GPUレンダリングに費やした時間——プロファイラータブは表示されていません  GPUコスト)および  **モニタリング**タブ(FPS通話、ビデオ/静的メモリ、オブジェクト/ノードカウントを描画する。
- コード：`Performance.get_monitor(Performance.TIME_PROCESS)`（前1秒のフレームの最遅フレーム、**秒**単位、1秒ごとに更新）、`Performance.TIME_PHYSICS_PROCESS`、`Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME`、`Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME`、`Performance.MEMORY_STATIC`、および`PIPELINE_COMPILATIONS_*`モニタ（4.4以降）のシェーダーのバグ監視：ロードスクリーン外でのSurfaceまたはDrawの値の急激な変動が、初回プレイ時のストutterを示す。
- 視覚デバッグ：3Dビューの**フレーム時間の確認／フレーム時間の表示**オーバーレイ。
- ナティブコードトレース：ソースから構築されたエンジンが、`scons profiler=tracy`（または`perfetto`、`instruments`）ストリームでプロファイラーにエンジンゾーンを送信する。

**Unity 6.3 LTS**
- **プロファイラー** ウィンドウ：CPU 使用法、GPU 使用法、レンダリング、メモリモジュール。**深層プロファイリング**は稀に使用する（高い負荷、数値を歪ませる）。
- **フレームデバッガー** をステップで描画呼び出しを確認し、バッチングが破綻しているかを確認（SetPass呼び出し、バッチ）。
- コード: `ProfilerRecorder` が組み込みカウンター `"CPU Main Thread Frame Time"`, `"GPU Frame Time"`（プレイヤー解放には **フレームタイミング統計** が必要）および `"GC Allocated In Frame"`（開発用プレイヤー専用）において、組み込み HUD/CSV に記録；`FrameTimingManager` は CPU/GPU フレーム時間に適用。
- **デバイス上で開発版をプロファイリング** (`Autoconnect Profiler`), ただ editor だけではない。
- **プロジェクトアウトナー** (`com.unity.project-auditor` パッケージ) はプロファイリング前にコストの高いコードと設定を静的にフラグする。

**アンリアル5.8**
- コンソール：`stat unit`（フレーム／ゲーム／描画／RHIT／GPUms — ゲームはゲームスレッド、描画はレンダリングスレッド、両方CPU）、`stat fps`、`stat scenerendering`（描画呼び出し、プリミティブ）、`stat game`、`stat gpu`、`stat hitches`（`t.HitchFrameTimeThreshold`フレーム分のログ）。
- **アンリアル・インサイトス**：全タイムラインのトレース；`ProfileGPU`（Ctrl+Shift+,）でGPUの分解を実行。

**外部ツール（エンジンに依存しない）**
- **RenderDoc**: GPUフレームキャプチャによるVulkan、D3D11/12およびOpenGL/ESをWindows、LinuxおよびAndroidでサポート。Metalは対応しない。AppleプラットフォームではXcodeのMetalデバッガーおよびInstrumentsを使用；WindowsではD3D12、PIX。
- **トレシー**：ネイティブコード用にCPU/GPUのタイムラインをインストルメント；クライアントライブラリとビューアを同じリリースに保つ必要があります、ネットワークプロトコルが変更される可能性があるため。

## 3. ポールマネージャー（一般）

```text
class Pool<T>:
    free: list
    create_fn, reset_fn
    prewarm(n):  for n → free.push(create_fn())          # allocate up front, off the hot path
    acquire():   t = free.pop() or create_fn(); activate(t); return t
    release(t):  reset_fn(t); deactivate(t); free.push(t)  # never destroy; recycle
```

頻繁かつ短時間でスポーンされるオブジェクト（弾、シェル、パーティクル、ダメージ表示、ウェーブの敵、オーディオのワンショット）をプール管理する。読み込み時に事前に暖めることで、初回使用時の遅延を回避する。プールの上限を設定し、オーバーフロー政策（拡大または最も古いものをリサイクル）を決定する。

## 4. バッチングおよびインスタンス規則

- **バッチを破る要因：**：各オブジェクト間で異なる素材、テクスチャ、または描画状態を設定します。素材を共有し、**アタラス**テクスチャを共有することで、複数のオブジェクトが1つの描画コールとして処理されます。
- **同一のメッシュ、多数のインスタンス** → GPU インスタンシング：Unity（マテリアルに*GPU インスタンシング*を有効にする——ただしURP/HDRPにおいては、SRP バッチャーコミュニケーション対応シェーダーがSRP バッチャーアクセスにより描画され、大量のインスタンスの場合、**GPU レジデント ドラワーバッチ** を有効にし、Forward+パスとcompute対応グラフィックスAPI（OpenGL ESを除く）が必要；Godot `MultiMesh` + `MultiMeshInstance2D/3D` / Unreal インスタンス静的メッシュ（常に、プロジェクトがNaniteを使用している場合）または階層ISM（動かない数千のインスタンス）
- **静的ジオメトリ** → 静的バッチング (Unity) に変更し、静的としてマークしてください。可能な限りバケーションを実行してください。Unityの動的バッチングは、低性能デバイス以外では推奨されません：そのCPUコストは、節約する描画コールを上回る可能性があります。
- **2D** → テクスチャアタス + 共用マテリアルバッチスプライト；個々のスプライトごとのマテリアルを避ける。
- **UI** → キャンバスの再構築を最小化（Unity：静的／動的キャンバスを分割）；変化する要素が全体のキャンバスを汚染しない。
- **ライト/シャドウ** → 静的照明をバケ（bake）し、リアルタイムシャドウキャスターを上限設定し、小さなシャドウをカットする。

## 5. 配分/GCガイドライン

- **C# (Unity):** のフレームごとの `new` はなく、LINQ は `Update` に存在しない。ボックス化を避ける（e.g。`enum` を辞書のキーとして使う）。`NonAlloc` 物理クエリを使用し、`List`/配列を再利用（`Clear()` は再割り当てを避ける）。小さな熱データには構造体を好む。`GetComponent`/`Find` の結果をキャッシュする。最終的には **0 B GC.Alloc あたりフレーム** の定常状態を達成する。
- **GDScript (Godot):**新しいものを建てないでください `Array`/ `Dictionary`それぞれの `_process`;再利用;タイプされた配列を好む。重い作業を避ける  `_process`そのものはタイマー/信号に該当しています。
- **一般:**文字列は古典的な隠しアロケーター（結合、フォーマット）であるため、頻繁に作成しないで、結果をキャッシュする。

## 6. 効果のない技(アルゴリズムの獲得)

- **走る頻度が減る:**のAI/HUD/高コストチェックはタイマーまたはNフレームごとに実行し、1フレームごとに実行しない。フレーム間でずらす（時間スライス）。
- **空間パーティション:**のグリッド／四分木／八分木を使用し、クエリは近接するオブジェクトのみに適用し、すべてのN個のオブジェクトに適用しない。
- **LOD およびカリング：** は距離に応じて詳細を下げ、視界/遮蔽をカリング；画面外にあるエンティティは消去する。
- **キャッシュ結果:**はパスファインディング、視線の確認、および導出データをメモ化し、変更時に無効化する。
- **延期/償却:**のプロシージャル生成およびロードをフレーム間で分散して、ピークを回避する。

## 7. 資産予算(源泉回帰を防ぐ)

| 資産 | デスクトップ用の予算（典型的） | モバイル用の予算 | 補足 |
|-------|------------------------|---------------|-------|
| テクスチャの最大サイズ | 2048–4096 | 1024–2048 | マップを用いる；圧縮（BCn / ASTC） |
| キャラクターの三角形数 | 30k–80k | 5k–20k | 距離に応じたLOD |
| フレームごとの描画呼び出し数 | 数千 | 数百 | モバイルで重要なカウント |
| リアルタイム照明 | いくつか | 1～2+焼き | 残りは焼いてください |
| 音声 | ストリーミング音楽、短いSFXをメモリに保持 | 同じ | 荷物のすべてを解凍しないでください |

モバイルでは **サーマルスロットリング**: 2分間 60 FPS を達成した後に終了するゲームが過熱する。余裕を確保し、フレームレートを上限に抑え、持続的な GPU 負荷を減らす。エージェントはデバイスの温度上昇を感知できないため、ユーザーにターゲット端末上で15分間プレイしてもらい、最初と最後の1分のフレーム時間（または FPS コンターライダー）を報告してもらう。
