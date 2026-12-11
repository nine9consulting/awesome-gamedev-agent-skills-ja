<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# フルルーティングテーブル — すべての作成されたスキル

## コンテンツ

- [エンジンスキル](#engine-skills): [Godot](#godot-skillsgodot-target-godot-47--read-after-projectgodot-is-detected) · [Unity](#unity-skillsunity-target-unity-63-lts--60003) · [アンリアル](#unreal-skillsunreal-target-ue-58) · [Ebitengine](#ebitengine-skillsebitengine-target-v2106--go-125) · [Web エンジン](#web-engines-skillsweb-engines--detected-from-packagejson--imports) · [その他のエンジン](#other-engines-skillsother-engines)
- [ディスクリプション](#disciplines-skillsdisciplines--cross-engine-concepts-load-with-the-engine-skill)
- [ジャンル](#genres-skillsgenres--whole-game-templates-load-with-the-engine-skill)
- [ワークフロー](#workflows-skillsworkflows--process--shipping-engine-independent)
- [キーワードの所有者なし](#keyword-traps-with-no-owner)
- [バインディングギャップ](#binding-gaps-be-honest-do-not-fabricate-a-skill)

ルーターのボディが要約する完全な `task → category → skill` リクエスト。ここに記載されているすべての名前は、実際のフォルダである `skills/<category>/<name>/SKILL.md` にある。トリガー語（`says:`）およびファイルシグナル（`files:`）は、各スキルを選択するためのヒントである。バインディング内の `*` は、**検出** エンジン（ルーターボディ §1）で埋められる。エンジンが正確なスキルを持っていない場合、『バインディングギャップ』を参照。2つのスキルがどちらも一致する場合、ルーターの所有権テーブル（§3c）が誰がリードするかを決定する。

## エンジンスキル

### Godot (`skills/godot/`, target Godot 4.7) — `project.godot`が検知された後で読み込む

| Skill | リクエストが「/ファイル信号を (ファイル信号) で / に |
|-------|---------------------------------------------|
| `godot-gdscript` | "GDScript", 静的型付け、"型を推論できない"、`@export`/`@onready`、`await`、3.xコードの移植；`*.gd` |
| `godot-nodes-scenes` | "scene"、"シーンをインスタンス化"、弾や敵のスポーン、自動ロード、"ノードが見つからない"、"以前に解放されたインスタンス"、破損した`res://`パスまたはuid；`*.tscn` |
| `godot-signals-groups` | signal、「emit」、「connect」、「already connection」、ハンドラーは2回、グループを2回発射します。 `call_group`イベントバス、荷物の運搬 `connect("sig", self, "method")` |
| `godot-2d-movement` | 2Dムーブメント `CharacterBody2D`, `move_and_slide`上向き8方向、斜面、片道プラットフォーム、  `is_on_floor()`常に偽 |
| `godot-tilemap` | タイルマップ、「タイルセット」、地形の自動タイル化、 `TileMapLayer` TileSetコードで、 `tile_map_data`, `set_cell`/`local_to_map`移植 `TileMap`・タイルセット `*.tres` |
| `godot-physics` | RigidBody」Area2D,  `body_entered`絶対に発火しない、「衝突層/マスク」「レイキャストが自力で直撃」、ジョルト(2D+3D) |
| `godot-ui-control` | GodotUI「制御ノード」、アンカー、コンテナ、テーマStyleBox近隣住民のフォーカス、パネルによるクリック(負荷)  `game-ui-ux`また、 |
| `godot-animation` | `AnimationPlayer`, `AnimationTree`,  `travel()`何もしないで、 `AnimatedSprite2D`, `Tween`「アニメーションは見つかりませんでした」 |
| `godot-shaders` | Godotシェーダー、「gdshader」 `SHADER ERROR`ヘッドレスシェーダーコンパイル  ShaderMaterial制服の GDScript; `*.gdshader` |
| `godot-3d-essentials` | 3D、 `Camera3D`, `WorldEnvironment`シーンは黒または洗い流され、目に見えないメッシュをレンダリングします。 `GridMap`; `Node3D` |
| `godot-resources` | カスタムリソース、項目/統計データを、 `.tres`一つの敵を編集すると、すべてが変わる(`duplicate_deep()`) `ResourceLoader` |
| `godot-audio` | Godot音声 `AudioStreamPlayer`オーディオバス、音量スライダー Godot音は無音/カットオフ/ループなし |
| `godot-multiplayer` | "マルチプレイヤー", ENetホスト/参加, `@rpc`, `rpc_id()`, `MultiplayerSpawner`/`MultiplayerSynchronizer`, ステート同期なし |
| `godot-export` | "Godotのエクスポート", エクスポートテンプレート、"エクスポートテンプレートが見つかりません", ブランクWebビルド, `SharedArrayBuffer`, CIにエクスポート; `export_presets.cfg` |
| `godot-csharp` | "Godot C#", "GodotSharp", `[Export]`/`[Signal]`, GDScriptをC#に移植; `*.cs` + `*.csproj`をGodotプロジェクトで |
| `godot-gdscript-headless-testing` | "ヘッドレステスト", GodotテストをCIで、GitHubアクションが`.gd`テストに適用、`godot --headless --script`, 実行終了コードは0だが`SCRIPT ERROR` |

### Unity (`skills/unity/`, ターゲットUnity 6.3 LTS / 6000.3)

| Skill | いつか選びます |
|-------|--------------|
| `unity-csharp-scripting` | "Unityスクリプト", `MonoBehaviour`, ライフサイクル、"スクリプトが見つかりません", インスペクタにフィールドが欠落、`.meta`/GUID, コマンドラインでのコンパイルとテスト; `*.cs` + `*.asmdef` |
| `unity-input-system` | "Input Systemスクリプト", `.inputactions`, アクションマップ, `PlayerInput`, `FindAction`がnullを返す, `Input.GetAxis`の移植 |
| `unity-physics` | "Unity物理", `Rigidbody`, `Rigidbody2D`, `Physics2D`, "2D物理", `OnTriggerEnter`/`OnTriggerEnter2D`が発火しない, `linearVelocity`, レイヤー衝突マトリクス, レイキャスト, ジオイント |
| `unity-animation` | "Animator", "Mecanim", タイマーアクション、ブレンドツリー、アバターマスク、ルートモーション、ヒューマノイドIK; `*.controller` |
| `unity-scriptableobjects` | `ScriptableObject`, `CreateAssetMenu`, イベントチャネル、シングルトンの置き換え、プレイモード後に値が保持される |
| `unity-tilemap-2d` | "Unity tilemap", ティルパレット, ルールティル, `SetTile`, ティルマップコライダー2Dのセイム, ヘキサ/イソメトリックグリッド |
| `unity-navmesh` | `NavMeshSurface`, `NavMeshAgent`, `NavMeshLink`, "Unityにおけるパスファインディング", アジェントが移動しない, バケタブが欠落 |
| `unity-build-pipeline` | "build Unity", ビルドプロファイル, プレイヤー設定, IL2CPP vs モノ, コードの削除, `BuildPipeline.BuildPlayer`, CI/ヘッドレスビルド, Addressables |
| `unity-build-size` | "build too big", "buildサイズを減らす", "サイズ制限", APK/AAB/IPAまたはWebGLのビルドが大きすぎる, itch/Steamダウンロードサイズ, 大きい`sharedassets*.assets.resS`, glTF/GLBテクスチャがビルドに含まれている |

### Unreal (`skills/unreal/`目標 UE 5.8)

| Skill | いつか選びます |
|-------|--------------|
| `unreal-blueprints` | "Blueprint"、イベントグラフ、キャスト、インターフェース、イベントディスパッチャー、"キャスト失敗"、遅延イベントタイク、Blueprintコンパイルエラー |
| `unreal-cpp-gameplay` | "Unreal C++", `UCLASS`/`UPROPERTY`, `GENERATED_BODY`, ライブコーディング, "未解決の外部シンボル", UHTエラー; `Source/**/*.cpp` + `*.Build.cs` |
| `unreal-enhanced-input` | "Enhanced Input", インプットマッピングコンテキスト, `ETriggerEvent`, メニューの再バインド, インプットがリスポーン後に停止; `IA_`/`IMC_` |
| `unreal-behavior-trees` | UE ビヘイビアツリー, ブラックボード, オブザーバーが中止, `BTTask`, EQS, StateTree, `UStateTreeAIComponent`, "AIがただ立っている", "MoveToが失敗"; `BT_`/`BB_`/`EQS_`/`ST_` |
| `unreal-niagara` | "Niagara", Unrealパーティクル, マズルフラッシュ, ユーザーパラメータ, エフェクトが画面端で消える(バウンド); `NS_`/`NE_` |
| `unreal-packaging` | "package Unreal", シッピングビルド, コック, pak/IoStore, `RunUAT BuildCookRun`, "パッケージされたビルドでの黒画面", "BUILD FAILED", マップがビルドに含まれていない |

### Ebitengine (`skills/ebitengine/`, target v2.10.6 / Go 1.25+)

| Skill | いつか選びます |
|-------|--------------|
| `ebitengine-game` | "Ebitengine", "Ebiten", "2D game in Go", `Update`/`Draw`/`Layout`, ブレンドされたピクセルアート、キー入力のミス、長フレーム後のストッタ、テキスト、オーディオ、WASMまたはモバイルビルド；`go.mod`が`github.com/hajimehoshi/ebiten/v2`を必要とする場合、ゲームインポートが必要 |

### Webエンジン (`skills/web-engines/`) — `package.json`およびインポートから検出

| Skill | いつか選びます |
|-------|--------------|
| `phaser-core` | "Phaser", ゲーム設定、シーンライフサイクル、ローダー、資産が`create`で定義されていない、黒い画面、HUDシーンがゲームの後ろに存在、Phaser 3 → 4の移行；依存関係`phaser` |
| `phaser-arcade-physics` | "Arcade Physics", コライダーとオーバーラップ、`onFloor()`が常にfalse、弾のプール、Phaserプラットフォームまたはトップダウンコントローラー |
| `pixijs-rendering` | PixiJS **ゲームまたはプレイ可能広告**、async `Application.init`、`Assets`、空白キャンバス、クリックが発火しない、ドラッグがスプライトの境界で停止、v7 → v8 マイグレーション；dep `pixi.js`。ダッシュボードやチャートには適用しません。 |
| `threejs-scene-setup` | シンプルなthree.js、インポートマップ、"Failed to resolve module specifier three"、黒いキャンバス、`setAnimationLoop`、`OrbitControls`、`WebGPURenderer`、DOMオーバーレイ；依存関係`three` |
| `threejs-gltf-loading` | `GLTFLoader`, DRACO/Meshopt/KTX2デコーダー404、モデルが見えないまたは小さすぎる、`AnimationMixer`、クローンされたスケルトン、`gltf-transform optimize`；依存関係`*.gltf`/`*.glb` |
| `threejs-materials-lighting` | `MeshStandardMaterial`, ライト、シャドウまたはシャドウアカ、HDR環境、トーンマッピング、EffectComposerが画像を暗くする、コンテキストの喪失 |

### その他のエンジン (`skills/other-engines/`)

| Skill | いつか選びます |
|-------|--------------|
| `bevy-ecs` | "Bevy", ECSコンポーネント/システム/`Query`/`Commands`、スケジュール、ステート、オブザーバー、B0001クエリの衝突、0.20以前のコード (`EventReader`, `SpriteBundle`); 依存関係`Cargo.toml` 依存関係`bevy` |
| `pygame-core` | "pygame", pygame-ce, event-update-draw ループ, デルタ時間, Sprite グループ, "反応なし" のウィンドウ, pygame と pygame-ce の衝突; `import pygame` |
| `love2d-core` | "LÖVE", "love2d", `love.update(dt)`, `conf.lua`, 青いエラースクリーン, ブレンドされたピクセルアート, 速度がフレームレートに依存; `main.lua`/`conf.lua`/`*.love` |
| `defold-core` | "Defold", collection/game object, `msg.post`, `on_input` が発火しない, `acquire_input_focus`, `factory.create`, collection proxy が読み込まれない, "メッセージ送信時に見つからない", `bob.jar`; `game.project` + `*.collection`/`*.go`/`*.script` (ターゲット Defold 1.14.1) |
| `roblox-luau` | "Roblox", "Luau", services, Script と LocalScript と ModuleScript, LocalScript が実行されない, `task` ライブラリ, `wait()` を置き換える, typed Luau, selene/luau-lsp; `*.luau` + `*.rbxl(x)` / Rojo |
| `roblox-datastores` | "DataStore", プレイヤーのデータが失われた, `UpdateAsync` と `SetAsync`, セッションロック, テレポート後にアイテムが複製される, "リクエストが多すぎる", `OrderedDataStore` レーダーボード |
| `roblox-ui` | Roblox HUD/shop/settings メニュー, `ScreenGui`, `PlayerGui`, `ResetOnSpawn`, `UDim2`, UI がスマートフォンでクリップ, StyleSheet, ゲームパッド選択, タッチコントロール (load `game-ui-ux` が遅い) |
| `roblox-networking` | Roblox remotes, リプリケーション, サーバーオーナー, ヒット検証, hitreg, `RemoteEvent`/`RemoteFunction`/`UnreliableRemoteEvent`, ヒットを狙う悪意のあるユーザーが remotes をスパムまたはアイテムを獲得, リクエスト制限 |
| `roblox-characters` | Roblox character, `CharacterAdded`, レスポンスがスクリプトを破壊, `Humanoid`, R6/R15, `Animator`, アニメーションが再現されない, Tools, sprint が Humanoid と戦う |
| `roblox-physics` | Roblox assemblies, constraints, collision groups, `Raycast`/`Shapecast` API, ray が射手に当たる, 不確実な `Touched`, ネットワークオーナー, BodyMovers を置き換える |
| `roblox-studio-workflow` | edit/inspect/test 既存の place または Rojo プロジェクト, Studio MCP (`execute_luau`), サーバーとクライアントのテスト, 実行された内容を報告. Studio MCP の設定または "ツールが不足" → Roblox の公式 `roblox-get-started` |
| `roblox-simulator-economy` | Roblox シミュレーター/タイコーン/クリックャー/アイドル経済、アップグレードコスト曲線、`baseCost`、最大購入、秒単位収入、再生ペース、オフライン収益、大きな数字の接尾辞、"1000K" 表示バグ、未収益通貨、支払いエッグ/カートの確率；`roblox-networking` および `roblox-datastores` とペア |

## ディスクリーピンス (`skills/disciplines/`) — 複数エンジンに共通する概念、**with** エンジンスキルをロード

| コンセプトスキル | `says:` トリガー | (エンジン API スキル) とペア |
|---------------|------------------|-------------------------------|
| `create-game-assets` | アートディレクション、スタイルガイド、スプライト/スプライトシート、ピクセルアート、タイルセットアート、テクスチャ、アイコン、AI生成アート、偽透明度、Steam AIの公開 | エンジンインポート/レンダリングスキル；可用時、`imagegen` をラスタ生成用にインストール |
| `game-ai` | 敵/NPC AI、FSM/ステートマシン、パトロールおよびチャージ、ステアリング、A* パスファインディング、認識（壁を透過する）、角に詰まる、FSM と BT と ユーティリティ と GOAP の選択 | `unity-navmesh` / `unreal-behavior-trees` / Godot ナビゲーション（`godot-nodes-scenes` + `godot-physics`） |
| `ai-behavior-trees-utility-ai` | 行動木コード（エンジン中立）、ブラックボード、反応型コンポジット、セレクタ/シーケンス/パラレル、デコレータ、ユーティリティAI、応答曲線、考慮、AIがフレームごとに行動を再起動またはフリップフロップする | `game-ai`（モデル選択）/ `unreal-behavior-trees`（UE BT、EQS、StateTree アセット） |
| `procedural-gen` | プロシージャル生成、シードRNG、ダンジョンジェネレーター、部屋と廊下、BSP、セルラーカーブ、波動関数崩壊（WFC）、パーキン/シンプルックスノイズ地形、リワードテーブル、同じシードでも異なるマップ | エンジンタイルマップ/グリッド：`godot-tilemap` / `unity-tilemap-2d` / `godot-3d-essentials` |
| `dialogue-systems` | ダイアログシステム、分岐ダイアログ、Yarn Spinner、Ink、会話木、ブァー、ダイアログの行き詰まり；`*.yarn`/`*.ink` | エンジン UI: `godot-ui-control` / Unity UI |
| `save-systems` | セーブ/ロード（ここにルートを設定する）、セーブスロット、継続ボタン、自動セーブ、原子的な書き込み、クラッシュ後にセーブが壊れる、パッチ後にセーブが破損、バージョン管理によるマイグレーション；`save*.json`/`*.sav` | `roblox-datastores` / Godot IO / エンジンシリアライゼーション |
| `audio-design` | ミックス、バスレイアウト、デシベル単位のボリュームスライダー、ラウドネス、ダッキング、アダプティブミュージック、繰り返しフットステップ、ビート同期設計、ミックスクリップまたはポンプ | `godot-audio` / Unity AudioMixer / FMOD/Wwise |
| `shader-programming` | エフェクトの仕組み（溶解、アウトライン、フェルネスリム、ポストエフェクト）、GLSL ↔ HLSL の移植、スピークやモバイルシャイマー；`*.shader`/`*.hlsl`。1エンジンシェーダーの実装はエンジンスキルのみで十分。 | `godot-shaders` / `threejs-materials-lighting` / `pixijs-rendering` |
| `physics-tuning` | ジャイター、トンネル現象、「オブジェクトが壁を通過する」、固定フレーム率と補間、CCD、ダンピング、ソルバー反復、衝突レイヤーマトリクス、浮動する物理 | エンジン物理スキル：`godot-physics` / `unity-physics` / `roblox-physics` / `phaser-arcade-physics` |
| `level-design` | レベルレイアウト、グレイボックス／ブロッキングによるレベル構築、プレイヤーメトリクス、キーおよびスキルのゲート、ソフトロックチェック、メトリオディアンゲート、ペース、プレイヤーが迷う | `godot-tilemap` / `unity-tilemap-2d` / `godot-3d-essentials` (GridMap) |
| `input-systems` | 入力マッピング、名前付きアクション、衝突チェック付きリバインドメニュー、コントローラー対応、スティックのデッドゾーン／ドリフト、WASD による AZERTY、プレスの脱落、汎用入力バッファリング | `unity-input-system` / `unreal-enhanced-input` / Godot InputMap |
| `game-feel` | ゲームフィール、ジュース、トラウマスクリーンシェイク、ヒットストップ、エイズドTween、スクラッチ＆スパン、カウンターバック、"フラット"、"ウェイトレス"、"パンチを効かせる" | エンジンアニメーション/トゥーン(`godot-animation`/`unity-animation`) + `camera-systems`（フォロー）+ `audio-design` |
| `camera-systems` | カメラフォロー、デッドゾーン、リードアヘッド、カメラバウンズ、第三人称オービット、第一人称視線、スプリットスクリーン、Cinemachine 3、カメラの遅れ/ジャッジ、壁を貫通する | `godot-2d-movement`/`godot-3d-essentials` / Unity Cinemachine 3 / Godot `Camera2D`/`Camera3D` |
| `game-ui-ux` | HUD、HPバー、メイン/パウス/設定メニュー、インベントリ画面レイアウト、アンカーポイント、UIスケーリング、ウルトラワイド/スマホ破損、セーフエリア、ゲームパッドフォーカス、イベント駆動HUD、アクセシビリティ最小基準 | `godot-ui-control`/  `roblox-ui`/   UnityUI(UGUI/ UIツールキット)の両方を読み込む |
| `performance-optimization` | 低速/低下するFPS、ストutter、"最初に効果が表示されたときにストutter"、"スマホが数分後に遅くなる"、CPU-バインド対GPU-バインド、ドロー呼び出し、プーリング、GCピーク、プロファイリング | エンジンプロファイラー（Godot モニターやUnity プロファイラー／Unreal `stat unit`／Roblox MicroProfiler）＋`physics-tuning` |

## ジャンル (`skills/genres/`) — ゲーム全体のテンプレート、**with** エンジンスキルをロード

| ジャンルスキル | `says:` トリガー | 構成（`*`を検出したエンジンにバインド） |
|-------------|------------------|---------------------------------------------|
| `platformer` | プラットフォーム型、マリオやセレステ風、ジャンプの感覚、**コイートタイム、ジャンプバッファ、可変ジャンプ高さ** (所有者)、落下重力、コーナー補正、壁ジャンプ、一方向プラットフォーム、チェックポイント、"フロティ"または"ラッジ"ジャンプ | エンジンの移動（`godot-2d-movement` / `phaser-arcade-physics` / `unity-physics`）＋`level-design`＋`camera-systems`＋`game-feel` |
| `roguelike` | ローグライク、ローグライット、NetHack-またはハデス風、ラン構造、永久死亡、メタプログレッション、シード/日別ラン、ターン順、視野、ランが安っぽい | `procedural-gen`（生成とリソーステーブル）＋`godot-tilemap`/`unity-tilemap-2d`＋`game-ai`＋`save-systems`（ラン対メタセーブ） |
| `rpg` | RPG、JRPG、ディアボル風ローティング、ステータスとモディファイア、XP曲線、ダメージ計算式、アイテム、装備スロット、稀有度、アフィクス、クエスト、装備を外した後にステータスが間違える | `godot-resources`/`unity-scriptableobjects` + `dialogue-systems` + `save-systems` + `game-ui-ux` |
| `fps-shooter` | FPS、ドゥームやコウンターストライク風、ヒットスキャン対応の弾、殺傷時間、ダメージの減少、後退、ADSの感度、ラグ補償ヒット、銃が弱い、撃ち抜けない | `godot-3d-essentials`/`unreal-cpp-gameplay` + `input-systems` + `game-ai` + `camera-systems` + `game-feel` |
| `tower-defense` | タワーディフェンス、ブローンやキングダムラッシュ風、レーン/マゼンパス、ウェーブペース、ターゲット優先度、装甲/飛行対策、ゴールデン経済、後半ウェーブが不可能または簡単 | `game-ai` + `godot-2d-movement`/エンジン移動 + `level-design` + `game-ui-ux` |
| `card-game` | カードゲーム、デッキビルダー、**ローグライクデッキビルダー** (所有者)、スレイ・ザ・スパイアやバルトロ風、TCG、効果解釈、トリガースタック、シードシャッフル、カードの複製 | `godot-resources`/`unity-scriptableobjects` + `game-ui-ux` + `godot-ui-control` (エンジン UI) |
| `visual-novel` | ビジュアルノベル、VN、デートシム、ルートとエンディング、どこでもセーブ、バックログ、読み飛ばし読み専用、タイピングテキスト、Ren'Py; `*.rpy` | `dialogue-systems` + `save-systems` + `game-ui-ux` |
| `survival-crafting` | サバイバルゲーム、Minecraft-、Valheim-、またはDon't Starve風、収集、レシピ、テクノロジーツリー、持ち運び重量、腐食、飢餓、温度、ベースビルディング | `save-systems` + `godot-resources`/`unity-scriptableobjects` + `procedural-gen` + `game-ui-ux` |
| `puzzle` | パズルゲーム、マッチ3カスケード、ソコバーン、ノノグラム/Picross、スードク、一意解、正確なアンダーオペレーション、ソルバー確認済みレベル、解けないレベル | `godot-tilemap`/`unity-tilemap-2d` + `level-design` + `game-feel` |

シンプルな「インベントリ」は、いずれのジャンルにも属さない：アイテム、装備、稀有度は`rpg`に、収集、スタック、重量、腐敗、レシピは`survival-crafting`に属する。詳細がなければ、確認が必要

## ワークフロー (`skills/workflows/`) — プロセスと配信、エンジンに依存しない

| ワークフロースキル | `says:` / `files:`がトリガー |
|----------------|------------------------------|
| `game-jam` | ゲームジャム、48時間ゲーム、Ludum Dare、GMTK、グローバルゲームジャム、Brackeys、itch.ioジャム、ジャムルール、「遅れてしまった、何を削るか」 |
| `prototype-fast` | 「このメカニズムをプロトタイプ化する」、「何かをプレイ可能にしよう」、「ざっくりとやる」、「これは楽しいか」、「グレーボックス化する」、「メカニズムを維持するか破棄する」 |
| `steam-publish` | Steamに公開、SteamPipe、デポ、`app_build` `.vdf`、`steamcmd`アップロード、ContentBuilder、ベータブランチ、SetLive、ストアレビュー、Coming Soon、Steamデッキ確認、「アプリ情報の取得に失敗」; `steam_appid.txt` |
| `itch-publish` | itchにアップロード、`butler push`、チャンネル、HTML5ゲームダウンロード代わりにプレイせず、空白または403のウェブビルド、「無効なターゲット」、`--userversion`；`.itch.toml` |
| `game-docs` | GDD・ゲームデザインドキュメント、仕様を変更/作成、更新または同期  GDDまたは設計ドキュメント、設計決定記録、分割  GDD機能へ。既存のもの  GDD(`GDD.md`, `features/*/design.md`) ドキュメントまたはドキュメントの依頼があるときのみ  GDD既に存在する、決して「ゲームを作る」という単純な存在ではない |

## キーワードの所有者なし

一文の指針を示し、スキルは存在しないと答える。類似のスキルにルートしない。

- **Steamworks SDK ゲームコード内** (`SteamAPI_Init`, 成果物、統計、オーバーレイ、ロビー、Steam 入力)：エンジンバインディングを使用 — GodotSteam, Steamworks.NET または Facepunch.Steamworks，Unreal のオンラインサブシステム Steam。`steam-publish` はアップロードのみをカバーする。
- **Unity VFX グラフ：** オーナーなし。`unreal-niagara` を読み込まない；`shader-programming` はシェーダー計算にのみ使用し、Unity の独自ドキュメントを参照する。
- **ユニリアルをソースからビルドする：** は `unreal-cpp-gameplay` に含まれない；Epic のソースビルドドキュメントを参照してください。
- **React Three Fiber：** にはスキルがなく、`threejs-scene-setup` は単純な three.js をカバーするだけ。OpenAI の `game-studio` プラグインは、ユーザーがインストールしている場合に React Three Fiber スキルを備えている。

## ギャップの埋め合わせ（正直に述べよ；スキルを捏造しない）

**カスタム、独自、内部開発、またはサポートされていないエンジン** に対してエンジンを維持し、ルーターの `custom-engines.md` リファレンスを使用してください。関連するジャンル／分野スキルをロードし、カタログエンジンバインディングを検証されたプロジェクトAPIに置き換えてください。コンポジションテーブル内のエンジン固有名は例であり、ポータブルジャンルシステムの必須依存関係ではありません。

このコレクションには、すべてのエンジン×コンセプトにまだスキルが備わっているわけではない。 いくつかの横断的懸念が現在カバーされている  **エンジンに依存しない**検出されたエンジンと組み合わせた分野別に、カメラワーク(`camera-systems`) HUD/menus()`game-ui-ux`ジュース/フィードバック(`game-feel`パフォーマンス()およびパフォーマンス()`performance-optimization`) — もはや隙間ではなく、エンジンの上に縛り付ける。 残された真のギャップはエンジン特有のプリミティブである。 ジャンルのバインディングが検出されたエンジンに欠けているスロットの名前を付ける場合は、最も近いスキルを読み込み、  **ギャップを明確に述べる**明らかに:

- **No \`*-2d-movement` for Unity / Unreal / web.** `unity-physics` now covers Rigidbody2D movement, ground checks and one-way platforms (its `physics-2d.md` reference), so a Unity platformer binds movement to `unity-physics` + `unity-csharp-scripting`; it is still not a dedicated 2D-movement skill. For Phaser, use `phaser-arcade-physics\`.
- **Unity に専用の3Dエッセンスは存在しない** Unity FPS については、`unity-csharp-scripting` + `unity-physics` + `unity-navmesh` を使用する。しかしそのうち Godot にのみ `godot-3d-essentials` があり、Unreal には `unreal-cpp-gameplay` がある。
- **No \`*-tilemap` for web / Bevy / pygame / Roblox / LÖVE / Defold.** Use `level-design\` というコンセプトとエンジンのレンダリングスキルで描画を行う；エンジンのタイルマップスキルが欠けていることに注意してください。
- **Roblox にエンジン固有のセーブスキルは存在しない** `save-systems` が概念を所有し、Godot IO を引用している。`roblox-datastores` はエンジン固有の永続化スキルである。
- **Godot にパーティクルスキルは存在しない** `GPUParticles2D/3D` のノード設定はカバーされていない。`godot-shaders` はパーティクルシェーダーのみをカバーする。
- **Roblox にプロファイリングスキルは存在しない** Roblox Studio の組み込みスキル `rbx-perf-profiling` および `rbx-scene-analysis`（スタジオ MCP を通じて）がデータを提供し、`performance-optimization` がメソッドを提供する。
- **Ebitengine は1つのエンジンスキルを使用し、焦点を当てた参照を有する** エンジンの移動、衝突判定、レンダリング／カメラ、UI、音声、データ／セーブ、ビルドスロットを `ebitengine-game` にバインドする。対応する参照のみを開く。パズル／カードのリクエストにはプラットフォーマーのフレームワークは不要である。Tiled ローダーは意図的に制限されており、完全なエディタインポートではない。ネットワーキングのガイドは、トランスポート／マッチメイキングを提供しない；3D ビルドはこの2Dスキルの範囲外である。これらのギャップのいずれかを隠すために別のエンジンの API を置き換えることは決してしない。
- **Defold には1つのコアスキルがある**スロットのバインド移動、入力、スローイング、レベルローディングおよびビルドスロット `defold-core`. いいえです  DefoldGUIスプライト/タイルマップまたは衝突スキル:使用  `defold-core`(そのビルドリファレンスは、それらのサブシステムに関する公式マニュアルをリンクしています)  `game-ui-ux`/  `level-design`/ `physics-tuning`そして、そのギャップを述べること。
