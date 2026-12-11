<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# アンリアル Niagara VFX

ゲームプレイでスポーン・ドライブ・クリーンアップできるUE5効果をビルドし、カメラが実際に見ている場所にレンダリングを維持する。ターゲット:**UE 5.8**. Niagaraは非推奨のCascadeに置き換わった.

## 使いどころ

- Niagara システム (`NS_`) およびエミッター (`NE_`) の作成または編集、モジュールの順序、ユーザーパラメータ、レンダラー、範囲およびスケーラビリティ。
- C++ または Blueprints からエフェクトをスポーン、接続、パラメータ化、プール、または停止。
- 効果が表示されない、誤ってカリングされる、リークする、またはコストが高すぎる問題のデバッグ

***否定* を使用する場合：** Unity VFX グラフまたはその他のエンジンの粒子についてはここに記載されていない。マテリアルおよびシェーダーロジック → `shader-programming`。スクリーンシェイクやヒットストップなどのジュース → `game-feel`。効果の音声 → `audio-design`。

## 作業手順

1. **プロジェクトを読み込む。**チェック `EngineAssociation`既存のリスト `NS_*`/ `NE_*`アセットとエッジェンタテンプレート、および �wep  `Source`つまり  `UNiagaraComponent`すでに使用されているスポンパスを見つける。  C++アクセスニーズ  `"Niagara"`モジュール内で `*.Build.cs`; なしでは、内容のコンパイルとリンクの失敗。
2. **ユーザーパラメータとしてゲームプレイ変更を公開** は、ブループリントまたはC++からのみ`User`名前空間を設定できる。`System`, `Emitter`, `Particle`の値はシミュレーション内部に存在する。
3. **モジュールを意図的に並べる** モジュールは各段階で上から下へ実行されるため、速度を初期化するモジュールの前に配置された力はゼロに作用する。
4. **シミュレーションターゲットを選択してください。** 小さな数値では CPU にデフォルトし、ゲームプレイが反応するもの（イベント、衝突判定コールバック）に対しては GPU を使用し、視覚的な粒子の大量数に対しては GPU エミッターに固定範囲を設定する。
5. **プレイマネージメントからスポーンし、構成スクリプトからスポーンしない。** 世界空間のワンショットには `UNiagaraFunctionLibrary::SpawnSystemAtLocation`、コンポーネントまたはソケットに従う効果には `SpawnSystemAttached` を使用する。頻繁に発生するワンショット（衝突、足音など）では、各回でコンポーネントを作成するのではなく、プーリングメソッドを使用する。
6. **ライフタイムを所有する。** ワンショットはループしないシステムで、自動削除または自動解放を使用し、ループ効果は返されたコンポーネントを保持し、終了時に `Deactivate()` を呼び出す。
7. **確認する（Verifyを参照）**

## パターン

### 一時的な衝突（プール済み）と駆動されたループ効果

```cpp
#include "NiagaraFunctionLibrary.h"
#include "NiagaraComponent.h"

void AProjectile::SpawnImpact(const FVector& Location, const FRotator& Rotation)
{
    // ImpactSystem: UPROPERTY(EditAnywhere) TObjectPtr<UNiagaraSystem>, non-looping.
    UNiagaraFunctionLibrary::SpawnSystemAtLocation(
        GetWorld(), ImpactSystem, Location, Rotation, FVector(1.f),
        /*bAutoDestroy*/ true, /*bAutoActivate*/ true, ENCPoolMethod::AutoRelease);
    // With AutoRelease the component goes back to the pool when it finishes:
    // don't keep the returned pointer.
}

void ATorch::BeginPlay()
{
    Super::BeginPlay();
    Fire = UNiagaraFunctionLibrary::SpawnSystemAttached(   // Fire: UPROPERTY TObjectPtr<UNiagaraComponent>
        FireSystem, RootComponent, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator,
        EAttachLocation::KeepRelativeOffset, /*bAutoDestroy*/ false);
    if (Fire)                                              // null on servers or when pre-culled
    {
        Fire->SetVariableFloat(TEXT("SpawnRate"), 250.f);  // the User.SpawnRate parameter
        Fire->SetVariableLinearColor(TEXT("FireColor"), FLinearColor::Red);
    }
}
```

ブループリントは同じノードを使用：場所にスポーンするシステムまたはシステムに接続するシステム、そして返されたコンポーネントに Niagara パラメータ（浮動小数点、LinearColor など）を設定。

## 確認

どのものを使ったかを明記

1. **コンパイル**モジュール (`Build.bat`/ `Build.sh`中のように `unreal-cpp-gameplay`)
2. **アセットの検証：** `UnrealEditor-Cmd <Project>.uproject -run=DataValidation -unattended` および、あなたが触れたシステムに含まれるエラーを修正する.
3. **プレイマネージメントからスポーンされた効果に対する機能テスト：** テストマップにシステムをスポーンし、返されたコンポーネントが有効かつアクティブであることを確認し、ワンショットの場合にはそのライフタイムが終了したことを確認する。Niagara にはレンダラーが必要であり、そのため `-RenderOffscreen` で実行する（`-nullrhi` では実行できない）：`UnrealEditor-Cmd <Project>.uproject -ExecCmds="Automation RunTest Project.Functional Tests;Quit" -unattended -RenderOffscreen -ReportExportPath="<dir>"`.
4. **ユーザーに尋ねる**でPIEを実行し、Niagaraデバッガー（ツール > デバッグ > Niagaraデバッガー）またはコンソールを使用する：`fx.Niagara.Debug.Hud Enabled=1`はデバッグHUD、`fx.Niagara.DumpComponents`はログにライブコンポーネントをリストアップ、`stat Niagara`はコストを表示。報告を求めるのは、効果が表示されるかどうか、その起源が画面外（境界）に移動したときに効果が消えるかどうか、そしてプレイ1分後にアクティブなコンポーネント数（リーク）である。
5. **オプション：** Epicの`unreal-mcp`スキルがインストールされており、実行中のエディタでNiagaraシステムを構築・確認できる。上記のチェックにはそれが必要ない.

## 注意事項

- **パラメータを設定しても何も起こらない：** が `User` 名前空間に存在しない、または `SetVariable*` に渡された名前が正確に一致していない場合。
- **返されたコンポーネントでクラッシュする：** システム資産が存在しない、専用サーバー上、またはスケーラビリティが事前に効果をカットした場合、スポーン関数は `nullptr` を返す。使用前にヌルチェックを行う。
- **その起源が画面を離れると効果が消える：** 範囲が小さすぎたり、動的範囲が計算されなかった場合。GPU エミッターはエミッターまたはシステムに固定範囲を設定する必要がある。
- **ループ効果が停止せず、コンポーネントが積み重なる：** 自動削除がオフで、かつ無効化されず、またはシステムがワンショットであるべきなのにループしている場合。
- **プールされたコンポーネントが変更される：** と `AutoRelease` のプールは、処理が終了後、再利用されます。必要であれば、`ManualRelease`（自分で解放する）を使用してください。
- **パーティクルが読み込まれない：** GPU のシミュレーションデータは、CPU に読み戻されません。ゲームプレイに反応するものはすべて CPU エミッターを使用してください。
- **カスケードチュートリアルの後：** が異なるシステムです。古い資産をカスケードで Niagara に変換するためのコンバータープラグインを起点に、ポートしてください。
- **構成スクリプトからスポーン：** のスポーン関数は、アクター構築中に不安全とマークされています。スポーンは BeginPlay 以降から行う必要があります。
- **誤った引数が正しいスロットに入っている：** `SpawnSystemAttached` には2つのオーバーロードがあります。`Scale` を含まない（ブループリント呼び出し可能）バージョンは `bAutoDestroy, bAutoActivate, PoolingMethod` を `SpawnSystemAtLocation` と同様に取ります。C++ だけのオーバーロード（`FVector Scale` を含む）は `bAutoDestroy, PoolingMethod, bAutoActivate` を取ります。`NiagaraFunctionLibrary.h` で呼び出している関数を確認し、オプション引数を渡す前に、どのバージョンを呼び出しているかを確認してください。

## 参考資料

- エピックドキュメント: [Niagara エフェクトの概要](https://dev.epicgames.com/documentation/unreal-engine/overview-of-niagara-effects-for-unreal-engine), [Niagara デバッガー](https://dev.epicgames.com/documentation/unreal-engine/niagara-debugger-for-unreal-engine), [コンソールコマンドの参照](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-console-commands-reference).

## 関連 Skills

- `shader-programming`：粒子マテリアルおよびシェーダーの概念について。
- `game-feel`：揺れ、ヒットストップおよび効果のタイミングについて。
- `unreal-cpp-gameplay`：モジュールの設定と効果をスポーンするアクターについて。
- `unreal-blueprints`：グラフから効果をトリガーする方法について。

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- 現在のリリース: UE 5.8 (5.8.4 ホットフィックス, 2026年10月); UE 5.9 はプレビューフォーム中:
- 5.8：新しい「トリガーでスポーン」モジュール、ランダムジャイターおよびイン/アウトのランプ入力、GPU ビットオンソート（小規模な粒子数用）、および`FiltersEnabled=`オプション付きのデバッグHUDコマンド。
- 5.9 プレビュー：Unreal Animation Framework にPlay Niagara Effect通知ハンドラーが追加され、AVBOIT オーダーに依存しない透過性が重なり合う不透明粒子のブレンド方法を変更。
- ソース： [UE 5.8 リリースノート](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-8-release-notes?application_version=5.8), [UE 5.9 プレビューリリースノート](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes), [Niagara デバッガー](https://dev.epicgames.com/documentation/unreal-engine/niagara-debugger-for-unreal-engine).
