-- Canvas v4. Hold L1 + R1 for all controls. The game still receives the buttons.
-- R3 starts the clock, then finishes a lap and starts the next. Click the touchpad
-- to reset. Tap L2 for older laps or R2 for newer ones. A new lap returns to the top.
local L = require("@leonida/sdk")
if not L.SDK.supports("Draw.clip") or not L.SDK.supports("Layout.fit") then return end

local width, height = 480, 432
local rows, pitch = 4, 40
local list = L.Math.rect(24, 164, 420, rows * pitch)
local edge = L.Color.hex("#75828F")
local panel = L.Color.hex("#10151DFB")
local stripe = L.Color.hex("#232B36")
local alternate = L.Color.hex("#2A3340")
local fastest = L.Color.hex("#253B31")
local white = L.Color.hex("#F6F8FD")
local muted = L.Color.hex("#BAC6D5")
local lime = L.Color.hex("#BEFA74")
local orange = L.Color.hex("#FF7046")

local laps, best, current = {}, nil, 0
local elapsed, offset, target = 0, 0, 0
local previous

local function clock(ms)
    return string.format("%02d:%02d.%03d", math.floor(ms / 60000), math.floor(ms / 1000) % 60, ms % 1000)
end

local function finishLap()
    if current > 0 then
        local lap = {number = current, ms = elapsed, time = clock(elapsed)}
        if not best or elapsed < best.ms then best = lap end
        table.insert(laps, 1, lap)
        if #laps > 32 then table.remove(laps) end
    end
    current, elapsed, offset, target = current + 1, 0, 0, 0
end

local function enabled()
    return L.SDK.has("graphics.draw") and L.SDK.has("input.read")
end

L.Events.onTick(function(tick)
    if not enabled() or not L.Input.available() then
        previous = nil
        return
    end
    -- Start a fresh interval after reconnect or resume. Never replay a held chord.
    local now = math.floor(L.Timer.now())
    local dt = previous and tick.delta > 0 and now - previous or 0
    previous = now
    if dt <= 0 then return end
    if current > 0 then elapsed = elapsed + dt end

    -- Travel one row every 200 ms, independent of the tick rate.
    local step = dt / 200
    offset = offset + math.max(-step, math.min(step, target - offset))
    if not (L.Input.held("l1") and L.Input.held("r1")) then return end
    if L.Input.pressed("touchpad") then
        laps, best, current = {}, nil, 0
        elapsed, offset, target = 0, 0, 0
    elseif L.Input.pressed("r3") then
        finishLap()
    elseif L.Input.pressed("l2") and target + rows < #laps then
        target = target + 1
    elseif L.Input.pressed("r2") and target > 0 then
        target = target - 1
    end
end)

local function label(text, x, y, size, color, align)
    L.Draw.text(text, L.Math.vec2(x, y), color, {size = size, align = align or "left"})
end

local function history()
    if #laps == 0 then
        L.Draw.rect(list, stripe, 6)
        local middle = L.Layout.point(list, 0.5, 0.5)
        label(current == 0 and "Hold L1 + R1 and tap R3 to start" or "Tap R3 with L1 + R1 at the line",
            middle.x, middle.y - 10, 18, muted, "center")
        return
    end

    -- Fix the clip before translating the rows. At most five rows overlap the window.
    local whole = math.floor(offset)
    local shift = math.floor((offset - whole) * pitch + 0.5)
    L.Draw.push()
    L.Draw.clip(list)
    L.Draw.translate(L.Math.vec2(0, -shift))
    for i = whole + 1, math.min(#laps, whole + rows + 1) do
        local lap = laps[i]
        local y = list.y + (i - whole - 1) * pitch
        local screenRow = L.Math.rect(list.x, y - shift, list.width, pitch - 2)
        if L.Layout.intersect(list, screenRow) then
            local background = lap == best and fastest or (i % 2 == 0 and alternate or stripe)
            L.Draw.rect(L.Math.rect(list.x, y, list.width, pitch - 2), background)
            -- Skip distant labels. Draw.clip rejects a line if either edge still straddles the window.
            if L.Layout.contains(list, L.Layout.point(screenRow, 0.5, 0.5)) then
                local delta = string.format("+%.3f", (lap.ms - best.ms) / 1000)
                label(string.format("%02d", lap.number), 38, y + 9, 18, muted)
                label(lap.time, 265, y + 9, 20, lap == best and lime or white, "right")
                label(lap == best and "BEST" or delta, 430, y + 9, 18, lap == best and lime or muted, "right")
            end
        end
    end
    L.Draw.pop()

    if #laps > rows then
        local unit = list.height / #laps
        -- Use the panel itself as the track. Five background strips can overlap
        -- while scrolling, so the thumb leaves the shared cost at 36 or fewer.
        L.Draw.rect(L.Math.rect(452, list.y + offset * unit, 4, rows * unit), orange, 2)
    end
end

L.Events.onDraw(function()
    if not previous or not enabled() then return end
    local area, err = L.Graphics.safeArea()
    if err or not area then return end
    local safe = L.Layout.inset(area, 24)
    local bounds = L.Math.rect(0, 0, math.min(width, safe.width), math.min(height, safe.height))
    local fit = L.Layout.fit(bounds, width / height)
    local scale = fit.width / width
    if scale < 0.7 then return end
    local anchor = L.Layout.point(safe, 1, 0.5)
    L.Draw.push()
    L.Draw.translate(L.Math.vec2(anchor.x - fit.width, anchor.y - fit.height / 2))
    L.Draw.scale(scale)

    L.Draw.rect(L.Math.rect(0, 0, width, height), edge, 16)
    L.Draw.rect(L.Math.rect(2, 2, width - 4, height - 4), panel, 14)
    for i = 0, 3 do
        L.Draw.rect(L.Math.rect(24 + i * 8, 24 + i % 2 * 8, 8, 8), white)
    end
    label("LAP TIMES", 70, 21, 21, white)
    label(current == 0 and "READY" or "LIVE", 456, 23, 18, orange, "right")
    L.Draw.rect(L.Math.rect(24, 69, 5, 34), orange)
    label(string.format("LAP %02d", current), 42, 72, 26, white)
    label(clock(elapsed), 456, 62, 46, white, "right")

    label("LAP", 38, 133, 16, muted)
    label("TIME", 265, 133, 16, muted, "right")
    label("TO BEST", 430, 133, 16, muted, "right")
    history()
    label(best and string.format("BEST  /  LAP %02d", best.number) or "BEST  /  LAP --", 24, 342, 18, lime)
    label(best and best.time or "--:--.---", 456, 339, 23, lime, "right")
    L.Draw.rect(L.Math.rect(24, 380, 432, 2), stripe)
    label("L1 + R1    R3 LAP    L2/R2 SCROLL    PAD RESET", 240, 397, 15, muted, "center")
    L.Draw.pop()
end)
