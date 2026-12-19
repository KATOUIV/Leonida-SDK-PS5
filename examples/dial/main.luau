-- Controls v1. L1 + R1 + Square requests SDK focus. The game still sees input.
-- D-pad Left/Right previews a swatch. Cross applies it to this HUD only.
-- Circle, a lost connection or ten idle seconds discard the preview.
local L = require("@leonida/sdk")
if not L.SDK.supports("Input.focus") or not L.SDK.supports("Input.focused") then return end

local function paletteColor(hex)
    local color = L.Color.hex(hex)
    assert(color, "Invalid palette color")
    return color
end

local function makeSwatch(name, hex)
    return {name = name, hex = hex, color = paletteColor(hex)}
end

local swatches = {
    makeSwatch("Mint",    "#63F1C4"),
    makeSwatch("Glacier", "#70BBFF"),
    makeSwatch("Orchid",  "#CF96FF"),
    makeSwatch("Ember",   "#FF8067"),
    makeSwatch("Honey",   "#FFD264")
}
local ink = paletteColor("#14182AFB")
local shadow = paletteColor("#07071761")
local white = paletteColor("#F7F9FF")
local muted = paletteColor("#BAC4DC")
local track = paletteColor("#3C455E")
local timeout = 10000
local applied, preview = 1, 1
local pending
local focus
local deadline = 0
local connected = false

local function granted()
    return L.SDK.has("graphics.draw") and L.SDK.has("input.read") and L.SDK.has("input.focus")
end

local function fits(area)
    return area.width >= 468 and area.height >= 280
end

local function requestFocus()
    local task, err = L.Input.focus()
    if err then L.Debug.warn(err.code) else pending = task end
end

local function close()
    if focus then L.Lease.release(focus) end
    focus, deadline, preview = nil, 0, applied
end

local function collect(task, now)
    assert(type(now) == "number")
    local state, err = L.Task.status(task)
    if err then
        pending = nil
        L.Debug.warn(err.code)
        return
    end
    if state == "pending" then return end
    local lease, failure = L.Task.result(task)
    pending = nil
    if failure then
        if failure.code ~= "CANCELLED" and failure.code ~= "DENIED" then L.Debug.warn(failure.code) end
        return
    end
    if not lease then return end
    focus, deadline, preview = lease, now + timeout, applied
end

L.Events.onTick(function(tick)
    connected = granted() and L.Input.available()
    -- Do not keep exclusive input if the palette no longer fits the screen.
    if connected then
        local area = L.Graphics.safeArea()
        if area and not fits(area) then connected = false end
    end
    -- Consume a terminal result even if permission changed during the request.
    if pending then
        if not connected then L.Task.cancel(pending) end
        collect(pending, tick.time)
    end
    if not connected or tick.delta == 0 then
        close()
        return
    end

    if focus then
        if not L.Lease.active(focus) or not L.Input.focused() or tick.time >= deadline then
            close()
        elseif L.Input.pressed("circle") then
            close()
        elseif L.Input.pressed("cross") then
            applied = preview
            close()
        else
            local left, right = L.Input.pressed("dpadLeft"), L.Input.pressed("dpadRight")
            if left ~= right then
                preview = (preview - 1 + (right and 1 or -1)) % #swatches + 1
                deadline = tick.time + timeout
            end
        end
    elseif not pending and L.Input.held("l1") and L.Input.held("r1") and L.Input.pressed("square") then
        requestFocus()
    end
end)

L.Events.onStop(function()
    if pending then L.Task.cancel(pending) end
    close()
end)

L.Events.onDraw(function(frame)
    if not connected or not granted() then return end
    local area, err = L.Graphics.safeArea()
    if err or not area or not fits(area) then return end
    local expires = focus and L.Lease.active(focus) and deadline
    local w, h = expires and 468 or 396, expires and 246 or 60
    local x, y = area.x + (area.width - w) / 2, area.y + 24
    local function point(dx, dy)
        assert(type(dx) == "number" and type(dy) == "number")
        local position = L.Math.vec2(x + dx, y + dy)
        return assert(position)
    end
    local function box(dx, dy, width, height, color, radius)
        assert(type(dx) == "number" and type(dy) == "number")
        local rect = L.Math.rect(x + dx, y + dy, width, height)
        if rect then L.Draw.rect(rect, color, radius) end
    end

    box(0, 7, w, h, shadow, 18)
    box(0, 0, w, h, ink, 18)
    if not expires then
        local chosen = swatches[applied]
        box(18, 16, 28, 28, chosen.color, 8)
        L.Draw.text("DIAL / " .. chosen.name, point(60, 21), chosen.color, {size = 18, align = "left"})
        L.Draw.text(pending and "REQUESTING" or "L1 + R1 + SQUARE", point(378, 22), muted, {size = 16, align = "right"})
        return
    end

    local chosen = swatches[preview]
    L.Draw.text("DIAL  /  HUD ACCENT", point(24, 21), white, {size = 18, align = "left"})
    L.Draw.text(string.format("%02d / %02d", preview, #swatches), point(444, 21), muted, {size = 18, align = "right"})
    for i, swatch in ipairs(swatches) do
        local dx = 24 + (i - 1) * 86
        if i == preview then box(dx - 4, 58, 84, 72, white, 15) end
        box(dx, 62, 76, 64, swatch.color, 11)
        if i == preview then
            L.Draw.circle(point(dx + 38, 94), 11, ink)
            L.Draw.circle(point(dx + 38, 94), 5, swatch.color)
        end
    end
    L.Draw.text(chosen.name, point(24, 144), chosen.color, {size = 30, align = "left"})
    L.Draw.text(chosen.hex, point(444, 150), white, {size = 21, align = "right"})
    L.Draw.text("Left / Right    Cross Apply    Circle Cancel", point(234, 195), muted, {size = 15, align = "center"})
    local remaining = math.max(0, math.min(1, (expires - frame.time) / timeout))
    box(24, 225, 420, 4, track, 2)
    if remaining > 0 then
        local length = 420 * remaining
        box(24, 225, length, 4, chosen.color, math.min(2, length / 2))
    end
end)
