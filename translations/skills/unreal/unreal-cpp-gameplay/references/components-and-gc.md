<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# コンポーネント、ガベージコレクションおよびリプリケーションの基礎（UE 5.8 C++）

`unreal-cpp-gameplay`の深さ。ゲームプレイフレームワークドキュメントおよびUE5 C++のプログラミングリファレンスと照合。コンポーネントの作成/アタッチ、UPROPERTY/GC所有権ルール（新規開発者が誤解しやすい部分）および最小限のリプリケーション例をカバー。

コンテンツ：
- コンストラクタと実行時でのコンポーネントの作成とアタッチ
- ガベージコレクションの所有権（`UPROPERTY`, `TObjectPtr`, `TWeakObjectPtr`, `TStrongObjectPtr`, `FGCObject`）
- 反射データに関してUSTRUCTとUENUM
- 最小限のリプリケーション（`ReplicatedUsing`, `DOREPLIFETIME`）
- 注意事項

## コンポーネントの作成とアタッチ

デフォルトのサブオブジェクトはコンストラクタ内で作成される；実行時コンポーネントは`NewObject`＋`RegisterComponent`を使用する。

```cpp
// In the constructor — built into the Class Default Object, editable in the Blueprint subclass.
ACharacterBase::ACharacterBase()
{
    SpringArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("SpringArm"));
    SpringArm->SetupAttachment(RootComponent);          // attach to an existing component
    SpringArm->TargetArmLength = 300.f;

    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(SpringArm);                 // socket chain: root -> arm -> camera
}
```

```cpp
// At runtime (e.g. add a component after spawn):
UAudioComponent* Audio = NewObject<UAudioComponent>(this);
Audio->RegisterComponent();                              // required, or it won't tick/render
Audio->AttachToComponent(RootComponent, FAttachmentTransformRules::KeepRelativeTransform);
```

- `CreateDefaultSubobject`です  **only**コンストラクタで有効。後でそれを使用してアサトします。
- `SetupAttachment`はコンストラクタ時の階層構造に使用；`AttachToComponent`は実行時呼び出しに使用。

## ガベージコレクションの所有権（#1の新規クラッシュ）

UEのガベージコレクタは、反射された参照を通じて到達可能な`UObject`のみを保持する。raw`UObject*`メンバーが`UPROPERTY`でない場合、GCには見えず、収集され、ドanglingポインタが残る。

```cpp
UPROPERTY()                                  // GC sees it -> stays alive while this owner lives
TObjectPtr<UMyDataObject> Data;

UPROPERTY()
TArray<TObjectPtr<AActor>> Tracked;          // containers of UObjects also need UPROPERTY

UMyDataObject* Raw;                           // BUG: not tracked; may be GC'd -> crash
```

ルール:
- すべての `UObject`/Actor ポインタが持続する必要がある場合、`UPROPERTY` を設定（`TObjectPtr<T>` を使用 UE5；raw ポインタはまだコンパイル可能だが、`TObjectPtr` はエディタでのアクセス追跡を追加）
- シンプルな C++ データ（整数、FStrings、FVectors、POD の USTRUCT）はこれに必要ない — それは値で所有されているからである
- UObject を作成し、UPROPERTY の所有者がいない場合（まれ）は、`AddToRoot()` でピンを設定し、`RemoveFromRoot()` で解放するが、適切な所有を優先する
- シンプルな C++ クラス（UObject ではない）は `UPROPERTY` を使用できない。その場所に UObject を `TStrongObjectPtr<T>` で保持するか、`FGCObject` を継承し、`AddReferencedObjects` で報告する（これには `GetReferencerName` も必要）
- 参照する必要がある参考資料について  *否定*ターゲットを存続させる(キャッシュされたターゲットアクター、リスナー)、使用する  `TWeakObjectPtr<T>`そして、チェックしてください `IsValid()`/ `Get()`使用する前に。

## 反射データに関してUSTRUCTとUENUM

```cpp
UENUM(BlueprintType)
enum class EWeaponType : uint8 { Pistol, Rifle, Shotgun };

USTRUCT(BlueprintType)
struct FWeaponStats
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 Damage = 10;
    UPROPERTY(EditAnywhere, BlueprintReadWrite) float FireRate = 0.25f;
};
```

`BlueprintType` により、enum/struct が Blueprint 変数として使用可能になる

## 最小限のリプリケーション（マルチプレイヤー）

```cpp
// Header
UPROPERTY(ReplicatedUsing = OnRep_Health)
float Health = 100.f;

UFUNCTION()
void OnRep_Health();                          // client callback when Health replicates

// Source
#include "Net/UnrealNetwork.h"
void AMyActor::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const
{
    Super::GetLifetimeReplicatedProps(Out);
    DOREPLIFETIME(AMyActor, Health);          // register the property for replication
}
```

- アクターのコンストラクタで `bReplicates = true;` を設定することで、すべてのリプリケートが可能になる
- サーバー権限：ゲームプレイ変更はサーバーで行われ、クライアントはリプリケートされた状態を受け取り、`OnRep_` コールバックで反応する

## 注意事項

- `NewObject` が `RegisterComponent` なしでは、コンポーネントが存在するが、tick またはレンダリングが行われない
- `#include "Net/UnrealNetwork.h"` を忘れるのは `DOREPLIFETIME` を破壊する
- `TObjectPtr` は呼び出し時にraw ポインタに暗黙に変換されるため、既存の `->`/`.` の使用は変更されない；違いはGCの可視性とエディタツールの機能であり、呼び出し場所の構文ではない
