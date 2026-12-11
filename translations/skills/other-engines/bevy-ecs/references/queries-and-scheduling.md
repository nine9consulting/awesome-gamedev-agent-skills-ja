<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Bevy クエリとスケジューリングの詳細 (0.20)

ECS スキルの奥深さ：クエリフィルタとアクセス、スケジューリングと順序、状態、変更検知、および`Commands`ライフサイクル。0.20特定のスニペットはBevy 0.2及時にコンパイルされた；他のピン留めリリースについては、そのドキュメントと移行ガイドを確認してください。

## コンテンツ

- [解剖学のクエリ](#query-anatomy): フィルタ、`single()`, `iter_many`の結果
- [衝突しないようにアクセスを避ける](#avoiding-conflicting-access)：分離フィルター、`ParamSet`、リソースエンティティ
- [スケジュールと順序](#schedules-and-ordering)：組み込みスケジュール、弱順序、システムセット、実行条件、スケジュールシャッフル
- [状態](#states): `OnEnter`/`OnExit`, `set_if_different`, `DespawnOnExit`
- [変更検知](#change-detection)：`Changed`/`Added`、サマリ・タック
- [コマンドのライフサイクル](#commands-lifecycle)：同期ポイント、`despawn_all`、`&mut World`
- [メッセージと観察者 (0.20)](#messages-and-observers-020)

## 解剖学のクエリ

`Query<D, F>`は**データ**部分`D`（読み書きするデータ）と、オプションの**フィルタ**部分`F`（エンティティを指定し、データを取得しない）を持つ。

```rust
// Data: read Name, write Transform. Filter: must have Player, must NOT have Frozen.
Query<(&Name, &mut Transform), (With<Player>, Without<Frozen>)>
```

一般的なフィルタ：

- `With<T>` / `Without<T>` — エンティティがコンポーネントを持ち/持たない（データのフェッチなし）
- `Added<T>` — `T` がこのシステムが最後に実行された以降に追加された
- `Changed<T>` — `T` が最後の実行以降に追加または変更された（変更検出）
- `Or<(...)>` — フィルタを論理和で結合する

データ部分におけるオプションとエンティティアクセス：

```rust
Query<(Entity, &Transform, Option<&Velocity>)>  // Entity id; Velocity may be absent
```

### 1つのエンティティへのアクセス

クエリがちょうど1つのエンティティ（e.g。プレイヤー）に一致する場合、`single()` および `single_mut()` は 0.16 以降で `Result` を返す（古い `get_single` またはパニックする `single` が置き換えられた）

```rust
fn read_player(q: Query<&Transform, With<Player>>) {
    if let Ok(transform) = q.single() {
        // exactly one Player matched
    }
}
```

`for x in &query` を使用してイテレーションを行うことは常に有効であり、最も安全なデフォルトである

### 複数のエンティティへのアクセス (0.20)

`iter_many`、`iter_many_mut` およびそれらの `unique`/`par_` バリエーションはエンティティのリストを受け取り、0.20 以降では `Result<Item, QueryEntityError>` を返す：消滅したエンティティまたはクエリに一致しないエンティティは `Err` であり、静黙的にスキップされない

```rust
#[derive(Component)]
struct Health(f32);

#[derive(Resource)]
struct Targets(Vec<Entity>);

fn check_targets(targets: Res<Targets>, q: Query<&Health>) {
    for result in q.iter_many(targets.0.iter()) {
        match result {
            Ok(health) => { /* ... */ }
            Err(err) => warn!("stale target: {err}"),
        }
    }
}

// .matched() keeps the pre-0.20 behaviour of skipping missing entities.
fn heal_targets(targets: Res<Targets>, mut q: Query<&mut Health>) {
    let mut iter = q.iter_many_mut(targets.0.iter()).matched();
    while let Some(mut health) = iter.fetch_next() {
        health.0 += 1.0;
    }
}
```

## 衝突しないようにアクセスを避ける

2つのシステムが並列実行できるのは、データアクセスが衝突しない場合に限る。2つのクエリ**1つのシステム内でのアクセス**が同じコンポーネントを変更的に触れる場合、起動時にパニックする。修正方法：

1. **フィルタと非重複** — `With<Player>`と`Without<Player>`の間でセットが重複しないように保証され、そのため両方とも`&mut`できる。
2. **`ParamSet`**セット時  *できる*オーバーラップし、一度に1つずつアクセスしてください。

```rust
fn swap(mut set: ParamSet<(
    Query<&mut Transform, With<A>>,
    Query<&mut Transform, With<B>>,
)>) {
    for mut t in &mut set.p0() { /* ... */ }
    for mut t in &mut set.p1() { /* ... */ }
}
```

3. **リソースエンティティ**— 0.19 以降、各リソースはタグ付けされたエンティティに保存されます `IsResource`非常に広範なクエリ(`Query<Entity>`, `Query<EntityRef>`, `Query<EntityMut>`) それらのエンティティにも一致します。  `Query<EntityMut>`隣には  `Res<T>`スタートアップでパニックになる( `error[B0002]`いつ  `Res`問い合わせのあとに、  `error[B0001]`最初に来るとき、そしてすべての実体を廃止すること  `Query<Entity>`パニックを返す。 マーカーコンポーネントをクエリするか、リソースを除外します。

```rust
use bevy::ecs::resource::IsResource; // not in the prelude

fn inspect(entities: Query<EntityMut, Without<IsResource>>, score: Res<Score>) { /* ... */ }
```

## スケジュールと順序

最も使われる組み込みスケジュール:

- `Startup` — 1回、最初の `Update` 以前
- `Update` — 各フレーム
- `FixedUpdate` — 固定時刻ステップ；決定性が必要な物理やゲームプレイに使用（`time.delta_secs()` を参照も；それは固定ステップである）
- `PreUpdate` / `PostUpdate` — `Update` の周辺でセットアップ／テアダウンの順序を確保する

スケジュール内の順序:

```rust
// Explicit pairwise order.
app.add_systems(Update, (input, movement, collision).chain());

// Named constraints.
app.add_systems(Update, movement.before(collision));
app.add_systems(Update, camera_follow.after(movement));
```

### 弱順序 (0.20)

`.chain_weak()`、`.before_weak()`、および`.after_weak()`は、実際にデータアクセスが衝突するシステム同士の間でのみ順序を維持し、互いにデータを触れないシステムは、順序や並列実行のいずれでもよい。`Commands`をキューする早期のシステムおよび排他的なシステムは、常にその位置を維持する。

```rust
app.add_systems(Update, (tick_ai, tick_audio, tick_particles).chain_weak());
```

スケジューラは、内部可変性、チャネル、原子操作、またはグローバル/`NonSend`状態によって持ち込まれた依存関係を認識できないため、それらに対して`.chain()`を保持する。0.20では、いくつかのビルトインセットに対して弱い順序を設定している（`RenderSystems`、`Core2d`/`Core3d`パス、およびUI `UiSystems` in `PostUpdate`）：そのセットに属するカスタムシステムが、データ依存関係のない前提で、前のセットが最初に終了する必要がある場合、明示的な`.after(...)`が必要になる。

### システムセット

システムを`SystemSet`にグループ化し、全体のフェーズの順序を決定し、共有実行条件を付与する：

```rust
#[derive(SystemSet, Debug, Clone, PartialEq, Eq, Hash)]
enum GameSet { Input, Logic, Render }

app.configure_sets(Update, (GameSet::Input, GameSet::Logic, GameSet::Render).chain());
app.add_systems(Update, read_input.in_set(GameSet::Input));
app.add_systems(Update, (move_units, resolve).in_set(GameSet::Logic));
```

### ラン条件

```rust
use bevy::time::common_conditions::on_timer; // not in the prelude
use std::time::Duration;

app.add_systems(Update, pause_menu.run_if(in_state(AppState::Paused)));
app.add_systems(Update, autosave.run_if(on_timer(Duration::from_secs(30))));
```

### 隠れた順序依存性のテスト (0.20)

順序で順序が整い、ススケジュールが決定的かつ任意にコードが動作するシステムは、無関係な変更が再調整されるまで偶然にのみコードが動作する。 と Bevy's  `debug`特徴、テストでその順序をシャッフルし、いくつかの種を試して、明示的 `.before`/`.after`/ `.chain`制約は保たれる。

```rust
// Cargo.toml: bevy = { version = "0.20", features = ["debug"] }
use bevy::ecs::schedule::ScheduleBuildSettings;

app.edit_schedule(Update, |schedule| {
    schedule.set_build_settings(ScheduleBuildSettings {
        shuffle_seed: Some(seed), // log the seed so a failing order can be replayed
        ..default()
    });
});
```

## 状態

`States`はアプリ全体のモード（メニュー、プレイ中、一時停止）をモデル化する。遷移論理には`OnEnter`/`OnExit`スケジュール、`in_state`を用いて`Update`システムを制御する。

```rust
#[derive(States, Default, Debug, Clone, PartialEq, Eq, Hash)]
enum AppState { #[default] Menu, Playing, Paused }

app.init_state::<AppState>()
   .add_systems(OnEnter(AppState::Playing), spawn_level)
   .add_systems(OnExit(AppState::Playing), cleanup_level)
   .add_systems(Update, gameplay.run_if(in_state(AppState::Playing)));

// Transition from a system:
fn start(mut next: ResMut<NextState<AppState>>) { next.set(AppState::Playing); }

// set() always runs OnExit/OnEnter, even when the target is the current state.
// set_if_different() skips same-state transitions (0.20 name; was set_if_neq).
fn resume(mut next: ResMut<NextState<AppState>>) { next.set_if_different(AppState::Playing); }

// Despawned automatically when Playing exits; no cleanup system needed.
fn spawn_enemy(mut commands: Commands) {
    commands.spawn((Enemy, DespawnOnExit(AppState::Playing)));
}
```

## 変更検知

`Changed<T>` / `Added<T>`フィルタと`Ref<T>`/`Mut<T>`ラッパーにより、システムは変更されたデータのみに反応する——毎フレーム再計算よりもコストが低い。注：`&mut T`を介して書き込むと、その値が同じであっても変更とみなされるため、その影響が重要であれば値チェックを行う必要がある。

コンポーネントは、テーブルごとのサマリタイクをオプトインできる（0.20）。これは、コンポーネントを`Query::contiguous_iter()`で`Ref<T>`を走査し、チャンクの`summary_tick_is_changed()`をチェックして一括テーブルをスキップするコードにのみ効果がある；通常の`Changed<T>`フィルタは、すべてのエンティティのタイクをチェックする。すべての書き込みがわずかにコストが増えるため、頻繁にスキャンされ、まれに書き換えられるコンポーネントにのみオプトインするべきである：

```rust
#[derive(Component)]
#[component(summary_tick)]
struct Inventory(Vec<u32>);
```

## コマンドのライフサイクル

`Commands`の構造変更（スポーン、デスポーン、コンポーネントの挿入/削除、リソースの挿入）は**deferred**であり、次回の同期ポイント（スケジュール段階の終了時）に適用されるため、以下の通りである。

- このフレームにスポーンされたエンティティは、その後のシステム/ステージまでクエリに含まれない。
- `commands.entity(e).despawn()`はエンティティを削除する；0.16以降では、これによりその子供も削除される（旧の明示的な`despawn_recursive`が統合された）。
- `commands.despawn_all::<With<Enemy>>()`（0.20）は、すべての一致するエンティティを1つのバッチ命令でデスポーンする。

```rust
fn spawn_bullet(mut commands: Commands) {
    let id = commands.spawn((Bullet, Transform::default())).id();
    commands.entity(id).insert(Velocity(Vec2::Y * 500.0));
}
```

即時かつ完全な全体へのアクセスのために  `World`(一時的な設定、複雑なクエリ)、専用システムを使用する  `fn(&mut World)`— 並列動作ができないため、控えめに使用してください。 0.20以降  `&mut World`一般的なシステムパラメータであり、次に先に来る必要はありません。  `fn snapshot(mut runs: Local<u32>, world: &mut World)`有効です。 独自の世界アクセスを必要とするパラメータは、依然としてそれと矛盾している。

## メッセージと観察者 (0.20)

システム間の2つのやり取り方法：

- **メッセージ**はバッファリングされ、読み取り側が次回実行時に新しいものを取り出す：ライターよりデータがキューに積まれ、各リーダーは新しいデータをドレインする。フレームごとのストリーム（ダメージ数、入力アクション）に使用する。
- **イベント＋オブザーバー**はプッシュされる：イベントをトリガーすると、すべてのマッチする観察者に即座に実行される（`commands.trigger`はコマンドが適用された時、`world.trigger`は即座に）。一時的な反応に使用する。

```rust
#[derive(Message)]
struct ScoreChanged(u32);

app.add_message::<ScoreChanged>();

fn send(mut writer: MessageWriter<ScoreChanged>) { writer.write(ScoreChanged(10)); }
fn show(mut reader: MessageReader<ScoreChanged>) {
    for msg in reader.read() { info!("+{}", msg.0); }
}
```

```rust
#[derive(Event)]
struct LevelCleared { level: u32 }

app.add_observer(|cleared: On<LevelCleared>| info!("level {} cleared", cleared.level));
fn finish(mut commands: Commands) { commands.trigger(LevelCleared { level: 3 }); }

// Entity-targeted event, observed on one entity.
#[derive(EntityEvent)]
struct Hit { entity: Entity, damage: f32 }

fn spawn_player(mut commands: Commands) {
    commands.spawn((Player, Health(10.0))).observe(|hit: On<Hit>, mut q: Query<&mut Health>| {
        if let Ok(mut health) = q.get_mut(hit.entity) { health.0 -= hit.damage; }
    });
}
fn hit(mut commands: Commands, player: Single<Entity, With<Player>>) {
    commands.trigger(Hit { entity: *player, damage: 4.0 });
}

// Component lifecycle: in 0.20 the component is the event's type parameter.
app.add_observer(|add: On<Add<Player>>| info!("player {} spawned", add.entity));
// Also Insert<T>, Discard<T>, Remove<T>, Despawn<T>.
// 0.17-0.19 wrote On<Add, Player>; 0.16 wrote Trigger<OnAdd, Player>.
```

`EventReader`、`EventWriter`、および`add_event`はもう存在しません。これらのAPIは、最近のほぼすべてのリリースで移動していますので、ピン留めされたバージョンの正確なメッセージ/観察者 API を確認してください。他のバージョンの例をコピーするのではなく、必ず確認してください。
