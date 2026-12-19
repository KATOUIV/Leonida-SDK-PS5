-- Motion v1. Observe the current clip without starting or changing playback.
local L = require("@leonida/sdk")
if not L.SDK.supports("Animation.current") or not L.SDK.supports("Catalog.find") then return end

local function hex(value: string): L.Color
    local color = L.Color.hex(value)
    return assert(color, "Invalid palette color")
end

local shadow = hex("#030A1980")
local panel = hex("#101828FA")
local track = hex("#33445E")
local ticks = hex("#607591")
local secondary = hex("#B6C7DD")
local white = hex("#F7FAFF")
local mint = hex("#64F1C4")
local apricot = hex("#FFB578")
local titleStyle: L.TextStyle = {size = 36, maxWidth = 264, maxLines = 1, overflow = "ellipsis"}
local percentStyle: L.TextStyle = {size = 40, align = "right"}
local rateStyle: L.TextStyle = {size = 16, align = "right"}
local modeStyle: L.TextStyle = {size = 16, align = "center"}

local clip: L.AssetInfo?
local sample: L.AnimationState?
local percent: string?, rate: string?

local function visible()
    return L.SDK.has("graphics.draw") and L.SDK.has("player.read") and L.SDK.has("animation.read")
end

L.Events.onTick(function()
    -- Drop the previous reading even when the new snapshot is unavailable.
    sample = nil
    if not visible() then return end
    local ped, playerError = L.Player.ped()
    if playerError or not ped then return end
    local state, readError = L.Animation.current(ped, "fullBody")
    if readError or not state then return end

    if not clip or clip.id ~= state.clip then
        local info, lookupError = L.Catalog.find("animation", state.clip)
        if lookupError or not info then return end
        clip = info
    end
    -- Progress belongs to one cycle. A loop can wrap back to zero on any tick.
    sample = state
    percent = string.format("%d%%", math.floor(state.progress * 100 + 0.5))
    rate = string.format("%gx", state.rate)
end)

L.Events.onDraw(function()
    local current, info = sample, clip
    local percentText, rateText = percent, rate
    if not current or not info or not percentText or not rateText or not visible() then return end
    local area, err = L.Graphics.safeArea()
    if err or not area or area.width < 432 or area.height < 202 then return end
    local left, top = area.x + (area.width - 432) / 2, area.y + 32
    local function point(x: number, y: number): L.Vec2
        return assert((L.Math.vec2(left + x, top + y)))
    end
    local function box(x: number, y: number, w: number, h: number): L.Rect
        return assert((L.Math.rect(left + x, top + y, w, h)))
    end
    local accent = current.looping and mint or apricot

    L.Draw.rect(box(0, 6, 432, 164), shadow, 22)
    L.Draw.rect(box(0, 0, 432, 164), panel, 22)
    L.Draw.rect(box(24, 24, 4, 12), accent, 2)
    L.Draw.rect(box(31, 20, 4, 20), accent, 2)
    L.Draw.rect(box(38, 26, 4, 8), accent, 2)
    L.Draw.text("FULL BODY", point(55, 22), secondary, {size = 17})
    L.Draw.text(rateText, point(317, 22), secondary, rateStyle)
    L.Draw.rect(box(334, 15, 74, 30), accent, 15)
    L.Draw.text(current.looping and "LOOP" or "ONCE", point(371, 22), panel, modeStyle)

    L.Draw.text(info.label, point(24, 60), white, titleStyle)
    L.Draw.text(percentText, point(408, 57), accent, percentStyle)

    local fill = 384 * current.progress
    L.Draw.rect(box(24, 119, 384, 10), track, 5)
    if fill > 0 then L.Draw.rect(box(24, 119, fill, 10), accent, math.min(5, fill / 2)) end
    for i = 0, 4 do
        L.Draw.rect(box(23 + 96 * i, 138, 2, 6), ticks, 1)
    end
    L.Draw.circle(point(24 + fill, 124), 9, panel)
    L.Draw.circle(point(24 + fill, 124), 6, white)
end)
