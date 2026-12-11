<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# アンリアル Blueprints

構造  UE5ゲームプレイ中 Blueprints正しいグラフに論理を入れ、データをクリーンに公開して接続する  Blueprints厳しい参照情報のウェブなし。 ターゲット **UE 5.8**.

## 使いどころ

- Blueprintクラスの作成、イベントグラフの接続、構成スクリプトの利用、変数や関数、マクロ、イベントディスパッチャーの追加。
- 2つのBlueprintsがどのように通信するかを決定する、またはキャストによって引き起こされる遅延を解消する:
- Blueprintのコンパイルエラーおよび実行時「Accessed None」エラーの診断。

***否定* を使う場合：** ホットループ、大量データ、または差分とユニットテストが必要なコード → `unreal-cpp-gameplay`。入力アセットとバインディング → `unreal-enhanced-input`。AI決定 → `unreal-behavior-trees`。

## 作業手順

1. **プロジェクトを読み込む。** で `EngineAssociation` を `.uproject` で確認し、`Source/` フォルダが存在するか (C++) を確認する。ベースクラスがすでに必要な内容を提供している場合がある。Blueprints はバイナリ `.uasset` ファイルであり、テキストとして編集またはgrepすることはできない。デフォルトでは、ユーザーが適用するノードごとのレシピを正確に記録し、以下のチェックで検証する。エスケープハッチ：Epicの`unreal-mcp`スキルは実行中のエディタでグラフを作成・編集可能であり、UE 5.9プレビュー（生産プロジェクトには適用しない）ではPythonおよびEditor Utility関数によりBlueprintsをスクリプトから編集できる。
2. **コンテナを選びましょう。** 再利用可能な動作は、ブループリントクラス（アクター、ペイント、キャラクターまたはアクターコンポーネント）に記述される。レベルブループリントは、一時的なレベルスクリプト用にのみ使用され、他の何らかの要素がアクセスできないためである。
3. **セットアップ用の構成スクリプト、BeginPlayはゲームプレイに使用する:** コンストラクションスクリプトは、アクターがエディタに配置、移動、編集されたときに再実行されるため、繰り返し可能でなければならない。また、ゲームプレイアクターのスポーンやタイマーの開始は行い得ない。
4. **イベントを優先してTickを使用する。** 重なり、タイマー (`Set Timer by Event`), タイムライン、イベントディスパッチャーをフレームごとにポーリングするのではなく使用する。
5. **結合による通信を選択する。** デフォルト：「何かに当たったときにこれを実行する」ためのインターフェース呼び出しと、「誰かが関心を持つ場合に通知する」ためのイベントディスパッチャー。呼び出し側がすでにクラスを依存している場合にのみ、そのクラスにキャストする。これは、キャストによってそのクラスが呼び出し側と共にロードされるためである。
6. **データを意図的に公開する。** インスタンス編集可能で、スポーン時に設定される値は`Spawn Actor`に公開し、デザイナーが触れるすべての項目はカテゴリに公開する。副作用のないゲッターは純粋関数とみなせる。
7. **確認する（Verifyを参照）**

## パターン

### イベント駆動のドア（Tickなし）

```text
BeginPlay
  -> Bind Event to OnComponentBeginOverlap (TriggerBox)  [custom event OnEnterZone]

OnEnterZone (Other Actor)
  -> Does Object Implement Interface (BPI_CanOpenDoors)?
       True -> Play Timeline 'DoorOpen' -> Set Relative Rotation (Lerp 0..90 by Alpha)
```

### インターフェース呼び出し（解離）

```text
// BPI_Interactable: function Interact(Instigator: Actor)
// BP_Door, BP_Chest: Class Settings -> Implemented Interfaces -> BPI_Interactable
Player Use pressed -> Line Trace -> Hit Actor -> Interact (Message) [Target = Hit Actor]
// The Message node does nothing on actors that don't implement it, so no Cast is needed.
```

### ディスパッチャによるブロードキャスト（1対多数）

```text
BP_Player: Event Dispatcher OnHealthChanged(NewHealth: float)
ApplyDamage -> Set Health -> Call OnHealthChanged(Health)
WBP_HUD Construct -> Get Player Pawn -> Cast To BP_Player -> Bind Event to OnHealthChanged
```

## 確認

これらの中のどれを実行したかを述べよ；グラフを説明することはテストではない。

1. **すべてのBlueprintをヘッドレスでコンパイル：** `UnrealEditor-Cmd <Project>.uproject -run=CompileAllBlueprints -unattended -nullrhi` (`UnrealEditor-Cmd.exe` で Windows)。ログの最後の要約および、あなたのアセットを名前で指定する `Error` または `Warning` 行を確認する。終了コードだけに頼らない。
2. **アセットの検証：** `UnrealEditor-Cmd <Project>.uproject -run=DataValidation -unattended`.
3. **行動：** プロジェクトにこの機能に関する機能テストまたは自動化テストがある場合、`UnrealEditor-Cmd <Project>.uproject -ExecCmds="Automation RunTest <Filter>;Quit" -unattended -nullrhi -ReportExportPath="<dir>"` を実行し、報告書を確認する。そうでない場合は、ユーザーに PIE を実行させ、問題のあるノードにブレークポイント (F9) を設置し、ヒットしたかどうかおよびウォッチウィンドウの値を報告してもらう。各ブランチに String を出力するのは一時的な代替手段。
4. **オプション：** Epicの`unreal-mcp`スキルが接続されている場合、編集されたBlueprintをコンパイルし、Blueprintsツールセットを通じてそのメッセージを読み取る.

## 注意事項

- **小さなBlueprintから遅い読み込みと大きなメモリ使用：** `Cast To` の連鎖およびハードオブジェクト参照が、全体のアセットツリーを引きずる。参照ビューア（またはサイズマップ）を使って何がロードされているかを確認し、その後インターフェース、ディスパッチャ、またはソフト参照に切り替える。
- **実行時における『Noneにアクセス』：** 参照変数が設定されなかった、またはその参照先のアクターが破棄された。ターゲットが正当に消える可能性がある場所で `Is Valid` を使用する。
- **配置インスタンス上の変数が欠落している：** Instance Editable がオフになっている；`Spawn Actor` ピンについても、Spawn 時に Expose をタッチする。
- **エディタ内の構成スクリプトの副作用：** それは毎回編集時に実行されるため、スポーンされたアクターが増えて、タイマーが不正に動作する。ゲームプレイ初期化を BeginPlay に移動する。
- **インターフェース呼び出しは何もしない:** ターゲットがそれを実装していない、または誤ったタイプに対してメッセージバージョンを呼び出しました。
- **ディスパッチャリスナーが破壊または非表示後に発火する:** を EndPlay または破壊時にアンバインドする。
- **ローカル変数が関連のないデフォルト値を取得する:** はメンバー変数と名前が同じである。5.8 では新しいローカル変数にこのような名前を許可していないが、古い Blueprints はその衝突が維持され、名前を一つ変更するまでその状態が続く。
- **Blueprint Nativization は UE5 で削除された:** を C++ にホットロジックを移動する。

## 参考資料

- `references/communication.md` を選択する際、Cast、Interface、またはEvent Dispatcherのいずれかを決定する場合、またはディスパッターの接続・解離およびソフトリファレンスの処理を行う場合に読むこと。
- Epicドキュメント：[Blueprints ビジュアルスクリプティング](https://dev.epicgames.com/documentation/unreal-engine/overview-of-blueprints-visual-scripting-in-unreal-engine)。

## 関連 Skills

- `unreal-cpp-gameplay`:  C++クラスの基本  Blueprintsいつ論理を論理に移すの C++.
- `unreal-enhanced-input`: これらのグラフに供給される入力イベント。
- `unreal-behavior-trees`: Blueprints がトリガーするAI決定。

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- 現在のリリース: UE 5.8 (5.8.4 ホットフィックス, 2026年10月); UE 5.9 はプレビューフォーム中:
- 5.8: ローカル変数がメンバー変数の名前を再利用できなくなる; 既存の衝突判定は手動で名前を変更しなければならない:
- 5.9 プレビュー：新しいPythonおよびエディタユーティリティブルーインプト関数により、スクリプトからBlueprints、グラフ、ノード、変数を生成・編集可能になり、エディタMCPにはBlueprintsツールセットが追加された。
- ソース： [UE 5.8 リリースノート](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-8-release-notes?application_version=5.8), [UE 5.9 プレビューリリースノート](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes), [Epic unreal-mcp プラグイン](https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin).
