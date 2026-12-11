<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# アンリアル C++ ゲームプレイ

UE5ゲームプレイC++を、1回のコンパイルでコンパイルされ、ガベージコレクションに耐え、ターミナルからテスト可能なようにする。ターゲット:**UE 5.8**.

## 使いどころ

- C++ ゲームプレイクラス（`AActor`、`APawn`、`ACharacter`、`AGameModeBase`、`UActorComponent`）の作成または修正、反射マクロ、またはモジュールの`*.Build.cs`。
- コンパイル、UHT、リンク、ライブコーディングの問題や、解放された`UObject`から発生するクラッシュの診断。
- C++ 自動化テストの作成とヘッドレスで実行。

***否定* を使用する場合：** デザイナー向けの視覚論理 → `unreal-blueprints`。入力アセットとバインディング → `unreal-enhanced-input`。行動ツリーと EQS → `unreal-behavior-trees`。調理およびパッケージング → `unreal-packaging`。Unreal Engine 自体のソースからビルドはカバーされていません；エンジンの GitHub リポジトリのソースビルド手順をEpicのガイドに従ってください。

## 作業手順

1. **プロジェクトを読み込む。** `EngineAssociation` が `.uproject` に含まれていると、エンジンバージョンが示される。`Modules` リストと `Source/<Module>/<Module>.Build.cs` はモジュール名と依存関係を示し、`Source/` にある既存のベースクラスは何を継承すべきかを示す。既存の API マクロ (`MYGAME_API`) とフォルダ構成 (`Public/`, `Private/`) に一致する。
2. **反射型の型を正しく宣言する** プレフィックスはベースと一致しています（`A` アクター、`U` その他の `UObject`、コンポーネント、`F` ストック、`E` エンム、`I` インターフェース）。`GENERATED_BODY()` は本文の最初の行であり、`#include "Name.generated.h"` は最後のインクルードです。
3. **すべての`UObject` ポインタをGCに見えるようにする。** が `UObject` を保持するメンバは `UPROPERTY()` され、`TObjectPtr<T>` で非所有権参照は `TWeakObjectPtr<T>` される。これはランダムなクラッシュの最も一般的な原因である。
4. **コンストラクタでデフォルトコンポーネントを宣言する** と `CreateDefaultSubobject` を使用し、`SetupAttachment` でアタッチし、`RootComponent` を設定します。実行時のコンポーネントは `NewObject` と `RegisterComponent` を使用します。
5. **フレームワークが期待する場所に論理を配置する** ルールとデフォルトクラス（サーバー専用）はGameModeに、プレイヤーごとの状態はPlayerStateに、入力とUIの所有権はPlayerControllerに、PawnまたはCharacterの内部に物理ボディが存在する。再利用可能な行動はコンポーネントに記述される。
6. **モジュールの依存関係を追加する** を `PublicDependencyModuleNames`（または `Private...` が `.cpp` ファイルのみを使用する場合）に適用する。たとえば `EnhancedInput`, `AIModule`, `Niagara`, `UMG` などのモジュールのヘッダーをインクルードしたとき。
7. **コマンドラインからビルドおよびテストする（Verify を参照）** はエディタが開いているときのみ、関数体の編集にLive Coding（Ctrl+Alt+F11）を使用する。

## パターン

### 反射アクターにGC安全なコンポーネントを適用

```cpp
// Pickup.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Pickup.generated.h"            // last include

UCLASS()
class MYGAME_API APickup : public AActor
{
    GENERATED_BODY()
public:
    APickup();

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pickup")
    int32 ScoreValue = 10;

    UFUNCTION(BlueprintCallable, Category = "Pickup")
    void Collect();

protected:
    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UStaticMeshComponent> Mesh;  // UPROPERTY keeps it alive and visible to the editor
};
```

### C++ 自動化テスト

```cpp
// Source/MyGame/Private/Tests/ScoreTests.cpp
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FScoreAddsTest, "MyGame.Score.Adds",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FScoreAddsTest::RunTest(const FString& Parameters)
{
    FScoreBoard Board;                       // plain logic: no world needed
    Board.Add(10);
    TestEqual(TEXT("score after one add"), Board.Total(), 10);
    return true;                             // failed Test* calls still mark the test failed
}
#endif
```

テスト可能なルールはシンプルな構造体または関数に保持し、ほとんどのテストではワールドを必要としないようにする。行動がアクターに依存する場合は、テストマップ内で機能テストを行う。

## 確認

実行したものを明記し、関連する結果行を貼り付ける。"コンパイルできる"はチェックではない。

1. **エディタが閉じられた状態でエディタターゲットをコンパイルする。** `Engine/Build/BatchFiles/Build.bat <Project>Editor Win64 Development -Project="<abs path>.uproject" -WaitMutex`（Linux: `Engine/Build/BatchFiles/Linux/Build.sh <Project>Editor Linux Development ...`；macOS: `Engine/Build/BatchFiles/Mac/Build.sh <Project>Editor Mac Development ...`）。あなたが編集したすべてのファイルに含まれるエラーおよび警告を修正してください。
2. **ヘッドレスでテストを実行する。** `UnrealEditor-Cmd <Project>.uproject -ExecCmds="Automation RunTest MyGame;Quit" -unattended -nullrhi -nosplash -ReportExportPath="<dir>"`。`RunTest`は完全な名前、ドット記法のプレフィックス、`Test1+Test2`、または`Group:<name>`を受け取ります。JSONのレポートまたはログの`Test Completed`行を確認し、期待されるテストが実行されたことを確認してください：誤ったフィルターは何も実行せず、まだクリーンに見えます。
3. **行動が人間の介入を必要とする場合、** ユーザーにエディタを開いてもらい、新しいクラスとそのプロパティが表示されていることを確認し、PIEを実行し、カテゴリの出力ログの行を報告してください。
4. **オプション：** Epicの`unreal-mcp`スキルが実行中のエディ及に接続されている場合、そのテストツールセットは自動化テストを発見・実行し、詳細な結果を返すことができる.

## 注意事項

- **"インクルードファイルを開けません...generated.h" または UHT エラー：** 生成されたインクルードが最後ではない、`GENERATED_BODY()` が欠落している、またはエディタが実行中にファイルが追加され、プロジェクトファイルが再生成されていない。
- **外部シンボルが未解決:** が定義するシンボルを含むモジュールが `Build.cs` に存在しない。`Engine/Source/` または `Engine/Plugins/` の下でヘッダーのパスを確認し、モジュール名を取得する。
- **ポインタが"有効だった"のにランダムにクラッシュする。**生々しい  `UObject*`メンバーなし `UPROPERTY`またはそれらのコンテナが、GC がオブジェクトを解放した。  `IsValid()`ぶら下がった生のポインターでは、あなたを救いません。
- **ヘッダー変更後のライブコーディング：** が新しく `UPROPERTY` を生成または関数を呼び出す場合、オブジェクト再インスタンス化が有効になっており、デフォルトでは有効だが信頼性が低い。キャッシュされたポインタは再インスタンス化されたオブジェクトに対して無効になる。編集器や Blueprints が異常を起こした場合、編集器を閉じて完全なビルドを行う。
- **エディタが実行されているときに、IDE やコマンドラインからビルドする場合：** でライブコーディングが有効な場合、ビルドが拒否されたり、エディタに読み込まれたモジュールと衝突する。まずエディタを閉じてください、またはライブコーディングを通じてコンパイルしてください。
- **`CreateDefaultSubobject` コンストラクタ外で：** は断言します。実行時には `NewObject` と `RegisterComponent` を使用し、それ以外ではコンポーネントは一度もタイクや描画されません。
- **`Super::` をスキップするオーバーライド：** (`BeginPlay`, `Tick`, `EndPlay`, `GetLifetimeReplicatedProps`) はエンジンの設定を静かにスキップします。
- **クライアント側で GameMode ロジック：** は GameMode がサーバー側のみに存在するという点を示します。データをクライアントが見なければならない場合、GameState または PlayerState を使用してください。

## 参考資料

- 実行時、コンポーネントの作成またはアタッチ時に `references/components-and-gc.md` を読み取り、`TObjectPtr`、`TWeakObjectPtr`、`TStrongObjectPtr` および `FGCObject` の間で選択し、`USTRUCT`/`UENUM` データを追加、または `OnRep_` でプロパティを再現：
- エピックドキュメント: [ゲームプレイフレームワーク](https://dev.epicgames.com/documentation/unreal-engine/gameplay-framework-in-unreal-engine), [C++ のテスト：](https://dev.epicgames.com/documentation/unreal-engine/write-cplusplus-tests-in-unreal-engine), [自動化テストの実行](https://dev.epicgames.com/documentation/unreal-engine/run-automation-tests-in-unreal-engine).

## 関連 Skills

- `unreal-blueprints`：デザイナーに C++ を公開：
- `unreal-enhanced-input`：C++ パイオンまたはキャラクターにおける入力のバインディング：
- `unreal-behavior-trees`：AIコントローラーおよびカスタムBTノード：
- `unreal-packaging`：ビルドのクッキングおよび配布：

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- 現在のリリース: UE 5.8 (5.8.4 ホットフィックス, 2026年10月); UE 5.9 はプレビューフォーム中:
- 5.8 Windows ツールチェーン：Visual Studio 2022 17.14 以降（2026 が推奨）、MSVC 14.38 以上（14.50 が推奨）、Windows SDK 10.0.22621.0 以上。5.8.4 以降、エディタは Visual Studio 2026 `.slnx` ソリューションを認識し、それらを `.sln` 上で開く。
- 5.8 macOS: Xcode 15.2  minimum (15.4 またはそれ以降が推奨されます)。Linux: clang 20.1.8。
- 5.9 プレビューでは、スコープごとのプラグインテスト用のモジュラーテストフレームワークが追加されました。
- ソース：[UE 5.8 リリースノート、プラットフォーム SDK のアップグレード](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-8-release-notes?application_version=5.8)、[5.8.4 ヒートフィックスアナウンスメント](https://forums.unrealengine.com/t/5-8-4-hotfix-released/2842775) および [5.8.4 要約](https://www.digitaldeveloper.io/releases/unreal-engine/5-8-4)、[UE 5.9 プレビューリリースノート](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes)、[C++ のテスト：](https://dev.epicgames.com/documentation/unreal-engine/write-cplusplus-tests-in-unreal-engine)。
