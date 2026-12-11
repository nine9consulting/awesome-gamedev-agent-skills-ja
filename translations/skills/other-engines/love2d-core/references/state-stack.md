<!-- 上流資料を日本語に翻訳・編集した非公式版です。ライセンスと原著者表記は LICENSE と NOTICE を参照。 -->

# スクリーン状態スタック (LÖVE 11.5)

小さな、完全なスクリーンマネージャー：メニュー → ゲーム → パause、アクティブなスクリーンをスタックに保持することで、オーバーレイ（パauseがゲームの上に重なっている）を簡単に行える。各 *スクリーン* は任意のオプションメソッド `enter`, `leave`, `update(dt)`, `draw`, `keypressed(key)` を持つシンプルな Lua テーブル。

プロジェクトのルートに `state_stack.lua` を配置し、スクリーンを `screens/` 以下に配置してください。以下のモジュール、接続、および例のスクリーンは LÖVE 11.5 で実行されました（メニュー → ゲーム → パウス → 再開）。

## コンテンツ

- [`state_stack.lua`](#state_stacklua): プッシュ、ポップ、スイッチ、現在のスクリーン
- [`main.lua` への接続](#wiring-it-in-mainlua) および [オーバーレイの描画](#drawing-overlays-pause-on-top-of-the-paused-game)
- [例のスクリーン](#example-screens): メニュー、ゲーム、一時停止
- [補足](#notes): モジュールのキャッシュ、読み込み、遷移

## `state_stack.lua`

```lua
-- state_stack.lua — minimal screen/state manager for LÖVE 11.x.
-- A screen is a table that may define: enter, leave, update(dt), draw, keypressed(key).
local Stack = { screens = {} }

-- Add a screen on top (e.g. open a pause overlay above the game).
function Stack.push(screen)
    table.insert(Stack.screens, screen)
    if screen.enter then screen:enter() end
end

-- Remove and return the top screen (e.g. close the pause overlay).
function Stack.pop()
    local screen = table.remove(Stack.screens)
    if screen and screen.leave then screen:leave() end
    return screen
end

-- Replace the top screen entirely (e.g. menu -> game).
function Stack.switch(screen)
    if #Stack.screens > 0 then Stack.pop() end
    Stack.push(screen)
end

function Stack.current()
    return Stack.screens[#Stack.screens]
end

return Stack
```

## `main.lua` への接続

各 LÖVE のコールバックをトップスクリーンにデリゲートします。ヘルパーはメソッドを省略したスクリーンを許容するため、スクリーンは必要に応じてのみメソッドを実装します。

```lua
local Stack = require("state_stack")

-- Call method `name` on the top screen if it exists.
local function forward(name, ...)
    local screen = Stack.current()
    if screen and screen[name] then screen[name](screen, ...) end
end

function love.load()        Stack.push(require("screens.menu")) end
function love.update(dt)    forward("update", dt) end
function love.draw()        forward("draw") end
function love.keypressed(k) forward("keypressed", k) end
```

### パウス画面の上にオーバーレイを描画する場合

パウス画面の後ろにゲームを表示するため、すべてのスクリーンを下から上へ描画し、ただし上層のスクリーンのみを更新する：

```lua
function love.update(dt)
    forward("update", dt)                 -- only the top screen updates
end

function love.draw()
    for _, screen in ipairs(Stack.screens) do   -- draw all, bottom to top
        if screen.draw then screen:draw() end
    end
end
```

## 例のスクリーン

```lua
-- screens/menu.lua
local menu = {}

function menu:draw()
    love.graphics.setColor(1, 1, 1)
    love.graphics.print("MENU — press Enter to play, Esc to quit", 20, 20)
end

function menu:keypressed(key)
    if key == "return" then
        require("state_stack").switch(require("screens.game"))
    elseif key == "escape" then
        love.event.quit()
    end
end

return menu
```

```lua
-- screens/game.lua
local Stack = require("state_stack")
local game = {}

function game:enter()
    self.player = { x = 100, y = 100, speed = 220 }
end

function game:update(dt)
    if love.keyboard.isDown("right") then
        self.player.x = self.player.x + self.player.speed * dt   -- dt-scaled motion
    end
end

function game:draw()
    love.graphics.setColor(0.2, 0.8, 1.0)
    love.graphics.rectangle("fill", self.player.x, self.player.y, 40, 40)
    love.graphics.setColor(1, 1, 1)
    love.graphics.print("P = pause, hold Right to move", 20, 20)
end

function game:keypressed(key)
    if key == "p" then Stack.push(require("screens.pause")) end  -- overlay, game stays beneath
end

return game
```

```lua
-- screens/pause.lua
local Stack = require("state_stack")
local pause = {}

function pause:draw()
    -- Dim the game beneath, then label the overlay.
    love.graphics.setColor(0, 0, 0, 0.5)
    love.graphics.rectangle("fill", 0, 0, love.graphics.getWidth(), love.graphics.getHeight())
    love.graphics.setColor(1, 1, 1)
    love.graphics.print("PAUSED — press P to resume", 20, 60)
end

function pause:keypressed(key)
    if key == "p" then Stack.pop() end   -- return to the game underneath
end

return pause
```

## 補足

- `require("screens.menu")` は各呼び出しで **同じテーブル** を返す（Lua はモジュールをキャッシュするため）ため、ここでのスクリーンはシングルトンとなる。インスタンスごとに新しい状態が必要な場合は、モジュールをファクトリとして作成する: `return function() return setmetatable({}, Screen) end` およびそれを呼び出す
- スクリーンのロジックは `update`/`draw` に保ち、`enter` でブロッキングしないでください。長時間の読み込みはフレーム間でyieldするロードスクリーンに移す必要があります。
- このマネージャーは意図的に遷移やアニメーションを備えていません。クロスフェードを実現したい場合は、スタックの上に`fade`スクリーンをプッシュし、そのスクリーンが縮小するアルファ矩形を描画します。スタックはすでにその機能をサポートしています。
