<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Roblox 物理クエリ、衝突ポリシー、および所有権

衝突グループ、クエリフィルタ、物理的なゲームプレイオブジェクト、またはマルチプレイヤーの所有権/セキュリティテストを設計する際には、この内容を参照してください。

## 3つのフラグを分離

`CanCollide` は物理反応を制御し、`CanTouch` はタッチイベントへの参加を制御し、`CanQuery` は空間クエリの対象資格を制御（クエリパラメータに依存）。各項目を役割によって定義する。典型的なセンサー部品は衝突しないが、接触またはクエリを可能にする場合がある。視覚のみの幾何学はどちらも行わない。世界に登録された名前付き衝突グループ（`Workspace:RegisterCollisionGroup()`、`CollisionGroupSetCollidable()`；`WorldModel` は自身のマトリクスを維持するが、`UseWorkspaceCollisionGroups` がオンの場合にのみ）を使用し、スタジオで実際のマトリクスを確認する。登録コストは部品数に比例するため、編集時または起動時にグループを登録する。古い `PhysicsService` メソッド（`CreateCollisionGroup`、`SetPartCollisionGroup` および類似）は廃止されている。

## クエリ選択

- `Workspace:Raycast(origin, direction, params)` におけるセグメントの最初の表面。方向の大きさは範囲である。
- 球体／ブロック半径／境界の重なりメソッドによる広範な体積候補。アセンブリやターゲットモデルを重複を除去し、境界ボックスの誤検出が重要であれば精緻化します。
- `RaycastParams`/`OverlapParams` をインクルード／エクスクラードインスタンス、衝突グループ、水、結果範囲で構成する。フィルタが安定している場合はパラメータを再利用し、キャラクター生成やストリーミングコンテナが変更された場合は更新する。

クエリ結果は証拠であり、ゲームプレイの承認全体ではありません。サーバー上でアクターの状態、チーム、クールダウン、元の位置、ターゲットのメンバー構成、および権限も検証してください。

## アセンブリおよび所有権のデバッグ

スタジオで `AssemblyRootPart`、`AssemblyMass`、中心質量、アンカー、制約、およびネットワークオーナーの可視化を確認する。自動所有権をテストする前に強制しない。サーバー所有権はシミュレーションの権限を保護するが、サーバーの負荷と遅延を増加させる可能性がある；クライアント所有権は応答性を向上させるが、結果のサーバー検証が必要である。

メカニズムがアンカー状態を変更した場合、所有権を再確認する必要があります。なぜなら、以前の所有権状態が保持されない可能性があるからです。車両の場合、どの乗客がアセンブリを所有するかを明確にし、座席の変更、死亡、切断時に何が起こるかを決定してください。

## 現代的なモーション移行

地図による持続線形制御  `LinearVelocity`または `VectorForce`回転制御 `AngularVelocity`/`Torque`ポーズをとると、以下に `AlignPosition`/`AlignOrientation`. 古いシステムの座標空間、力/トルク限界、付着形状、反応力および所有権の振る舞いを保存し、行動を測定しないでクラス名を置き換えることはない。

`BodyPosition` が各軸に対して異なる力を持つ場合、`AlignPosition.ForceLimitMode` を `PerAxis` に設定（`ForceRelativeTo` が選択したフレーム）；`BodyVelocity` で `MaxForce` がいくつかの軸をゼロにした場合、`LinearVelocity.VelocityConstraintMode` を `Line` または `Plane` に設定する。

## 検証マトリクス

一部および溶接された複数部品のアセンブリをテスト；アンカー付き／アンカーなしの遷移；意図された衝突グループペア；各Can*フラグ；高速および低速移動体；質量の高低；レイミス／レイヒット／フィルタエッジ；重なりの重複除去および最大結果の挙動；クライアントが接近／離脱した際の自動所有権；明示的な所有者切断／死亡；複数クライアントが同時に相互作用；ストリーミングの欠如；完全な一時オブジェクトのクリーンアップ。ゲームプレイの断言にはサーバーが観測した結果を使用する。

## 主要参照

- `https://create.roblox.com/docs/physics/assemblies`
- `https://create.roblox.com/docs/physics/network-ownership`
- `https://create.roblox.com/docs/workspace/raycasting`
- `https://create.roblox.com/docs/workspace/collisions`
- `https://create.roblox.com/docs/reference/engine/datatypes/RaycastParams`
