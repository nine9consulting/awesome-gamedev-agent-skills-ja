<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Bevy ECS

Bevy ゲームの構造とデバッグは、その ECS に基づいて行う。新規コードは **Bevy 0.20**（`bevy = "0.20"` が最新の 0.20.x パッチに解決）をターゲットとする。Bevy はすべてのマイナーリリースでAPIを破壊するため、プロジェクトがピンしているバージョンが正しい構文を決定する。

## 使いどころ

- `App`を接続し、コンポーネントやリソースを定義し、システムを書く、それらを順序付けし、状態やタイマーで制御し、メッセージやオブザーバーでデータを渡す。
- クエリ衝突によるパニック、見えないエンティティ、順序のバグ、あるいは古いBevyリリースからコピーされたコードの修正。

**使用しない場合：** レンダリングパイプライン、カスタムシェーダー、UI レイアウトおよび音声はこのスキルの範囲外であり、AIおよび生成アルゴリズムは `game-ai` / `procedural-gen` に移行する。

## 作業手順

1. **まずピンされたバージョンを確認してください.** `Cargo.toml` は要件を示し、`Cargo.lock` は解決された `bevy` バージョンを示す。これを維持し、マイナーリリースの移行はそのリリースの移行ガイドに従って別途実施する。スニペットを2つのマイナーリリースの間で混ぜてはならない。Bevy 0.20 は Rust 1.97.1 以上（`rustc --version`）が必要であり、それに対応する `rustup update stable` で更新する。
2. **データをモデル化する。** エンティティごとのデータは `#[derive(Component)]` であり、一意のデータ（スコア、設定）は `#[derive(Resource)]` である。エンティティをコンポーネントのタプルとしてスパーンする。必要なコンポーネントが残りを埋める（`commands.spawn(Camera2d)` は `Transform`、`Camera` および仲間たちを追加する）。
3. **システムをシンプルな関数として記述する** のパラメータがアクセスを宣言している：`Query<D, F>`、`Res`/`ResMut`、`Commands`、`MessageReader`/`MessageWriter`、`Single`。アクセスが競合しないシステムは並列で実行され、順序は保証されない。
4. **必要なものだけを順序付けする**(`.chain()`, `.before`/`.after`, `SystemSet`s) とゲート付き `run_if`. グループ機能 `Plugin`s. スケールモーションによる  `time.delta_secs()`あるいは、それを入れて `FixedUpdate`.
5. **検証を行う。** `cargo check` を実行し、変更したルールごとにヘッドレス `App` テスト（下記パターン）で `cargo test` を実行し、その後 `cargo run` を実行して最初のパニックを読み取る：Bevy はスケジュールが初めて実行されるときにシステムパラメータの競合を報告し、エラーコードとリンクを含む。どのテストを実行したかを報告する。クリーンな `cargo check` はただコンパイルされたことを示すだけである。変更が視覚的であれば、ユーザーがゲームを実行し、見た内容を報告してもらう。

## パターン

### スポーンとフィルタリング

```rust
#[derive(Component)]
struct Player;
#[derive(Component)]
struct Velocity(Vec2);

fn setup(mut commands: Commands) {
    commands.spawn(Camera2d);
    commands.spawn((Player, Velocity(Vec2::new(150.0, 0.0)), Transform::default()));
}

fn move_players(time: Res<Time>, mut q: Query<(&Velocity, &mut Transform)>) {
    for (v, mut t) in &mut q {
        t.translation += v.0.extend(0.0) * time.delta_secs();
    }
}

// Two &mut Transform queries in one system must be provably disjoint.
fn separate(
    mut players: Query<&mut Transform, With<Player>>,
    mut others: Query<&mut Transform, Without<Player>>,
) { /* ... */ }
```

### 順序付け、実行条件、プラグイン

```rust
struct GameplayPlugin;
impl Plugin for GameplayPlugin {
    fn build(&self, app: &mut App) {
        app.insert_resource(Score(0))
            .add_systems(Startup, setup)
            // damage must resolve before deaths are checked
            .add_systems(Update, (apply_damage, check_deaths).chain())
            .add_systems(Update, spawn_wave.run_if(in_state(AppState::Playing)));
    }
}
```

### ヘッドレステスト（実行するチェック）

`MinimalPlugins`は時間とスケジューラーランナーを提供し、ウィンドウやGPUを持たないため、これは純粋な`cargo test`の下で実行される。手動で時間の進みを制御することで、移動が決定論的になる。

```rust
#[cfg(test)]
mod tests {
    use super::*;
    use bevy::time::TimeUpdateStrategy;
    use std::time::Duration;

    #[test]
    fn player_moves_at_its_velocity() {
        let mut app = App::new();
        app.add_plugins(MinimalPlugins)
            .insert_resource(TimeUpdateStrategy::ManualDuration(Duration::from_millis(100)))
            .add_systems(Update, move_players);
        let id = app.world_mut().spawn((Velocity(Vec2::X * 10.0), Transform::default())).id();
        for _ in 0..5 {
            app.update();
        }
        // The first update has a zero delta, so 5 updates advance 4 x 0.1 s.
        let x = app.world().get::<Transform>(id).unwrap().translation.x;
        assert!((x - 4.0).abs() < 1e-4, "x = {x}");
    }
}
```

全体世界のアサートには`app.world_mut().query_filtered::<&Health, With<Player>>()`と`.single(world)`を使用する。状態には`bevy::state::app::StatesPlugin`と`MinimalPlugins`の隣接が必要。

## 注意事項

- **パニック`error[B0001]: Query<…> in system … accesses component(s) Transform in a way   that conflicts with a previous system parameter`** → 1つのシステム内で2つのクエリが同じコンポーネントを可変にアクセスできる。`With`/`Without` でそれらを分離させ、または `ParamSet` を使用する.
- **`Query<EntityMut>`（または広範な`Query<Entity>`によるデスポーンループ）と`Res<T>`の隣接がパニックを引き起こす**→ 0.19以降、すべてのリソースはタグ付けされたエンティティ上に存在します `IsResource`広範なクエリもリソースと一致する。 エラーは  `B0002`いつ  `Res`問い合わせのあとに来ます。  `B0001`先に来るとき。 マーカーを自分で照会するか、追加してください  `Without<IsResource>`(`use bevy::ecs::resource::IsResource`)
- **"`Component` のトレイトの実装が競合している"** `Resource`と`Component`を1つのタイプで派生させた後→0.19以降、`Resource`は`Component`を意味します。`Resource`を単独で派生させます。
- **クエリ内でスポーンされたエンティティがシステム内で見つからない** → `Commands` は次の同期ポイントに遅延されます。別のシステムで読み取り、またはスパワーパターン後に読み取りを依頼してください。
- **何かはシステムの順序に依存してしか動作しない** → 順序のないシステムは、安定したが任意の順序で実行され、無関係な変更によって順序が再配置される。実際の制約を追加し、テストで `ScheduleBuildSettings::shuffle_seed` (0.20, `debug` フィーチャ; 参照を参照) を使用して隠れた制約を洗い出す.
- **ヘッドレステストでは、最初の更新時に動きが見られない** → 最初の `app.update()` はデルタがゼロである。上記のテストのように、1つ追加の更新またはN−1ステップでのアサートを行う.
- **`delta_seconds()` が見つからない** → 0.15で`delta_secs()` / `elapsed_secs()`に名前が変更されました。古い名前は消えています。
- **`Camera2dBundle` / `SpriteBundle` が見つからない** → 0.16でバンドルが削除されました。コンポーネント（`Camera2d`、`Sprite`、`Transform`）をスポーンし、必要なコンポーネントが自動で埋め込まれます。
- **`EventReader` / `EventWriter` / `add_event` が見つからない** → バッファされたイベントがメッセージに変換された: `#[derive(Message)]`, `MessageReader`, `MessageWriter::write`, `app.add_message::<T>()`. パッシュスタイルのイベントは `#[derive(Event)]` と観測者を使用する.
- **`On<Add, Player>`: "構造体は1つのジェネリック引数を取るが、2つのジェネリック引数が提供された"** → 0.20でコンポーネントがライフサイクルイベントに移動した: `On<Add<Player>>` (また `Insert<T>`, `Discard<T>`, `Remove<T>`, `Despawn<T>`).
- **ピッキング観察者で `Pointer<Click>` が見つからない** → 0.2及後、ポインタイベントがフラット化された: `On<PointerClick>` / `On<PointerPress>` を観測し、`click.pointer.position` を読み取る (a `Vec2`).
- **`OnExit` / `OnEnter` は「現在の状態に切り替わる」ときに実行される** → `NextState::set` は常に遷移する。`set_if_different` (0.20名前) を使用する。古い `set_if_neq` は変更検出メソッドとして無関係なものに解決され、"can't compare `NextState<S>`" と失敗する.
- **`Name::new(text.as_str())` から "`text` が長生きしない"** → 0.20以降、`Name` は `&'static str` または所有する `String` を取り得る: `Name::new(format!("Enemy {id}"))`.
- **オーバーラップするスプライトが0.20に移行した後、描画順序が交換される** → スプライトは `Mesh2d` パスを通じてレンダリングされ、等価`z`順序は決まらなかった。重なり合うスプライトにはそれぞれ異なる `z` 値を割り当てる.

## 参考資料

- タスクが上記のパターンを超えて読み取るとき、`references/queries-and-scheduling.md` を読み、フィルタと `single()`、`iter_many` の結果、`ParamSet`、スケジュールと `SystemSet`、0.20の弱順序とスケジュールシャッフル、`States` と `DespawnOnExit`、変更検出とサマリタイク、`Commands` ライフサイクルと `despawn_all`、排他的 `&mut World` システム、およびメッセージ/観察子構文を含む

## 関連 Skills

- `game-ai`, `procedural-gen` — ポータブルなアルゴリズムとしてシステムに実装できる
- `physics-tuning` — 固定ステップと衝突判定の体験；`shader-programming` — シェーダー技術。
- `pygame-core`, `love2d-core` — 小規模プロジェクト向けの軽量エンジン。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- Bevy 0.20.0 は 2026-10-08 に、0.20.1 は 2026-10-28 にリリースされた。0.20.1 はメンテナンスリリース（バグ修正、API に関する変更なし）であり、0.19.0 は 2026-0-19 にリリースされた。
- 毎回の 0.20 API におけるこのスキルおよびその参照資料において、Gotchas およびヘッドレステストのパニックメッセージは、`bevy = "=0.20.1"`（デフォルト機能をオフ、`bevy_state`、`bevy_log`、`debug`）で Rust 1.99 でコンパイル・実行された。`Camera2d`、`Sprite` およびポインタイベントは、リリースノートおよび移行ガイドのみで確認された。
- 移行ガイドでは廃止された `set_if_neq` フラグワッパーが追加されたと述べているが、`bevy_state` 0.20.1 にはいずれも含まれていない：`NextState` には `set`、`set_if_different`、`reset`（[docs.rs](https://docs.rs/bevy_state/0.20.1/bevy_state/state/enum.NextState.html)）のみがある。
- ソース: [crates.io bevy](https://crates.io/crates/bevy), [v0.20.1 リリース](https://github.com/bevyengine/bevy/releases/tag/v0.20.1), [v0.20.1 `Cargo.toml`](https://github.com/bevyengine/bevy/blob/v0.20.1/Cargo.toml) (`rust-version`), [Bevy 0.20 リリースノート](https://bevy.org/news/bevy-0-20/), [0.19から0.20への移行ガイド](https://bevy.org/learn/migration-guides/0-19-to-0-20/).
