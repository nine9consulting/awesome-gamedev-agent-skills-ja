<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Unreal Behavior Trees, EQS および StateTree

著者 NPC が UE5 で行う意思決定：行動木はブラックボードを読み取り、デコレーターが枝を制御し、サービスがキーを新しく保ち、EQS が場所またはターゲットを選択し、AIコントローラーがすべてを実行する。StateTree はモードベースAIの代替案である。**UE 5.8** をターゲットとする。

## 使いどころ

- `BT_`/`BB_` アセットの作成または修正、デコレーター、サービス、カスタム `BTTask`/`BTService`/`BTDecorator` C++ ノード、または行動木を実行するAIControllerの作成または修正
- EQSクエリの作成またはデバッグ（`EQS_`アセット、Run EQS Query、EQS Testing Pawn）
- AIの構築においてStateTree（`ST_`アセット、`UStateTreeAIComponent`）を使用するか、BTと組み合わせる

***否定* を使用する場合：** 自分で行動木やユーティリティAIの実行環境を構築する場合（Unrealのアセットを外側で使用）→ `ai-behavior-trees-utility-ai`。AIアーキテクチャやエンジンに依存しないステアリングおよびパスフィンドを採用する場合 → `game-ai`。PawnおよびControllerクラス自体の設計時 → `unreal-cpp-gameplay`。

## 行動木かStateTreeか？

UE 5.8に同梱されているものと、Behavior Trees の両方が非推奨ではありません。 デフォルト: **プロジェクトがすでに使用しているものをそのまま保持する**. 新しいAIを選ぶには、選ぶこと  StateTree動作が、明示的な遷移(パトロール、アラート、戦闘)を持つ一連のモードであり、Blackboard値が変更された際に再評価が必要な優先リストである行動ツリーの場合。 また、BTタスクも統合されています  `Run State Tree`(`UBTTask_RunStateTree`) 実行します  StateTree枝の中に、そして  StateTree独自のRun Envクエリタスクがあります EQS.  StateTreeAIには、  **StateTree**そして  **GameplayStateTree**プラグインと  `UStateTreeAIComponent`AIControllerでは、以下の資産を使用しています  StateTreeAIコンポーネントのスキーマ。 最初のシステムの横に2つ目のシステムを追加する前に尋ねてください。

## 作業手順

1. **プロジェクトをまず読むこと** は `EngineAssociation` を `.uproject` で確認（このスキルは5.8に該当）。既存のAIアセットとクラスをリストアップし、それらを拡張するようにする：`find Content -name "BT_*" -o -name "BB_*" -o -name "EQS_*" -o -name "ST_*"` および `grep -rn "AAIController\|RunBehaviorTree\|UStateTreeAIComponent" Source`。C++ AIコードには `"AIModule"` がモジュールの `*.Build.cs` に存在する必要がある。
2. **ブラックボード（`BB_`）から始める** AIが記憶している事実1つにつき1キーが入力される（`TargetActor`、`LastKnownLocation`、`bIsInvestigating`）。このアセットがツリーに参照されている
3. **コントローラーから実行する**ペイントのAIコントローラーが`RunBehaviorTree(BT)`を呼び出し、`OnPossess`でブラックボードを初期化する。ペイントの*AIの自動占有*を"ワールドに配置またはスポーン"に、*AIコントローラークラス*を設定する.
4. **ツリーを構築する**のルートセレクタ（戦闘、それ以外は調査、それ以外はパトロール）と、すべてのステップが成功しなければならないシーケンスを設定する。各優先度ブランチにブラックボードデコレータを配置し、**観察者による中止**を設定して、キーの変更により進行中のブランチが中断されるようにする.
5. **サービスによってキーを常に新しくする**が必要なブランチ（認識、距離チェックなど）に適用する。サービスは、そのブランチがアクティブである間のみタイクを実行する.
6. **「どこか」「何が」の質問にはEQSを使用** (ポイントカバー、最も近いアイテム拾取): **実行 EQS クエリ**タスクを追加し、そのクエリテンプレートと、最良アイテムを受信するブラックボードキーを設定し、クエリ設定を通じてパラメータを渡す。
7. **カスタムノードを記述します  C++内蔵ができない場合に限り**；以下の参照を読み取る
8. **確認する（Verifyを参照）**

## パターン

### 行動木を実行するAIコントローラー（C++）

```cpp
void AEnemyAIController::OnPossess(APawn* InPawn)
{
    Super::OnPossess(InPawn);
    if (BehaviorTree)                  // UPROPERTY(EditAnywhere) TObjectPtr<UBehaviorTree>
    {
        RunBehaviorTree(BehaviorTree); // also initializes the Blackboard the BT references
    }
}

void AEnemyAIController::SetTarget(AActor* Target)
{
    if (UBlackboardComponent* BB = GetBlackboardComponent())
    {
        BB->SetValueAsObject(TEXT("TargetActor"), Target); // must match the BB key name
    }
}
// BB->ClearValue(TEXT("TargetActor")) drops the tree back to a lower-priority branch.
```

### 反応型優先ツリー

```text
ROOT
└── Selector
    ├── Sequence   [Blackboard: TargetActor Is Set, Observer Aborts: Both]
    │     ├── MoveTo (TargetActor)
    │     └── Attack
    ├── Sequence   [Blackboard: LastKnownLocation Is Set, Observer Aborts: Lower Priority]
    │     ├── MoveTo (LastKnownLocation)
    │     └── Wait 3s, then clear the key
    └── Sequence   (patrol)
          ├── Run EQS Query (EQS_NextPatrolPoint -> PatrolLocation)
          └── MoveTo (PatrolLocation)
```

`Both`戦闘ブランチとは、瞬間を戦い始めるという意味である  `TargetActor`設定され、クリアされた瞬間にそのままにしてください。

## 確認

実際に実行したものを指定してください。アセットの読み込みはテストではありません。

1. **コンパイル**モジュール（Windows: `Engine/Build/BatchFiles/Build.bat <Project>Editor Win64    Development -Project="<path>.uproject" -WaitMutex`；LinuxおよびmacOSは`Engine/Build/BatchFiles/Linux/Build.sh`または`Mac/Build.sh`を使用する、プラットフォームに合わせて）を構築し、すべてのファイルのエラーおよび警告を修正する.
2. **アセットの検証：** `UnrealEditor-Cmd <Project>.uproject -run=DataValidation -unattended` はプロジェクトのアセットバリデーターを実行し、報告されたすべてのエラーを修正する.
3. **機能テストで動作を確認します。** 小規模なテストマップに NPC、ターゲット、およびテストを待機する数秒後にBlackboardキーまたはNPCまでの距離を確認してターゲットに到達したかどうかをチェックし、`FinishTest`を呼び出すFunctional Testアクターを配置する。ヘッドレスで実行し、終了ステータスを読み取り、報告：`UnrealEditor-Cmd <Project>.uproject -ExecCmds="Automation RunTest Project.Functional Tests;Quit" -unattended -nullrhi -ReportExportPath="<dir>"`。テストパスが不明な場合はまず`-ExecCmds="Automation List;Quit"`を実行する。**機能テストエディタ**プラグインが有効である必要がある。マップがレンダラーなしで実行できない場合は、`-nullrhi`を`-RenderOffscreen`に置き換える（GPUが必要）.
4. **エディタ内で実行が必要な場合、ユーザーに確認を取る** PIEを開始するには、ゲームプレイデバッガーのアポストロフィーキーを押す（またはPIEが実行されている間、行動ツリー編集器を開く）と、強調されているブランチとリアルタイムBlackboardの値を報告する。EQSの結果も視覚ログで表示される.
5. **オプション：** Epicの`unreal-mcp`スキルがインストールされており、エディタのMCPサーバーが稼働している場合、行動ツリーおよびStateTreeアセットをリアルタイムで確認できる。上記のチェックにはそれが必要ない.

## 注意事項

- **AIが開始されません：** パイオンがAIコントローラー（自動所有AI、AIコントローラークラス）によって所有されていない、または`RunBehaviorTree`が実行されていない。
- **`MoveTo`が即座に失敗する：** ナビメッシュが存在しない（ナビメッシュボーダー範囲ボリュームを追加し、パスを再構築する）か、目標がナビメッシュ外にある
- **ツリーがキー変更を無視します：**のデコレータのObserverAbortsは`None`である。`Self`は条件が失敗したときに自らのブランチを中断し、`Lower Priority`はその右側のブランチを中断させ、`Both`は両方を行う。
- **タスクがツリーをブロックします：**が`InProgress`を返し、`FinishLatentTask`を呼び出していなかった、またはその中断パスが終了しなかった場合。
- **バグは複数のNPCが存在する場合にのみ発生する** カスタムタスクがメンバー変数に実行状態を保持している。非インスタンスノードは、すべてのAIがそのアセットを使用するため共有されている；AIごとの状態はノードメモリに保持する。
- **ブラックボードのキーにタイプミスがある** `SetValueAsObject("Taget", ...)` は何もしない。静黙的に動作する。キー名のため、`FBlackboardKeySelector` や共有定数を使用する。
- **シーケンスとセレクタが入れ替わっている** シーケンスは最初の失敗時点で停止（AND）、セレクタは最初の成功時点で停止（OR）
- **EQS は異常な結果を返す：** がルートに接続された最も左側のジェネレーターのみが動作する。レベル内で EQS テストパーンを使用してデバッグし、ツリーを責める前に確認する。
- **EQS がクライアントで見つからない：** EQS はサーバー側AIである。5.8ではクライアントビルドからクエリアセットを削除できる (`bStripFromClientBuilds` )ため、クライアントコードではそれを実行してはならない。
- **StateTree の編集内容が PIE に反映されない：** ツリーが古くなっている。5.8ではエディタ上で古くなった StateTrees をマークし、アセットを再コンパイルする必要がある。

## 参考資料

- `references/custom-bttask.md` を読む前に C++ `UBTTaskNode` を書くこと：即時タスクと遅延タスク、AIノードごとのメモリ、`AbortTask`、タイプされたBlackboardアクセス、キー選択子、カスタムサービスおよびデコレーターのベースクラス。
- Epicドキュメント：[行動木](https://dev.epicgames.com/documentation/unreal-engine/behavior-trees-in-unreal-engine), [EQS ユーザーガイド](https://dev.epicgames.com/documentation/unreal-engine/environment-query-system-user-guide-in-unreal-engine), [StateTree](https://dev.epicgames.com/documentation/unreal-engine/state-tree-in-unreal-engine), [機能テスト](https://dev.epicgames.com/documentation/unreal-engine/functional-testing-in-unreal-engine)。

## 関連 Skills

- `ai-behavior-trees-utility-ai`：手書きのBTおよびユーティリティAI実行時、どのエンジンでも。
- `game-ai`：FSM、BT、ステアリング、またはパスファインディングの選択。
- `unreal-cpp-gameplay`：AIControllerおよびPawnクラス、モジュールの設定。
- `fps-shooter`、`tower-defense`：敵AIを構成するジャンル。

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- 現在のリリース：UE 5.8（5.8.4 ホットフィックス、2026年10月）。UE 5.9はプレビュー中（2026年11月9日以降）であり、コピーを取らない限りプロジェクトを移行しないでください.
- 5.8：StateTree が開始状態、コンパイラマネージャー、古くなったもの追跡、オプトインによるキュー付きコンパイル（デフォルトで無効、`StateTree.Compiler.EnableQueuedCompilation*` cvars）を獲得し、`UEnvQuery` が `bStripFromClientBuilds` を獲得した。
- 5.9 プレビュー：StateTrees は Blueprint または Python スクリプトから編集可能であり、ナビメッシュは徐々に構築できる。
- ソース：[UE 5.8 リリースノート](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-8-release-notes?application_version=5.8)、[UE 5.9 プレビューリリースノート](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes)、[GameplayStateTreeModule API](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/GameplayStateTreeModule?application_version=5.8)、[自動化テストの実行](https://dev.epicgames.com/documentation/unreal-engine/run-automation-tests-in-unreal-engine)。
