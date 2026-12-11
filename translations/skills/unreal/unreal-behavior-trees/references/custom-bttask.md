<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# C++ におけるカスタム BTタスク（UE 5.8）

奥行き `unreal-behavior-trees`カスタム行動ツリータスクノードの作成 C++. 行動樹の資料および行動図に対して確認済み  `UBTTaskNode`API. と、  `AIModule`依存関係 `*.Build.cs`.

コンテンツ：
- 即時タスク（すぐに返却）
- ラテンタスクリ（時間経過で終了、AIノードごとのメモリ、`AbortTask`）
- タイプのBlackboard値の読み書き
- 備考：ノード名、所有者アクセス、キー選択子、カスタムサービスおよびデコレーター

## 即時タスク（すぐに返却）

```cpp
// BTTask_ClearTarget.h
#pragma once
#include "CoreMinimal.h"
#include "BehaviorTree/BTTaskNode.h"
#include "BTTask_ClearTarget.generated.h"

UCLASS()
class MYGAME_API UBTTask_ClearTarget : public UBTTaskNode
{
    GENERATED_BODY()
public:
    UBTTask_ClearTarget();
    virtual EBTNodeResult::Type ExecuteTask(UBehaviorTreeComponent& OwnerComp,
                                            uint8* NodeMemory) override;

    // Exposes a Blackboard key picker in the BT editor.
    UPROPERTY(EditAnywhere, Category = "Blackboard")
    FBlackboardKeySelector TargetKey;
};
```

```cpp
// BTTask_ClearTarget.cpp
#include "BTTask_ClearTarget.h"
#include "BehaviorTree/BlackboardComponent.h"

UBTTask_ClearTarget::UBTTask_ClearTarget()
{
    NodeName = "Clear Target";
}

EBTNodeResult::Type UBTTask_ClearTarget::ExecuteTask(UBehaviorTreeComponent& OwnerComp,
                                                     uint8* NodeMemory)
{
    if (UBlackboardComponent* BB = OwnerComp.GetBlackboardComponent())
    {
        BB->ClearValue(TargetKey.SelectedKeyName);
        return EBTNodeResult::Succeeded;     // done now
    }
    return EBTNodeResult::Failed;
}
```

`EBTNodeResult::Type` の値：`Succeeded`、`Failed`、`Aborted`、`InProgress`。

## 潜伏タスク（時間がかかるまで完了）

`InProgress` を返し、作業が完了したときに `FinishLatentTask` を呼び出す（e.g。タイマー、非同期クエリ、またはデリゲートコールバック）。タスクはデフォルトで **インスタンス化されていない** されている：1つのノードオブジェクトがすべてのAIが実行するツリーで共有されるため、各実行の状態（ここではタイマーハンドル）はノードのインスタンスメモリに格納され、メンバー変数には保存されない。

```cpp
// BTTask_WaitRandom.h
#pragma once
#include "CoreMinimal.h"
#include "BehaviorTree/BTTaskNode.h"
#include "BTTask_WaitRandom.generated.h"

struct FBTWaitRandomMemory
{
    FTimerHandle TimerHandle;
};

UCLASS()
class MYGAME_API UBTTask_WaitRandom : public UBTTaskNode
{
    GENERATED_BODY()
public:
    virtual EBTNodeResult::Type ExecuteTask(UBehaviorTreeComponent& OwnerComp,
                                            uint8* NodeMemory) override;
    virtual EBTNodeResult::Type AbortTask(UBehaviorTreeComponent& OwnerComp,
                                          uint8* NodeMemory) override;

    virtual uint16 GetInstanceMemorySize() const override { return sizeof(FBTWaitRandomMemory); }
    virtual void InitializeMemory(UBehaviorTreeComponent& OwnerComp, uint8* NodeMemory,
                                  EBTMemoryInit::Type InitType) const override
    {
        InitializeNodeMemory<FBTWaitRandomMemory>(NodeMemory, InitType);
    }
    virtual void CleanupMemory(UBehaviorTreeComponent& OwnerComp, uint8* NodeMemory,
                               EBTMemoryClear::Type CleanupType) const override
    {
        CleanupNodeMemory<FBTWaitRandomMemory>(NodeMemory, CleanupType);
    }

    UPROPERTY(EditAnywhere, Category = "Wait") float MinTime = 1.f;
    UPROPERTY(EditAnywhere, Category = "Wait") float MaxTime = 3.f;
};
```

```cpp
// BTTask_WaitRandom.cpp
#include "BTTask_WaitRandom.h"
#include "BehaviorTree/BehaviorTreeComponent.h"
#include "TimerManager.h"

EBTNodeResult::Type UBTTask_WaitRandom::ExecuteTask(UBehaviorTreeComponent& OwnerComp,
                                                    uint8* NodeMemory)
{
    UWorld* World = OwnerComp.GetWorld();
    if (!World) return EBTNodeResult::Failed;

    FBTWaitRandomMemory* Memory = CastInstanceNodeMemory<FBTWaitRandomMemory>(NodeMemory);
    const float Delay = FMath::FRandRange(MinTime, MaxTime);

    // Weak pointer: the component can be destroyed before the timer fires.
    TWeakObjectPtr<UBehaviorTreeComponent> WeakComp(&OwnerComp);
    World->GetTimerManager().SetTimer(Memory->TimerHandle,
        FTimerDelegate::CreateWeakLambda(this, [this, WeakComp]()
        {
            if (UBehaviorTreeComponent* Comp = WeakComp.Get())
            {
                FinishLatentTask(*Comp, EBTNodeResult::Succeeded);   // resumes the tree
            }
        }), Delay, /*bLoop*/ false);

    return EBTNodeResult::InProgress;        // tree waits on this node until FinishLatentTask
}

EBTNodeResult::Type UBTTask_WaitRandom::AbortTask(UBehaviorTreeComponent& OwnerComp,
                                                  uint8* NodeMemory)
{
    // A higher-priority branch took over: cancel the pending timer so it can't finish later.
    if (UWorld* World = OwnerComp.GetWorld())
    {
        World->GetTimerManager().ClearTimer(
            CastInstanceNodeMemory<FBTWaitRandomMemory>(NodeMemory)->TimerHandle);
    }
    return EBTNodeResult::Aborted;
}
```

`AbortTask` が即時終了できる場合、`Aborted` を返す。それ以外は `InProgress` を返し、`FinishLatentAbort(OwnerComp)` を後に呼び出す。

## タイプのBlackboard値の読み書き

```cpp
UBlackboardComponent* BB = OwnerComp.GetBlackboardComponent();
AActor* Target  = Cast<AActor>(BB->GetValueAsObject(TargetKey.SelectedKeyName));
FVector Loc     = BB->GetValueAsVector(TEXT("LastKnownLocation"));
BB->SetValueAsBool(TEXT("bIsInvestigating"), true);
```

## 補足

- コンストラクタで `NodeName` を設定することで、行動木グラフ内で明確に読み取れる。
- `OwnerComp.GetAIOwner()` が `AAIController` を提供し、`GetAIOwner()->GetPawn()` が制御するパワーノードを提供する。これらを使用し、ワールドポインタのキャッシュを避ける。
- インスタンスごとにメモリを必要とするノード（カウンタ、ハンドルなど）の場合、`GetInstanceMemorySize`をオーバーライドし、`InitializeNodeMemory<T>`または`CleanupNodeMemory<T>`でブロックを構築・破棄し、`CastInstanceNodeMemory<T>`で読み取る（上記のラテンタスケルトンの例と同様）。非インスタンスノード上のメンバーUPROPERTYはすべての使用に共有され、それらを読み取り専用の設定と扱う。
- シンプルな`FBlackboardKeySelector`はエディタですべてのキーを提供し、解決されるまで`SelectedKeyName`のみが使用可能。`UBTTask_BlackboardBase`から派生することで、`BlackboardKey`を`InitializeFromAsset`で解決できるようになる。独自のセレクタを使用する場合、コンストラクタ内でタイプフィルターを追加（e.g. `AddObjectFilter`）し、`ResolveSelectedKey`を`InitializeFromAsset`で呼び出す。
- カスタム **サービス** は `UBTService` を継承し、`TickNode` を上書きする。カスタム **デコレーター** は `UBTDecorator` を継承し、`CalculateRawConditionValue` を上書きする。
