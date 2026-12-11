<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# プラットフォーマー

ジャンプの感覚やレベル設計にどう影響するか。数字はエンジンに依存せず、タイル単位と秒単位で表され、タイルサイズやエンジンの変更に耐性を持つ。エンジンの移動機能がAPI（`godot-2d-movement`、`unity-physics`、`phaser-arcade-physics`）を提供する。

## 使いどころ

- 側面ビューのゲームを構築する。その核心となる動詞は、表面を跳ねる間の移動である。
- 体感の改善：「浮き上がる」「重い」「ジャンプが反映されない」「落ちてジャンプできない」「角にぶつかる」「高すぎるまたは短すぎる短いジャンプ。

**使用しない場合：** 重力のない上向き移動（エンジンの移動スキル）、3D移動(`fps-shooter`またはエンジンの3Dスキル）、グリッドまたはターンベース移動(`roguelike`, `puzzle`）。

## 作業手順

1. **コントローラーを最初に読む。** で速度が積分される場所とその率を確認：Godot `_physics_process` (60 Hz デフォルト), Unity `FixedUpdate` (0.02秒 = 50 Hz デフォルト), Phaser アーケード (`fixedStep` デフォルトでオン)。タイルサイズ、y方向、および現在の定数を確認する。ユーザーが指定していない場合、どのゲームの「感覚」を模倣すべきかを尋ねる。「マリオ風」（動量、重い落下）と「セレステ風」（瞬時、正確）には異なるターゲットが必要である。
2. **ターゲットを選び出す** は以下の表から、タイル単位および秒単位で取得する。
3. **定数を導出する** と計算機（このスキルフォルダからのパス）：`python3 scripts/jump_tuner.py --height 3.5 --apex-time 0.35 --tile 16 --tick 60    --run-speed 8`。これは上昇および落下の重力、発射速度を表示し、プロジェクトのタックでジャンプをシミュレートし、積分器による頂点誤差、1タックを失うグレースウィンドウ、タップホップ比率およびトンネルを警告する。`--json` を追加してマシン可読出力を提供する。
4. **体感の核を実装する** (パターン1) 以下の順序で実行：バッファ、コヨーテ、変高、頂点の吊り、落下制限、そしてコーナー補正。固定ターンで実行する。
5. **測定された到達距離にレベルをサイズする。** クリティカルパスプラットフォームは、到達した頂点の半分以下の高さに設置され、ギャップは、ギャップの到達距離よりも1タイル短いものとする。ツールがそのような状態を表示する。オプションルートは、全距離を用いる場合も可能。
6. **確認する。**書き込みのデバッグスイッチを追加します  `t,y`1回の物理ティック(ジャンプの火を鳴らしてから)を1回ずつ、つまり1回でジャンプする CSVシーンを実行してください(エンジンが許す場所を無毛で: `godot --headless`)それから実行してください `python3 scripts/jump_tuner.py <same targets> --log    jump.csv`. 出口1は、測定された頂点の高さまたは頂点までの時間が、それ以下以上の量で消されることを意味する 5%. 次に、これらのエッジケースをテストとして記述し、それぞれが何をしたかを報告してください。着陸前に1回のチェックを押して、着陸前に押してランディングダニを放す(以前のリリースと一致させる必要がある)、レッジを出た後にNのマダニを押してください(N = コヨーテのマダニ、次にN + 1)、タップ対ホールド、天井の角に飛び込む  2 px端から外れて。

## ターゲットを体感する

スタートポイント。セレステの列はその公開された`Player.cs`（8 pxタイル、60 Hz）から来ている。これを「正確で鋭い」参考として使うが、唯一の正解とは限らない。

| カーブ | ここから始めましょう | 範囲 | セレステ |
|------|-----------|-------|---------|
| 完全ジャンプ高さ | 3.5タイル | 2-5 | 約3.5タイル（28 px） |
| 頂点までの時間 | 0.35 s | 0.25-0.45 | 約0.37秒 |
| 平地での完全空中時間 | 0.6-0.7 s | 0.5-0.9 | 約0.68秒 |
| タップホップ | 30%分の完全な量 | 15-60% | 約25%（1フレームのタップ） |
| 落下重力 | 1.8倍の上昇 | 1.3-2.5 | 上昇と同じだが、終端速度を低く制限 |
| 終端落下速度 | 18〜25タイル/秒 | 1タイル半までに保持 | 20タイル/秒（高速落下時30タイル/秒） |
| 頂点での吊り下げ | 保持中の半重力と、発射速度の約40%程度以下の垂直速度 | 0.4-0.6 x | 40の105 px/s未満での半重力 |
| コイートタイム | 0.1 s | 0.06-0.15 | 0.1 s |
| ジャンプバッファ | 0.1-0.15 s | 0.05-0.2 | 発行ファイルに含まれていない |
| 地面加速度 | 0.05秒〜0.1秒間の最高速度 | 瞬間から0.2秒間 | 0.09 s |
| 空気制御 | 地面加速度の0.65倍 | 0.5-1.0 | 0.65 x |
| 天井角補正 | 横方向に半タイルまで | 1/4〜1/2タイル | 4 px |
| 壁ジャンプ時のステアリングロック | 0.15 s | 0.1-0.2 | 0.16 s |

ふらつきは、長時間のアピックスホップ、低い終端速度、またはアピックスに至るまでの時間の長さから生じることが多く、対称的な重力だけによるものではない。一つのパラメータを変更し、計算機を再実行する。

## パターン1：フィールドコア

一定の割合で整数フレーム単位でグレースウィンドウをカウントする。浮動小数点のカウントダウン（例：`timer -= dt; if timer > 0`）は、ある速度（0.1秒の50 Hzでは4フレーム、5フレームではない）で1フレームを失い、そのためUnityとGodotでの同じ構築が異なるように感じる。フレームスタンプはその問題を回避し、またUnityの`Update`が`FixedUpdate`を消費するまで押下を記録できる。

```python
# Pseudocode at the fixed tick. y points DOWN. Constants come from jump_tuner.py.
COYOTE_TICKS = round(COYOTE_TIME * TICK_RATE)     # 0.1 s at 60 Hz -> 6
BUFFER_TICKS = round(JUMP_BUFFER * TICK_RATE)     # 0.12 s at 60 Hz -> 7
NEVER = -10**9                                     # initial value of both stamps

tick += 1
if on_floor and velocity.y >= 0:
    last_ground_tick = tick                        # refresh only while standing, not rising
if jump_pressed_this_tick:
    last_press_tick = tick

if tick - last_press_tick <= BUFFER_TICKS and tick - last_ground_tick <= COYOTE_TICKS:
    velocity.y = JUMP_VELOCITY                     # negative = up
    last_press_tick = last_ground_tick = NEVER     # consume both: no second jump from coyote
    if not jump_held:                              # buffered press already released: short hop
        velocity.y *= JUMP_CUT
elif jump_released_this_tick and velocity.y < 0:   # not on the jump tick: cut already applied
    velocity.y *= JUMP_CUT                         # 0.4-0.6; only while rising

g = FALL_GRAVITY if velocity.y > 0 else RISE_GRAVITY
if jump_held and abs(velocity.y) < APEX_THRESHOLD:
    g *= APEX_HANG                                 # 0.5
velocity.y = min(velocity.y + g * dt, MAX_FALL_SPEED)
# then move and collide once; on a ceiling hit try corner correction (refs §4), else zero vy
```

高さの変動には3つの一般的なモデルがある。デフォルトでは、上記のリリースカットを使用する。これは1行で構成されており、固定最小のジャンプ高を提供する。正確なプラットフォームゲームでは、Celesteモデルを使用する。ボタンを保持している間、発進速度を保持し、約0.2秒間保持する。その後、重力が作用する。ボタンを離すことで保持が終了する。3番目のモデルは、ボタンが押された間、重力を2〜3倍に上げる。これにより、最も滑らかなアーカーが得られるが、理解が難しい。一つを選ぶ。二つを組み合わせると、効果が二倍になる。

## エンジンポインタ

- **Godot 4:** が `_physics_process` でコントローラーを実行する；`Input.is_action_just_pressed()` は物理ターンごとに押下を報告するため、その場所では安全である。`is_on_floor()` は `move_and_slide()` 以降に有効である。ボディ API、斜面および移動プラットフォーム：`godot-2d-movement`。
- **Unity 6:** `Rigidbody2D.linearVelocity` (`velocity` は廃止されている)。`Update` に押下を記録する（フラグまたはターン番号を設定）し、`FixedUpdate` で消費する；`FixedUpdate` 内部で「このフレームに押された」呼び出しをポーリングすると、押下が欠落または繰り返しになる可能性がある。yが上向きであるため、上記の符号を反転する。一方向プラットフォーム：`PlatformEffector2D`。
- **Phaser 4 アーケード：** `body.blocked.down` または `body.onFloor()`, `Phaser.Input.Keyboard.JustDown` に `update`；yは下向きです。`phaser-arcade-physics` を参照。

## 注意事項

- **ジャンプ高はフレームレートに依存する**→ 統合は変数で実行されます `dt`. 通常の「重力を加え、次に動かす」ステップピークは、ほぼ短く短くなる  `v0 * dt / 2`(それについては  5%3.5タイルのジャンプで 60 Hzもっと詳しく 30 Hz) 固定のチェックポイントで実行し、シミュレートされた頂点まで設計するか、ハーフステップのアップデートを使用してください(参照 §1) `--integrator half`)
- **コイートウィンドウ内でダブルジャンプ** → ジャンプが発火した際にコイートがゼロになっていない、または最初のタイクで床から離れた状態で上昇中に再びリフレッシュされている。ジャンプ時に両方のタイマを消費し、`velocity.y >= 0` に達したときのみコイートをリフレッシュする。
- **バッファ付きジャンプは常にフル高さ** → リリースが着地する前に発生したため、リリースエッジが上昇ジャンプに到達しない。バッファリングされたジャンプが発火するときの保持状態を確認する。
- **頭をぶつけるとジャンプが継続される** → 天井に衝突した場合、上向きの速度をゼロにし、変動高さの保持を終了する（Celeste では0.05秒の緩和期間を許容する）。
- **プレイヤーが飛ばされたり、速度が2倍になり、移動中のプラットフォームから離れる** → プラットフォームの速度が2回加算されている。Godot の `CharacterBody2D` は離脱時にすでにその速度を加算している（`platform_on_leave`）；Unity の `CharacterController` は完全に乗客を運搬しない（参照 §6）。
- **壁ジャンプは地面ジャンプまたはダブルジャンプを消費する** → 地面・コイート、壁、空気の順にバッファリングされた押下を1つ解決し、明示的な空気ジャンプリフレッシュルールを適用する（参照 §9）。
- **タイルの接合部で引っかかりやすい** → 1タイル単位のボックスコライダー。レベルの衝突を大きな形状に統合し、プレイヤーには1つのカプセルまたは丸いボックスを使用する。
- **薄い床を通り抜ける** → 1ターンあたり半tile以上移動する速度が終端速度に達する。計算機が警告するため、落下速度を上限に設定するか、連続衝突(`physics-tuning`)を有効にする。
- **Unity でのプレス数の喪失** → `FixedUpdate`で入力がポールドされる。`Update`にキャッチする。

## 参考資料

- `references/feel-tuning.md`：ジャンプ計算の導出や半ステップ積分、頂点での吊り下げおよび急速落下コード、天井コーナー補正、一方向の落下透過、エンジンごとの移動プラットフォームの動作、または完全な壁滑りと壁ジャンプ解決のための選択肢を必要とする場合に読み込む
- `scripts/jump_tuner.py --help`：計算機のすべてのオプションとログチェック

関連項目：`level-design`（授業の順序、ペース）, `camera-systems`（プラットフォーム型カメラのデッドゾーンとプレビュー機能）, `game-feel`（着地時の埃、スクラッチ、ヒットストップ）, `input-systems`（再バインド、ゲームパッド、一般入力バッファ）

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- セレステの数値：`Source/Player/Player.cs` における https://github.com/NoelFB/Celeste (MIT、2018年にリリースされたファイル)：`JumpGraceTime` 0.1, `JumpSpeed` -105, `VarJumpTime` 、0.2, `Gravity` 900, `HalfGravThreshold` 40, `MaxFall` 160, `FastMaxFall` 240, `MaxRun` 90, `RunAccel` 1000, `AirMult` 0.65, `UpwardCornerCorrection` 4, `WallJumpForceTime` 0.16, `CeilingVarJumpGrace` 0.05。高さ、頂点時間、タップホップはこれらから 60 Hz で計算された
- Godot 4.7.2：`Input.is_action_just_pressed` が物理ターンごとの動作を記述（doc/classes/Input.xml）
- Unity 6.3 LTS：`Rigidbody2D.linearVelocity`；デフォルトの固定タイムステップ 0.02 秒 (https://docs.unity.com/en-us/engine/6000.3/manual/physics-section/physics-overview/physics-optimization/cpu/frequency)
- Phaser 4.2.1：アーケード `fixedStep` はデフォルトで true に設定；`Keyboard.JustDown` および `body.onFloor()` は配布されたタイプ定義に存在
- ジャンプの高さと時間の方法：Kyle Pittman、『ゲームプログラマー向け数学：より良いジャンプの構築』、GDC 2016
