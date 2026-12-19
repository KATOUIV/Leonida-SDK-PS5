-- Controls v1. All settings belong to this HUD and last until the mod stops.
-- R1 + L3 opens the panel. Game controls remain active.
local L = require("@leonida/sdk")
if not (L.SDK.supports("Input.focus") and L.SDK.supports("Input.focused")) then return end

local function color(hex: string): L.Color
    local c = L.Color.hex(hex)
    return assert(c)
end

local accents = {
    {name = "Aqua", ink = color("#68EAD6")},
    {name = "Amber", ink = color("#FFB75E")},
    {name = "Iris", ink = color("#BAA3FF")},
    {name = "Rose", ink = color("#FF899C")}
}
local paper, muted = color("#F3F7FF"), color("#B0BDD5")
local night, line, rail = color("#101827"), color("#2A3952"), color("#536581")
local function defaults()
    return {accent = 1, opacity = 80, clock = true}
end

local saved, draft = defaults(), defaults()
local page, row = "Display", 1
local lease: L.Lease? = nil
local pending: L.Task<L.Lease>? = nil
local deadline, elapsed = 0, 0
local visible = false
local idle = 30000

local function permitted()
    return L.SDK.has("graphics.draw") and L.SDK.has("input.read") and L.SDK.has("input.focus")
end

local function close()
    if lease then L.Lease.release(lease) end
    lease, deadline = nil, 0
    page, row = "Display", 1
    draft = {accent = saved.accent, opacity = saved.opacity, clock = saved.clock}
end

local function collect(now: number)
    if not pending or L.Task.status(pending) == "pending" then return end
    local result, failure = L.Task.result(pending)
    pending = nil
    if result then
        lease, deadline = result, now + idle
    elseif failure and failure.code ~= "CANCELLED" and failure.code ~= "DENIED" then
        L.Debug.warn(failure.code)
    end
end

local function selectRow()
    if page == "Display" then
        if row == 1 then
            page = "Appearance"
        elseif row == 2 then
            saved = draft
            close()
        else
            draft = defaults()
            row = 1
        end
    elseif row == 3 then
        draft.clock = not draft.clock
    elseif row == 1 then
        draft.accent = draft.accent % #accents + 1
    end
end

L.Events.onTick(function(tick)
    elapsed = elapsed + math.floor(tick.delta * 1000 + 0.5)
    local area = L.SDK.has("graphics.draw") and L.Graphics.safeArea()
    visible = permitted() and L.Input.available() and area and area.width >= 624 and area.height >= 464 or false
    if pending and not visible then L.Task.cancel(pending) end
    collect(tick.time)
    if not visible or tick.delta == 0 then
        close()
        return
    end
    if not lease then
        if not pending and L.Input.held("r1") and not L.Input.held("l1") and L.Input.pressed("l3") then
            local task, err = L.Input.focus()
            pending = task
            if err then L.Debug.warn(err.code) end
        end
        return
    end
    if not L.Lease.active(lease) or not L.Input.focused() or tick.time >= deadline then
        close()
        return
    end

    local up = L.Input.repeatPressed("dpadUp", 400, 140)
    local down = L.Input.repeatPressed("dpadDown", 400, 140)
    local left = L.Input.repeatPressed("dpadLeft", 400, 140)
    local right = L.Input.repeatPressed("dpadRight", 400, 140)
    if L.Input.pressed("circle") then
        if page == "Display" then close() else page, row = "Display", 1 end
    elseif L.Input.pressed("cross") then
        selectRow()
    elseif up ~= down then
        row = (row - 1 + (down and 1 or -1)) % 3 + 1
    elseif left ~= right and page == "Appearance" then
        local direction = right and 1 or -1
        if row == 1 then
            draft.accent = (draft.accent - 1 + direction) % #accents + 1
        elseif row == 2 then
            draft.opacity = math.max(40, math.min(100, draft.opacity + direction * 10))
        else
            draft.clock = right == true
        end
    else
        return
    end
    if lease then deadline = tick.time + idle end
end)

L.Events.onStop(function()
    if pending then L.Task.cancel(pending) end
    close()
end)

L.Events.onDraw(function(frame)
    if not visible or not permitted() then return end
    local area = L.Graphics.safeArea()
    if not area or area.width < 624 or area.height < 464 then return end
    -- Leave room for status bars in the upper left.
    local x, y = area.x + 24, area.y + math.min(100, area.height - 440)
    local function point(dx: number, dy: number): L.Vec2
        local v = L.Math.vec2(x + dx, y + dy)
        return assert(v)
    end
    local function box(dx: number, dy: number, w: number, h: number, c: L.Color, r: number)
        local rect = L.Math.rect(x + dx, y + dy, w, h)
        if rect then L.Draw.rect(rect, c, r) end
    end
    local function label(s: string, dx: number, dy: number, size: number, c: L.Color)
        L.Draw.text(s, point(dx, dy), c, {size = size})
    end
    local open = lease and L.Lease.active(lease)
    local settings = open and draft or saved
    local accent = accents[settings.accent]
    local tint = accent.ink
    local alpha = math.floor(255 * settings.opacity / 100 + 0.5)
    local backing = L.Color.rgba(13, 21, 37, alpha)
    if not backing then return end
    local seconds = math.floor(elapsed / 1000)
    local clock = string.format("%02d:%02d", math.floor(seconds / 60), seconds % 60)

    -- The compact strip doubles as a live preview while editing.
    box(0, 0, 576, 70, backing, 16)
    box(22, 29, 6, 14, tint, 3)
    box(33, 20, 6, 32, tint, 3)
    box(44, 25, 6, 22, tint, 3)
    label("STUDIO", 66, 20, 24, paper)
    label(accent.name, 181, 23, 19, tint)
    label(settings.opacity .. "%", 280, 23, 19, paper)
    if settings.clock then label(clock, 353, 23, 19, paper) end
    label(open and "PREVIEW" or (pending and "WAIT" or "R1 + L3"), 467, 24, 17, muted)
    if not open then return end

    box(0, 80, 576, 334, night, 20)
    label(page, 26, 100, 30, paper)
    label("0" .. row .. " / 03", 470, 107, 18, muted)
    local custom = page == "Appearance"
    local names: {string} = custom and {"Accent", "Opacity", "Show clock"} or {"Appearance", "Apply", "Reset preview"}
    for i, name in ipairs(names) do
        local top = 151 + (i - 1) * 62
        if row == i then
            box(16, top, 544, 56, line, 12)
            box(16, top + 12, 4, 32, tint, 2)
        end
        label(name, 37, top + 14, 22, row == i and paper or muted)
    end
    if custom then
        for i, option in ipairs(accents) do
            local center = 392 + (i - 1) * 45
            if i == draft.accent then L.Draw.circle(point(center, 179), 18, paper) end
            L.Draw.circle(point(center, 179), 13, option.ink)
        end
        local length = 200 * draft.opacity / 100
        box(260, 237, 200, 8, rail, 4)
        box(260, 237, length, 8, tint, 4)
        L.Draw.circle(point(260 + length, 241), 10, paper)
        label(draft.opacity .. "%", 484, 228, 20, tint)
        label(draft.clock and "ON" or "OFF", 403, 290, 20, paper)
        box(479, 288, 56, 30, draft.clock and tint or rail, 15)
        L.Draw.circle(point(draft.clock and 520 or 494, 303), 10, night)
    else
        label("Edit", 470, 165, 21, tint)
        label("Session", 445, 227, 21, muted)
        label("Defaults", 438, 289, 21, muted)
    end
    box(24, 349, 528, 2, line, 1)
    local fraction = math.min(1, (deadline - frame.time) / idle)
    if fraction > 0 then box(24, 349, 528 * fraction, 2, tint, 0) end
    label(custom and "Left/Right   Edit     X   Select     O   Back"
        or "Up/Down   Move     X   Select     O   Cancel", 26, 368, 17, muted)
end)
