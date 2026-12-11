<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# LÖVE (Love2D) コア

LÖVEゲームのビルドとデバッグを行う。新規コードは**LÖVE 11.5**、現在の安定版をターゲットとしています；12.0は未リリースでありAPIを変更しているため、11.xゲームに12.0の例をコピーしないでください。

## 使いどころ

- LÖVE ゲームの開始またはループ、タイミング、入力、描画、スケーリング、セーブ、スクリーンフローの修正を行う
- `main.lua` が `love.*` を呼び出したり、`conf.lua` を使用したり、`.love` アーカイブを参照するフォルダのいずれか

**使用しない場合：** Defold（Luaも含むが、`game.project`および`.script`ファイル）；ポインタを超える物理ジョイント、シェーダー、ネットワーク；ポータブル設計は関連スキルによって所有されています。

## 作業手順

1. **まず `conf.lua` を読み込む** `t.version` はターゲットLÖVEバージョンと`t.identity`のセーブフォルダを指定する。プロジェクトのバージョンを維持し、0.10、11、12の間のポートを行う場合は事前に確認する。
2. **一度読み込み、頻繁に描画する.** は画像、フォント、キャンバス、音声を `love.load`（またはローダー）内で作成し、`love.draw` または `love.update` に内部で作成しない。
3. **ステップごとにシミュレーションを行う.** は `dt` で運動をスケーリングする；物理、衝突判定、または再現には以下の固定ステップアキュムレーターを使用する。
4. **世界の描画を `push` / `pop` で囲む** とHUDを`pop`の後、スクリーンスペースで描画する。
5. **検証を行う。** に `--frames` のチェックを追加し、タイムアウトで実行してください。出力結果を読み取り、保存ディレクトリのスクリーンショットを開き、実行内容を報告してください。入力としてのフィールドと音声は人間が必要です：ユーザーに短時間でプレイしてもらい、速度、コントロール、音声の状態を報告していただけます。

## パターン: conf.lua にエラーエクスイットハックを設定

```lua
function love.conf(t)
    t.version = "11.5"               -- warns when run on another LÖVE version
    t.identity = "my-game"           -- save folder name; set it before the first release
    t.window.width, t.window.height = 960, 540
end

-- Under --frames, print errors and exit 1 instead of showing the blue error screen.
-- conf.lua runs before main.lua, so this also catches syntax errors in main.lua.
if arg and table.concat(arg, " "):find("--frames", 1, true) then
    function love.errorhandler(msg)
        print("ERROR: " .. tostring(msg) .. debug.traceback("", 2))
        return function() return 1 end
    end
end
```

## パターン: 固定ステップとスクリプト実行

```lua
local STEP = 1 / 60
local acc = 0
local check = { frames = nil, shot = nil, count = 0 }
local player

function love.load(args)             -- args: command-line arguments after the game folder
    for i, a in ipairs(args) do
        if a == "--frames" then check.frames = tonumber(args[i + 1]) end
        if a == "--shot" then check.shot = args[i + 1] end
    end
    love.graphics.setDefaultFilter("nearest", "nearest")  -- before any newImage/newCanvas
    player = { x = 100, y = 100, speed = 120 }            -- pixels per second
end

local function step(dt)
    local dx = (love.keyboard.isDown("right") and 1 or 0)
             - (love.keyboard.isDown("left") and 1 or 0)
    player.x = player.x + dx * player.speed * dt
end

function love.update(dt)
    acc = acc + math.min(dt, 0.25)   -- clamp stalls so the loop cannot spiral
    while acc >= STEP do
        step(STEP)
        acc = acc - STEP
    end
    check.count = check.count + 1
    if check.frames and check.count == check.frames and check.shot then
        love.graphics.captureScreenshot(check.shot)       -- saved in the save directory
    elseif check.frames and check.count > check.frames then
        print("RUN OK frames=" .. check.frames .. " save=" .. love.filesystem.getSaveDirectory())
        love.event.quit(0)
    end
end
```

`love.keypressed(key, scancode, isrepeat)` を使用して一時的な操作を行う場合と、`love.keyboard.isDown` を `step` 内で保持した移動を行う場合がある。

## パターン: ピクセルアートキャンバスとカメラ

```lua
local W, H = 320, 180
local canvas                         -- create in love.load, after setDefaultFilter

function love.draw()
    love.graphics.setCanvas(canvas)
    love.graphics.clear(0.1, 0.1, 0.12)
    love.graphics.push()
    love.graphics.translate(-math.floor(cam.x), -math.floor(cam.y))  -- whole pixels
    drawWorld()
    love.graphics.pop()              -- every push needs a pop, even on an early return
    drawHud()                        -- screen space, after pop
    love.graphics.setCanvas()

    local w, h = love.graphics.getDimensions()
    local s = math.max(1, math.floor(math.min(w / W, h / H)))  -- integer scale only
    love.graphics.draw(canvas, math.floor((w - W * s) / 2), math.floor((h - H * s) / 2), 0, s, s)
end
```

`love.filesystem.write("save.lua", text)` で保存し、`love.filesystem.read` または `love.filesystem.load` で読み込みを行う。保存ファイルは保存ディレクトリに配置される。

## 実行するためのチェック

```sh
love --version
timeout 30 love . --frames 120 --shot frame.png; echo "exit=$?"
```

`RUN OK` が期待され、0を返す。1を返す場合、Luaのエラーとトレースバックが表示され、124を返す場合、ゲームがフリーズしたか、エラーハンドラーが存在しないことを意味する。PNG は表示された保存ディレクトリに存在する。Linux環境でディスプレイがない場合、`xvfb-run -a love . …` を実行する。OpenAL が音声デバイスを開けない場合は、`ALSA_CONFIG_PATH` を `pcm.!default { type null }` を含むファイルに設定する。

## 注意事項

- **ピクセルアートがぼやけている** → 画像は線形フィルタリングにデフォルトする。画像、フォント、キャンバスを作成する前に `love.graphics.setDefaultFilter("nearest", "nearest")` を呼び出し、以前のオブジェクトは `linear` を保持する。描画は低解像度キャンバスに実行され、スケーリングは整数で行われ、カメラオフセットは丸められる。
- **`Maximum stack depth reached (more pushes than pops?)`**→ 1  `push`マッチングなしで `pop`早い段階で飛ばされることが多い  `return`で `love.draw`. このスタックはフレーム間で生存し、128個のエントリを保持しているため、他に類を見ないほどのエントリが1つある  `push`悪いコードが最初にコードが走った後、1フレームあたり約128フレーム(約2 s × × × × で)失敗する。  `Minimum stack depth reached`逆です。
- **プロジェクトフォルダにセーブファイルが存在しない** → `love.filesystem.write` は保存ディレクトリ（`love.filesystem.getSaveDirectory()`、`t.identity` で名前付け；Linux では `~/.local/share/love/<identity>`）にのみ書き込む。ゲームフォルダは読み取り専用である。リリース後に `t.identity` を変更すると、プレイヤーのセーブデータが孤立する。
- **モジュールの状態がリセットされるか、複製される**→ 2つのスペルで必要だった。  `require("screens.menu")`そして  `require("screens/menu")`2つの別々のコピーを読み込みます。 ゲームルートから常に点線のパスを使用してください。
- **同じ「ランダム」レベルが毎回出現する** → LuaJIT の `math.random` は起動時にシードされず、`love.math.random` はシードされる。`love.math.random`（またはリプレイ可能な実行では `love.math.newRandomGenerator(seed)`）を使用する。
- **フレームレートに応じて速度が変化する、またはオブジェクトが停止後にトンネルを通過する** → `dt`でスケールし、`dt`をクリップし、固定レートで物理と衝突判定をステップする。
- **スクリプト実行中に青いエラースクリーンにフリーズする** → デフォルトのエラーハンドラーはユーザーの待ち受けを待つ。上記の`conf.lua`훅を使用してエラーを表示し、1を返す。
- **色が白または完全に不透明になる** → 11.xの色は0～1。`setColor(128, 234,   255)`は白を描く；`love.math.colorFromBytes(128, 234, 255)`のバイト値を使用する。
- **1回の `setColor` 後にすべての要素が色調が変化する。**→ 色はグローバル状態である。 リセットする  `love.graphics.setColor(1, 1, 1)`画像やテキストを描画する前に。
- **`love.conf` には効果がない。**→ 必ず入力してください `conf.lua`以前にも実行されています `main.lua`.
- **キーを保持すると、`love.keypressed` が1回発火する。**→ キーリピートはデフォルトでオフになっています。  `love.keyboard.setKeyRepeat(true)`可能にします。繰り返しは到着します `isrepeat == true`.
- **メモリ使用量が増加し、フレームが遅くなる** → 毎フレームで`newFont`、`newImage`または`newCanvas`が呼び出される。一度作成して再利用する。

## 参考資料

- ゲームがメニュー、一時停止オーバーレイ、複数画面を必要とする場合、`references/state-stack.md` を読み込む。完全なスクリーンのプッシュ/ポップマネージャーとデリゲートされたコールバック、および例のスクリーンが含まれる。

## 関連 Skills

- `save-systems` — 保存フォーマット、セーブスロット、移行設定；`input-systems` — リバインディングとゲームパッド設定。
- `defold-core` — このカタログにある他のLuaエンジン；`pygame-core` — Pythonでの同じループ。

## バージョンに関する注意

最後に確認された日付：2026-11-30。

- LÖVE 11.5 (2023--12-03) が最新の安定版リリースであり、12.0にはまだ安定版リリースが存在しない。
- パターン、チェックコマンドおよびGotchas（フィルタ、`require`スペルイング、シーディング、フレーム間のpush/popエラー、保存ディレクトリ、エラーハンドラー、`colorFromBytes`、キーリピート）は、Xvfbで実行された公式LÖVE 11.5 x86_64 AppImageでテストされました。Wikiからのみ取り上げた情報：`t.window.vsync`は11.0以降に数値として導入され、`love.math.colorFromBytes`は11.3で導入されました。
- 出典：[LÖVEのリリース](https://github.com/love2d/love/releases)、[love2d.org](https://love2d.org/)、[11.5 `love.run` ソース](https://github.com/love2d/love/blob/11.5/src/modules/love/callbacks.lua)、[love.filesystem](https://love2d.org/wiki/love.filesystem)、[love.graphics.setDefaultFilter](https://love2d.org/wiki/love.graphics.setDefaultFilter)、[設定ファイル](https://love2d.org/wiki/Config_Files)。
