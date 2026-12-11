<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# セーブシステム

セーブファイルは、クラッシュ、再起動、パッチ後の状態を保持するシリアル化されたスナップショットであり、保存すべき内容の選定、中間保存時のクラッシュによる破壊防止、更新後の古いセーブファイルの読み込みが難しい部分である。このスキルはファイルのフォーマット、書き込み、バージョン管理、スロット、場所を所有する。ジャンルスキルはその中に何を保存するかを決定する

## 使いどころ

- 進捗の保存：ステータス、インベントリID、ワールドフラグ、設定、位置、シード。
- セーブスロット、クイックセーブ、オートセーブ、クラッシュセーフな書き込み、バックアップ。
- コードやコンテンツの変更後に古いセーブデータが失敗する問題。

**このスキルではない：** Roblox クラウドの持続性 (`roblox-datastores`), データモデルそのもの (`godot-resources`, `unity-scriptableobjects`), データの形状を再バインディング (`input-systems`), ビジュアルノベルにおけるセーブ画面とロールバック (`visual-novel`).

## コアワークフロー

1. **存在するものを探す。** 現在のセーブコード (`FileAccess`, `ConfigFile`, `ResourceSaver`, `PlayerPrefs`, `SaveGameToSlot`, `persistentDataPath`) および配布済みセーブをGrepで検索。プレイヤーが既にセーブを持っている場合、以下のすべての変更にはマイグレーションが必要になる。
2. **セーブデータ、オブジェクトではなく。** ID、数値、フラグおよびRNG セード。読み込み時にそのデータからノードとオブジェクトを再構築。ライブ参照やノードパスはリファクタリング後に生き残らない。
3. **整数をスタンプ `version`** は、初回リリースからすべてのセーブに含まれる。
4. **JSON からスタート**（読みやすい、差分が取れる、移行が容易）；サイズや速度の観点で測定された場合にのみバイナリに移行する。
5. **原子的に書く**: 一時ファイル。前のセーブを`.bak`として保持し、その場にリネームする。
6. **防御的に読み込む**: パースし、バージョンを読み込み、新しいセーブは拒否し、古いセーブを段階的にマイグレーションし、検証後適用する。失敗時にはバックアップにフォールバックし、プレイヤーに通知する。
7. **安全な境界でオートセーブ** (チェックポイント、レベル変更)、スロットに分離して、スロットごとに制御される。
8. **チェックを実行**以下の場合、ユーザーに「終了して再起動」テストを依頼する。

## パターン

### 1. 状態をシンプルなデータとして表現

```gdscript
func capture_state() -> Dictionary:
    return {
        "version": SAVE_VERSION,
        "player": { "hp": player.hp, "pos": [player.position.x, player.position.y] },
        "inventory": player.inventory.to_array(),  # ids + counts, not Item nodes
        "flags": world.flags,
        "seed": world.seed,                        # regenerate procedural content
    }

func apply_state(data: Dictionary) -> void:        # rebuild from data; no live references
    player.hp = int(data["player"]["hp"])
    player.position = Vector2(data["player"]["pos"][0], data["player"]["pos"][1])
    player.inventory.from_array(data["inventory"])
    world.flags = data["flags"]
```

### 2. 原子的でクラッシュセーフな書き込み（一時ファイル＋リネーム）

```gdscript
# Godot 4.7. Write a temp file, keep the previous save as .bak, then rename.
func save_atomic(path: String, data: Dictionary) -> Error:
    var tmp := path + ".tmp"
    var f := FileAccess.open(tmp, FileAccess.WRITE)
    if f == null:
        return FileAccess.get_open_error()       # disk full, read-only, no permission...
    if not f.store_string(JSON.stringify(data)):
        return ERR_FILE_CANT_WRITE
    f.close()                                    # flushes Godot's buffer to the OS
    if FileAccess.file_exists(path):
        DirAccess.rename_absolute(path, path + ".bak")   # keep the last good save
    return DirAccess.rename_absolute(tmp, path)

func load_save(path: String) -> Dictionary:      # empty = nothing loadable
    for p in [path, path + ".bak"]:              # .bak covers a crash between renames
        if FileAccess.file_exists(p):
            var data = JSON.parse_string(FileAccess.get_file_as_string(p))
            if data is Dictionary and data.has("version"):
                data["version"] = int(data["version"])   # JSON numbers load as float
                return data
    return {}
# WRONG: opening `path` directly and writing in place — a crash mid-write leaves a
# truncated, unloadable save and destroys the player's progress.
```

クラッシュにより、古いセーバー、新しいセーバー、または(2つの名前の間)は、 `.bak`次にローダーが試みるもの。  `rename()`原子的に標的を置き換える  POSIX1つのボリューム内で、 Godotウィンドウズ  `rename_absolute`ターゲットを削除してから移動するため、Windows は  `.bak`それもそうです。 どちらも  `flush()`また  `close()`通話 `fsync`そのため、保存直後に停電した場合でも、最新のファイルが失われる可能性があります。 返品されたすべての確認  `Error`セーバーが失敗したときにプレイヤーに伝えてください。

### バージョン管理付きロードとマイグレーション

```python
SAVE_VERSION = 3

def load_save(raw_bytes):
    data = parse(raw_bytes)                  # JSON/binary -> dict
    v = int(data.get("version", 1))          # no field = the first shipped schema
    if v > SAVE_VERSION:
        raise NewerSaveError(v)              # save is from a newer build; refuse
    while v < SAVE_VERSION:                   # apply migrations in order, v -> v+1
        data = MIGRATIONS[v](data)
        v += 1
        data["version"] = v
    validate(data)                            # check required keys / ranges
    return data

# Each migration is a pure function from one version's shape to the next.
def migrate_1_to_2(d):
    d["flags"] = {k: True for k in d.pop("completed_quests", [])}  # list -> set-map
    return d
def migrate_2_to_3(d):
    d.setdefault("difficulty", "normal")      # new field: old saves get the default
    return d
MIGRATIONS = {1: migrate_1_to_2, 2: migrate_2_to_3}
```

すべてのマイグレーションを永続的に保持し、そのバージョンのすべてのセーブデータを削除しないようにする。

### スロットと制御された自動セーブ

```gdscript
const SLOT_PATH := "user://save_%d.json"      # manual slots 0..N
const AUTOSAVE_PATH := "user://autosave.json"  # separate file: never clobbers a slot
var _autosave_cooldown := 0.0

func autosave_if_due(dt: float) -> void:
    _autosave_cooldown -= dt
    if _autosave_cooldown <= 0.0:
        save_atomic(AUTOSAVE_PATH, capture_state())
        _autosave_cooldown = 60.0             # at most once a minute; also save on checkpoints
```

### ラウンドトリップおよび破損テスト（ヘッドレス）

```gdscript
# tools/save_roundtrip_test.gd: godot --headless --path . --script res://tools/save_roundtrip_test.gd
extends SceneTree

const PATH := "user://test_save.json"

func _initialize() -> void:
    var saver = load("res://save.gd").new()      # the game's save_atomic / load_save
    var ok := true
    var first := {"version": 3, "player": {"hp": 7, "pos": [1.5, -2.0]}, "flags": {"met_guard": true}}
    var second := first.duplicate(true)
    second["player"]["hp"] = 4
    ok = ok and saver.save_atomic(PATH, first) == OK
    ok = ok and saver.save_atomic(PATH, second) == OK  # first is now the .bak
    var loaded: Dictionary = saver.load_save(PATH)
    # Compare fields, not whole Dictionaries: JSON turned hp 4 into 4.0, and 4 != 4.0 there.
    ok = ok and loaded.get("version") is int and loaded["player"]["hp"] == 4
    ok = ok and loaded["player"]["pos"] == [1.5, -2.0] and loaded["flags"] == second["flags"]
    var f := FileAccess.open(PATH, FileAccess.WRITE)   # simulate a truncated primary
    f.store_string("{\"version\": 3, \"pla")
    f.close()
    ok = ok and saver.load_save(PATH)["player"]["hp"] == 7          # fell back to .bak
    for p in [PATH, PATH + ".bak", PATH + ".tmp"]:
        DirAccess.remove_absolute(ProjectSettings.globalize_path(p))
    print("SAVE_ROUNDTRIP ", "ok" if ok else "FAIL")
    quit(0 if ok else 1)
```

ゲーム自体の保存スクリプトに `res://save.gd` を指す。ファイルがトリップしたため、Godot が `Parse JSON failed` を出力するが、この行はここで期待されるものであり、`.bak` が読み込める場合のみテストが通過する。

## 確認する

1. リターントリップテストを実行：`SAVE_ROUNDTRIP ok` が表示されるべきである。
2. 配布された各バージョンに1つの実際のセーブデータをフィクスチャフォルダに保持し、スキーマ変更後、そのマイグレーションチェーンを経て読み込むテストを行う。
3. バージョンが新しいとステンプされたセーブデータを読み込み、半読み込みではなく、メッセージで拒否されることを確認する。
4. 保存パスを検索してエンジンオブジェクト（`Node`、`Resource`、`var_to_str`、`store_var` でオブジェクトが許容される）を確認；その中には存在してはならない。
5. ユーザーに、中間レベルの保存を依頼し、ゲームを完全に終了させ、再起動し、読み込みを行い、位置、インベントリ、フラグ、クエスト状態など、異なる点を報告してもらいます。Steam クラウドに関しては、別のマシン上で再実行し、保存が到達したかどうかを報告してください。

## 注意事項

- **バージョンフィールドなし。** 最初のパッチにより、すべての既存セーブが推測に帰着する。
- **エンジンオブジェクトやノードパスのシリアライズ** セーブをシーン構造に紐づけているため、名前変更はすべての古いセーブを破壊する。
- **場所を変更しない書き込み** クラッシュや電源切断時にセーブが壊れる。一時ファイルを書き出し、`.bak` を保持する。
- **Godot JSON はすべての数値を浮動小数点数に変換します**: `version` 3回のロードが`3.0`に相当するため、`MIGRATIONS.has(data["version"])`は偽であり、全体の辞書`==`が元のものと比較して失敗し、2^53を超える整数（64ビットID、大きなシード）は桁を失う。`int()`で変換し、大きなIDを文字列として保存するか、状態を`JSON.from_native()` / `JSON.to_native()`でラップする。
- **`JSON.parse_string` における破損ファイル** はエンジンエラーをログに記録し、`null`を返す。プレイヤーまたはログにエラー行とメッセージが必要な場合は、`JSON`インスタンスと`parse()`を使用する。
- **セーブファイルからオブジェクトを読み込む** Godot `str_to_var` または `get_var` にオブジェクトが許可され、`ConfigFile` にオブジェクトを保持する、または `ResourceLoader` に `.tres` に存在するプレイヤーが交換できるオブジェクトが生成され、読み込み時にスクリプトが実行される。セーブはオンラインで共有され、それらはシンプルなデータとして保持される。
- **フロートとロケール** 手動で構築されたテキストフォーマットは、一部のロケールでコンマで小数を表す。エンジンのJSONまたは他のロケール不変のシリアライザを使用する。
- **自動保存が手動保存を上書きする** で、戦闘中半ばに発火し、不整合な状態を保存する。専用のスロットと安全な境界を使用する。
- **実行ファイルのすぐ隣に保存ファイルを置く**：読み取り専用であり、更新によって置き換えられる。エンジンのユーザーごとのフォルダを使用する（参照を参照）。
- **オンラインでクライアントの保存を信頼する** ローカルセーブはプレイヤーが制御するものであり、マルチプレイヤーや経済状態の権限として絶対に使用しない。

## 参考資料

- `references/versioning-and-migration.md`: スキーマの進化（追加、リネーム、削除のマイグレーション）時に読み込み、保存データのコアを維持し、バックアップを回転させ、JSON とバイナリの選択、読み込み時の検証、各エンジンで保存が存在する場所の特定、またはSteam クラウドの設定。

## 関連 Skills

- `roblox-datastores`: クラウドの永続化、リクエスト制限、セッションロック。
- `godot-resources`, `unity-scriptableobjects`: シリアライズするデータモデル。
- `procedural-gen`: 世界ではなく、シードとジェネレーターのバージョンを保存する。
- `rpg`, `survival-crafting`, `visual-novel`: 各ジャンルが保存に格納するデータ。
- `steam-publish`: Steamworks アプリの管理者ページでSteam クラウドが設定されている場所。

## バージョンに関する注意

最後に確認された日付: 2026-11-11

- Godot 4.7: `FileAccess.store_string` は`bool`を返す；`JSON.from_native`/`to_native`が存在する；Windows `DirAccess.rename` はターゲットを削除した後に移動する（`drivers/windows/dir_access_windows.cpp`）。上記のリターンテストは4.7.2ヘッドレスで実行された。
- Steam クラウド：ゲーム終了後および次回起動前に行われるファイルの同期；バイトおよびファイルのクォータを設定する必要がある；Auto-Cloudルートの場合はクロスプラットフォームが推奨される；動的クラウド同期はセッション中にファイルを変更できる (https://partner.steamgames.com/doc/features/cloud).
