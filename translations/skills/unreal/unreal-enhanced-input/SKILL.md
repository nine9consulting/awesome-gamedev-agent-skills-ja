<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# アンリアル Enhanced Input

ワイヤー UE5 プレイヤーの入力とデータアセットを接続：Input Actions が *what* と入力したいことを示し、Mapping Contexts が *which keys* とそれを生成し、マッピングの修正が値を形成し、トリガーが *when* を発火することを決定する。ターゲット **UE 5.8** に設定され、Enhanced Input がデフォルトであり、古い軸/アクションマッピングは非推奨である。

## 使いどころ

- 移動、視線、ジャンプ、撃ちの入力の追加または修正；`IA_`/`IMC_`アセットの作成；モディファイアとトリガーの適用；実行時におけるマッピングコンテキストの追加または切り替え。
- C++ (`UEnhancedInputComponent::BindAction`) またはブループリントイベントノードにおけるアクションのバインディング。
- Enhanced Input ユーザー設定を使ってキーリバインディングメニューの構築。

***否定* を使用する場合：** エンジン中立の入力アーキテクチャ、バッファリングおよびリバインディングポリシー → `input-systems`。ペーンまたはキャラクタークラスおよびモジュール設定 → `unreal-cpp-gameplay`。コイートタイムおよびジャンプバッファリング → `platformer`。

## 作業手順

1. **プロジェクトを読み込む。** で `EngineAssociation` を確認し、既存の `IA_*`/`IMC_*` アセット、および `grep -rn "AddMappingContext\|BindAction\|InputComponent" Source` を確認し、すでに入力が設定されている場所を特定する。既存のパスを拡張するようにし、新たなパスを追加しない。C++ バインディングには `"EnhancedInput"` がモジュールの `*.Build.cs` に必要である。
2. **1つの入力アクションごとに1つの意図**における正しいValue Type：`Digital (bool)`はボタン、`Axis1D (float)`はトリガーまたはスロットル、`Axis2D (Vector2D)`は移動および視線に適用。
3. **IMC におけるキーのマッピング。** WASD を1つのAxis2Dアクションに変換する方法：Wは通常、Sはネガティブ、Dは通常、Aはネガティブ、WおよびSの入力軸値をスイッチしてY軸を制御します。ステッカーにデッドゾーンを設定します。トリガー（Pressed、Released、Hold、Tap）はアクションまたは1つのマッピングに設定します。
4. **ローカルプレイヤーのコンテキストを追加**が所有クライアントでパワーマンが所有されているポイントで`UEnhancedInputLocalPlayerSubsystem::    AddMappingContext(IMC, Priority)`を経由し、`PawnClientRestart`またはPlayerControllerを経由する。
5. **トリガーイベントでバインド**は連続値（移動、視線）に対して`Triggered`、押下および解放（ジャンプ）に対して`Started`および`Completed`を使用。Value Typeに一致する`Get<T>()`で値を読み取る。
6. **リマッピング：**でユーザー設定を有効にし、各リマップ可能なマッピングにプレイヤーごとのマップ可能なキー設定名を割り当てる。詳細は参照ドキュメントに記載。
7. **確認する（Verifyを参照）**

## パターン

### コンテキストを追加し、(C++ キャラクター) にバインドする。

```cpp
void AMyCharacter::PawnClientRestart()
{
    Super::PawnClientRestart();               // runs on the owning client after possession
    if (APlayerController* PC = Cast<APlayerController>(GetController()))
        if (ULocalPlayer* LP = PC->GetLocalPlayer())
            if (auto* Subsystem = LP->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
                Subsystem->AddMappingContext(DefaultMappingContext, /*Priority*/ 0);
}

void AMyCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
    Super::SetupPlayerInputComponent(PlayerInputComponent);
    // Don't name the parameter InputComponent: that shadows AActor::InputComponent.
    if (auto* EIC = Cast<UEnhancedInputComponent>(PlayerInputComponent))
    {
        EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AMyCharacter::Move);
        EIC->BindAction(JumpAction, ETriggerEvent::Started,   this, &ACharacter::Jump);
        EIC->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
    }
}

void AMyCharacter::Move(const FInputActionValue& Value)
{
    const FVector2D Axis = Value.Get<FVector2D>();   // IA_Move is Axis2D
    AddMovementInput(GetActorForwardVector(), Axis.Y);
    AddMovementInput(GetActorRightVector(),   Axis.X);
}
```

### ブループリントの同等機能

```text
Event Possessed (or the PlayerController's BeginPlay)
  -> Get Controller -> Cast To PlayerController -> Get Local Player
  -> Enhanced Input Local Player Subsystem -> Add Mapping Context (IMC_Default, 0)
EnhancedInputAction IA_Move (Triggered) -> Action Value X/Y -> Add Movement Input
```

## 確認

どのものを使ったかを明記

1. **コンパイル**モジュール（`Build.bat`/`Build.sh`のように`unreal-cpp-gameplay`）を構築し、エラーを修正する。欠落した`EnhancedInput`の依存関係は、ここに未解決のシンボルとして表示される.
2. **アセットの検証：** `UnrealEditor-Cmd <Project>.uproject -run=DataValidation -unattended`.
3. **リグレッションテスト（オプションだが、書かれたら安価）：**がテストマップ内で機能テストを実行し、サブシステムの入力注入関数（例：`InjectInputForAction`）を使ってアクションを注入し、パワーマンが移動したことを確認できる。`UnrealEditor-Cmd <Project>.uproject -ExecCmds="Automation RunTest Project.Functional Tests;Quit" -unattended -nullrhi -ReportExportPath="<dir>"`で実行（マップにレンダラーが必要な場合は`-nullrhi`を`-RenderOffscreen`に置き換える）。
4. **ユーザーに尋ねる**でPIEを開始するには、コンソールを開き、`showdebug enhancedinput`を実行し、関連するキーを押下して、どのコンテキストがアクティブか、その優先順位、アクション値を報告する。`Input.+key <Key>`は、デバイスが手元にない場合にコンソールからキーを押下する。マルチプレイヤーのバグに関しては、クライアントウィンドウで再現してもらう。

## 注意事項

- **まったく入力なし：** のコンテキストは追加されなかった。プレイヤーがローカルに存在する前に追加された、または UI-only 入力モードが設定されている (`SetInputMode` で UI だけ)。
- **シングルプレイヤー、クライアントで死んでいるか、リスポーン後でも動作：** のコンテキストは `BeginPlay` で所有（possession）前に追加されたため、`GetController()` は null だった。`PawnClientRestart` または PlayerController で追加する。
- **`Get<FVector2D>()` は常に 0 です：** のアクションの値タイプがAxis2Dではない。
- **フレームごとに毎回発火する:**`Triggered`デフォルトのダウントリガーで保持中に繰り返し動作し、使用してください `Started`/`Completed`または、押またはタップしたトリガー。
- **あるキーが1つのモードでは動作し、別のモードでは動作しない:** 优先度の高いコンテキストが同じキーをマッピングし、それを消費します。モードを離れたときには優先度を調整または`RemoveMappingContext`してください。
- **コマボタントリガーが壊れたり誤作動する:** 5.8で廃止されています。信頼性が低いため、`Started` イベントで独自のシーケンスロジックを構築してください。
- **タッチされたボールのアクションがリリース後も真の状態を維持する（5.8以前）:** タッチキーはスクリーン位置を値として持ち、古いバージョンではその押下状態を評価していました。5.8で修正されました。古いエンジンではタッチを`Started`/`Completed`にバインドしてください。
- **リ拘束編集  IMC資産:** はすべてのプレイヤーにデフォルト値を変更し、プレイヤーごとに保存されないため、ユーザー設定を使用（参照を参照）。

## 参考資料

- `references/cpp-setup.md` を参照してください。完全な第三人称キャラクター（ヘッダー、ソース、Build.cs、IMC アセットチェックリスト）および実行時リバインディング手順について、`UEnhancedInputUserSettings` を参照してください。
- Epicドキュメント：[Enhanced Input](https://dev.epicgames.com/documentation/unreal-engine/enhanced-input-in-unreal-engine)、[入力概要](https://dev.epicgames.com/documentation/unreal-engine/input-overview-in-unreal-engine)。

## 関連 Skills

- `input-systems`：エンジン中立の入力設計およびリバインディングポリシー。
- `unreal-cpp-gameplay`：キャラクター、PlayerController およびモジュールの設定。
- `game-ui-ux` と `unreal-blueprints`：これらのアクションを使用するメニュー。

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- 現在のリリース: UE 5.8 (5.8.4 ホットフィックス, 2026年10月); UE 5.9 はプレビューフォーム中:
- 5.8：共通の UI と Enhanced Input が統合され（重複する入力データアセットがなくなる）、新しい入力デバッガーが導入され、コマボタントリガーは廃止され、タッチキー上のブールアクションは現在の押下状態に従うようになり、トリガーおよびモディファイアはマッピングが再構築された際にその状態を維持します。
- ソース: [UE 5.8 リリースノート](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-8-release-notes?application_version=5.8), [Enhanced Input ドキュメント、デバッグコマンド、入力の注入](https://dev.epicgames.com/documentation/unreal-engine/enhanced-input-in-unreal-engine).
