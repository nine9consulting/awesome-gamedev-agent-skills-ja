<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Enhanced Input — 完全な C++ チャラクター（UE 5.8）

`unreal-enhanced-input` の深さ：自立した第三人称キャラクターで、マッピングコンテキストを追加し、移動/視線/ジャンプのバインディングを実行。Enhanced Input ドキュメントに確認済み。

コンテンツ：
- ヘッダー
- ソース（`PawnClientRestart` にコンテキストが追加されている、バインディング、移動および視線ハンドラ）
- Build.cs
- アセット設定チェックリスト（エディタ）
- 実行時再バインディングの注記（Enhanced Input ユーザー設定）

## ヘッダー

```cpp
// MyCharacter.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "MyCharacter.generated.h"

class UInputMappingContext;
class UInputAction;
struct FInputActionValue;

UCLASS()
class MYGAME_API AMyCharacter : public ACharacter
{
    GENERATED_BODY()
public:
    AMyCharacter();

protected:
    virtual void PawnClientRestart() override;   // owning client, after possession
    virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

    // Assign these in the Blueprint subclass (IMC_/IA_ assets).
    UPROPERTY(EditAnywhere, Category = "Input")
    TObjectPtr<UInputMappingContext> DefaultMappingContext;

    UPROPERTY(EditAnywhere, Category = "Input")
    TObjectPtr<UInputAction> MoveAction;

    UPROPERTY(EditAnywhere, Category = "Input")
    TObjectPtr<UInputAction> LookAction;

    UPROPERTY(EditAnywhere, Category = "Input")
    TObjectPtr<UInputAction> JumpAction;

    void Move(const FInputActionValue& Value);
    void Look(const FInputActionValue& Value);
};
```

## 出典

```cpp
// MyCharacter.cpp
#include "MyCharacter.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputActionValue.h"

AMyCharacter::AMyCharacter()
{
    // (camera/spring-arm setup omitted; see the unreal-cpp-gameplay skill)
}

void AMyCharacter::PawnClientRestart()
{
    Super::PawnClientRestart();
    if (APlayerController* PC = Cast<APlayerController>(GetController()))
        if (ULocalPlayer* LP = PC->GetLocalPlayer())
            if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
                    LP->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
                Subsystem->AddMappingContext(DefaultMappingContext, 0);
}

void AMyCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
    Super::SetupPlayerInputComponent(PlayerInputComponent);
    if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(PlayerInputComponent))
    {
        EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AMyCharacter::Move);
        EIC->BindAction(LookAction, ETriggerEvent::Triggered, this, &AMyCharacter::Look);
        EIC->BindAction(JumpAction, ETriggerEvent::Started,   this, &ACharacter::Jump);
        EIC->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
    }
}

void AMyCharacter::Move(const FInputActionValue& Value)
{
    const FVector2D Axis = Value.Get<FVector2D>();
    if (Controller)
    {
        // Move relative to where the controller is facing (yaw only).
        const FRotator Yaw(0, Controller->GetControlRotation().Yaw, 0);
        AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::X), Axis.Y);
        AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::Y), Axis.X);
    }
}

void AMyCharacter::Look(const FInputActionValue& Value)
{
    const FVector2D Axis = Value.Get<FVector2D>();
    AddControllerYawInput(Axis.X);
    AddControllerPitchInput(Axis.Y);
}
```

## Build.cs

```csharp
PublicDependencyModuleNames.AddRange(new string[]
{
    "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput"
});
```

## アセット設定チェックリスト（エディタ）

1. `IA_Move` — 値タイプ **Axis2D**；`IA_Look` — Axis2D；`IA_Jump` — **デジタル（bool）**。
2. `IMC_Default` マッピング：
   - `IA_Move`：W（モディファイアなし）、S（**否定**）、上/下キーに **入力軸値のスイッチ** を設定して縦方向をY軸にマッピング；A（**否定**）、DはX軸。
   - `IA_Look`：マウスXY（Yが反転されている場合は **否定** を加算）；ゲームパッドの右スティック。
   - `IA_Jump`：スペースバー／ゲームパッドの面ボタン
3. `AMyCharacter` のブルプインツサブクラスにおいて、`DefaultMappingContext` および3つの `IA_` アセットを割り当てます

## 実行時再バインディングの注記

「コントロールの再バインド」メニューでサポートされているパスは Enhanced Input の **ユーザー設定** であり、`IMC_` アセットを編集するものではありません。

1. プロジェクト設定 → エンジン → Enhanced Input → ユーザー設定 → **ユーザー設定を有効にする**。
2. 各リマップ可能な入力アクション（または`IMC_`内の個別マッピング）に対して、**プレイヤー可マップキー設定**に一意の**名前**を設定する。この名前が保存キーとなる。
3. 設定オブジェクトにコンテキストを登録：`Subsystem->GetUserSettings()->    RegisterInputMappingContext(IMC)`、または `FModifyContextOptions` と `bNotifyUserSettings = true` を `AddMappingContext` に渡します
4. `UEnhancedInputUserSettings::MapPlayerKey` でマッピングを再設定（`FMapPlayerKeyArgs` がマッピング名、スロット、新しいキーを指定）、`UnMapPlayerKey`（大文字M）でリセットし、`SaveSettings` で保存します

設定オブジェクトは `UEnhancedInputLocalPlayerSubsystem`（1人あたり1つ）に属しており、そのローカルプレイヤーが存在する間のみ存在します
