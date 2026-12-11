<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# Godot GDScript ヘッドレステスト (4.x)

ターミナルまたはCIからGDScriptテストを実行し、意味のあるプロセス終了コードを取得。対象は**Godot 4.7** CLI；`--headless`はすべての4.xエディタバイナリに内蔵されている

このスキルのほとんどに関わるルール：**Godot の終了コードは、あなたのランナーが `quit()` に渡す内容だけを反映しています。** スクリプトエラー、`push_error()` および失敗した `assert()` 呼び出しはゼロにしないので、ランナー自身が失敗をカウントします。

## 作業手順

1. **バイナリを確認する。** `godot --headless --version` がバージョンを出力し、ウィンドウを開かない.
2. **毎回のチェックアウト時にインポートする。** `godot --headless --path <project> --import`。`.godot/` は通常コミットされないため、`class_name` の型が解決されず（`Identifier "X" not declared in the current scope`）、インポートされたアセットが読み込めない。
3. **ランナーを `SceneTree` スクリプトとして記述**（パターン1）。`_initialize()` は最初のフレームの前に実行され、`.tscn` は不要です。
4. **ヘルパーを使って失敗をカウントし、最終的に `quit(1 if failed > 0 else 0)` で終了**裸でテストに失敗しないでください `assert()`デバッグビルドで、失敗したアサトが停止する  `_initialize()`前に `quit()`そして、そのプロセスは決して抜け出さない。
5. **実行する。** `godot --headless --path <project> --script res://tests/test_runner.gd`（プロジェクト外のランナーへの絶対パスでも動作）を実行し、終了コードを読み取る。
6. **CI でのテスト** にインポートステップ、ステップタイムアウト、およびstdoutとstderrをファイルにキャプチャを追加（パターン3）。
7. **グリーンランを信頼する前に、ランナー自体を検証する。** が意図的に1つのアサーションを破り、終了コードが1になることを確認した後、元の状態に戻す。終了コードが常に0のランナーは CI を永遠に通過する。

テストファイルなしで迅速なチェックを行う場合、シーンを数百フレーム分実行し、ログをスキャンしてください。実行中に発生したエラーは終了コードを0に保ち続けます：`godot --headless --path <project> --quit-after 300 res://main.tscn > run.log 2>&1` を実行し、`grep -nE "SCRIPT ERROR|^ERROR:" run.log` を実行（一致しない場合、クリーン）

## パターン

### 1. 最小限の SceneTree テストランナー（実際の終了コード付き）

```gdscript
# res://tests/test_runner.gd
# godot --headless --path . --script res://tests/test_runner.gd
extends SceneTree

var passed := 0
var failed := 0

func _initialize() -> void:
    for t: String in ["test_add", "test_load"]:
        if call(t) != true:                       # a runtime error returns false (or null), not true
            failed += 1
            push_error("FAIL %s: did not finish (runtime error?)" % t)
    print("Results: %d passed, %d failed" % [passed, failed])
    quit(1 if failed > 0 else 0)

func assert_eq(actual, expected, label: String) -> void:
    if actual == expected:
        passed += 1
    else:
        failed += 1
        push_error("FAIL %s: expected %s, got %s" % [label, expected, actual])

func test_add() -> bool:
    assert_eq(2 + 2, 4, "add")
    return true

func test_load() -> bool:
    assert_eq(load("res://icon.svg") != null, true, "icon loads")
    return true
```

テストは最終行で `true` を返すため、途中で終了するテストもカウントされます：実行中に `null` にメソッドを呼び出すような実行時エラーは、その関数のみを終了させ、呼び出し元にデフォルト値（`false` が `-> bool` テストの場合、`null` が未指定型の場合）を渡します。`await` が発生するテストでは、ループ内で `await call(t)` を使用してください。

### 2. フレーム、タイマー、またはシグナルが必要なテスト

```gdscript
extends SceneTree

var failed := 0

func _initialize() -> void:
    await run_tests()
    print("Results: %d failed" % failed)
    quit(1 if failed > 0 else 0)

func run_tests() -> void:
    await process_frame                 # root joins the tree on the first frame
    var timer := Timer.new()
    timer.one_shot = true
    root.add_child(timer)
    timer.start(0.1)
    await timer.timeout
    if not timer.is_stopped():
        failed += 1
        push_error("FAIL timer_fires_once")
    timer.queue_free()
```

`_initialize()` は `await` になる可能性があります。最初の `process_frame` 以前は、`root` はツリー内に存在していませんので、その場所に開始された `Timer` は（"ツリー外"）エラーを発生させ、その `timeout` は発火しません。

### 3. CI ステップ (GitHub アクション)

```yaml
- name: Import project (fresh checkout has no .godot/)
  run: godot --headless --path . --import
- name: Run GDScript tests
  timeout-minutes: 5
  run: godot --headless --path . --script res://tests/test_runner.gd > test.log 2> test.err
- name: Show test output
  if: always()
  run: cat test.log test.err
```

`run:` ステップは、非ゼロの終了コードで失敗し、そのディスクリンはランナーの`quit()`に存在する。`timeout-minutes`は、フリーズした`await`に対するバックストップである。

## 注意事項

- **ジョブはCIタイムアウトまで待つ**失敗した裸  `assert()`止まった  `_initialize()`前に  `quit()`(印刷物) `SCRIPT ERROR: Assertion failed`)または  `await`決して発火しない信号で待っている。 カウンターの助け手を使い、長時間のレースがタイマーとの対戦で待ち受けている。
- **`await`は返らず、何のエラーも発生しない** → シグナルを発行するオブジェクトまたはコルーチンを実行しているノードが解放されたため、Godot がコルーチンを静かに放棄する。`SceneTreeTimer` を待つ（`create_timer()` はツリーが所有している）ため、遅延を考慮する。
- **チェックが失敗したにもかかわらず終了コードが0** → `quit(1)` が呼び出されない、または実行中にランタイムエラーでテストが終了し、カウントされなかった（パターン1の `call(t) != true` ループを参照）。
- **終了コードは0だが、ログには`SCRIPT ERROR`が表示されている** → エラーが終了コードを変更しない。スモーク実行のログを `grep` でスキャンする。
- **`--check-only`は`Identifier not found: SomeAutoload`で失敗する** → `--check-only` が1つのスクリプトをパースするが、自動ロードを登録しない。ランナーからスクリプトを読み込むこと（`godot-gdscript` はコンパイルチェックを備えている）
- **ログのgrepで`ERROR: N resources still in use at exit`が検出される** → シーンのテストで作成またはロードされたリソースがシャットダウン時に参照されている。テストで作成したものを解放（または `queue_free()` を解放し、`quit()` まで待つ）。解放されていないシンプルなオブジェクトは `WARNING: … ObjectDB instances were leaked at exit` を出力し、grep がマッチしない。これはテストの失敗ではないため、必要であればその行をフィルタリングする。
- **`Identifier "X" not declared`または"No loader found"はCIのみで表示される** → インポートステップが欠けている。
- **何も起こらないか、エディタが開く** → `--headless` が欠落しているか、`--script` のパスが誤っている；`res://` のパスは `--path` に対して解決される。
- **`The InputMap action "x" doesn't exist`に関するテスト** → アクションが `project.godot` に含まれていない；入力操作を行うテストは、欠落しているアクションを `InputMap.add_action()` で追加できるが、ゲームは実際の Input Map エントリを必要とする。
- **出力が欠落または順序がPowerShellまたはいくつかのCIシェルで不正である** → 出力（stdout）およびエラーログ（stderr）をファイルにリダイレクトし、プロセス終了後にそれらを読み取る。パターン3のようにする。

## 関連 Skills

- `godot-gdscript`: 言語規則およびプロジェクト内のすべてのスクリプトに対するコンパイルチェック
- `godot-2d-movement`, `godot-animation`: コントローラーおよびアニメーション状態向けの事前準備済みヘッドレステストがこのランナーに接続可能
- `godot-export`: CI でのビルドエクスポート、異なる `--headless` の使用

## バージョンに関する注意

最終確認日: 2026-11-30、Godot 4.7.2 ヘッドレスバイナリ（上記すべての動作が再現）および 4.及 4.7.2 CLI ヘルプを使用

- Godot 4.7.2（2026年8月）が現在の安定版であり、4.8はリリース候補（RC1、2026年11月27日）。
- ソース： [Godotのリリース](https://github.com/godotengine/godot/releases), [コマンドラインチュートリアル](https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html), [main.cpp @ 4.7.2](https://github.com/godotengine/godot/blob/4.7.2-stable/main/main.cpp).
