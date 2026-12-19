-- Status v1. A dash pair marks a missing reading. Zero is a measured value.
local L = require("@leonida/sdk")
if not L.SDK.supports("Player.vitals") or not L.SDK.supports("Player.pursuit") then return end

local function hex(value: string): L.Color
    local color = L.Color.hex(value)
    return assert(color, "Invalid palette color")
end

local shadow = hex("#021A2880")
local shell = hex("#E0EFEC")
local ink = hex("#123A3D")
local glass = hex("#09262F")
local white = hex("#F1FCF9")
local muted = hex("#ABC8C9")
local rail = hex("#34515B")
local disabled = hex("#1C3740")
local mint = hex("#5AF0BC")
local amber = hex("#FFCA69")
local coral = hex("#FF826E")
local warning = hex("#9B2E32")
local lost = hex("#B15252")

local player: L.PedRef?, vitals: L.VitalStats?, pursuit: L.PursuitState?
local loss: number?
local untilTime = 0

local function enabled()
    return L.SDK.has("graphics.draw") and L.SDK.has("player.read")
end

L.Events.onTick(function(tick)
    local prior, previous = player, vitals
    player, vitals, pursuit = nil, nil, nil
    if not enabled() then return end
    local ped, pedError = L.Player.ped()
    if pedError or not ped then return end
    player = ped

    local hp, healthError = L.Player.vitals()
    local wanted, wantedError = L.Player.pursuit()
    if not healthError then vitals = hp end
    if not wantedError then pursuit = wanted end

    -- Compare adjacent measurements from the same character and health scale.
    -- A new identity, interruption, recovery or missing sample ends the highlight.
    if ped ~= prior or tick.delta == 0 or not previous or not vitals
        or vitals.maxHealth ~= previous.maxHealth or vitals.health > previous.health then
        loss = nil
    elseif vitals.health < previous.health then
        loss = previous.health - vitals.health
        untilTime = tick.time + 1200
    end
end)

local function reading(value: number, maximum: number)
    return string.format("%d / %d", value, maximum)
end

L.Events.onDraw(function(frame)
    if not player or not enabled() then return end
    local area, err = L.Graphics.safeArea()
    if err or not area or area.width < 416 or area.height < 230 then return end
    local left = area.x + 20
    local top = area.y + (area.height - 230) / 2
    local function box(x: number, y: number, w: number, h: number, color: L.Color, radius: number)
        L.Draw.rect(assert((L.Math.rect(left + x, top + y, w, h))), color, radius)
    end
    local function text(value: string, x: number, y: number, size: number, color: L.Color, align: L.TextAlign?)
        local position = assert((L.Math.vec2(left + x, top + y)))
        L.Draw.text(value, position, color, {size = size, align = align or "left"})
    end

    local recent = if frame.time < untilTime then loss else nil
    box(0, 6, 396, 224, shadow, 20)
    box(0, 0, 396, 224, shell, 20)
    box(8, 52, 380, 164, glass, 14)
    box(25, 23, 22, 7, ink, 2)
    box(32.5, 15.5, 7, 22, ink, 2)
    text("PULSE", 59, 15, 23, ink)
    if recent then
        box(248, 10, 124, 32, warning, 8)
        text(string.format("-%d HP", recent), 310, 17, 18, white, "center")
    else
        text("PLAYER STATUS", 368, 18, 16, ink, "right")
    end

    text("HEALTH", 28, 76, 17, muted)
    text(vitals and reading(vitals.health, vitals.maxHealth) or "--", 368, 66, 29, white, "right")
    box(28, 108, 340, 16, vitals and rail or disabled, 4)
    local fraction: number?
    if vitals and vitals.maxHealth > 0 and vitals.health > 0 then
        fraction = L.Math.clamp(vitals.health / vitals.maxHealth, 0, 1)
    end
    if vitals and fraction then
        local width = 340 * fraction
        local color = fraction <= 0.25 and coral or (fraction <= 0.5 and amber or mint)
        if recent then
            local damage = math.min(340 - width, 340 * recent / vitals.maxHealth)
            if damage > 0 then box(28 + width, 108, damage, 16, lost, math.min(4, damage / 2)) end
        end
        box(28, 108, width, 16, color, math.min(4, width / 2))
    end

    text("WANTED", 28, 148, 17, muted)
    text(pursuit and reading(pursuit.level, pursuit.maximum) or "--", 368, 143, 23, white, "right")
    -- Each segment is one level. A zero maximum leaves all six slots disabled.
    for i = 1, 6 do
        local color = disabled
        if pursuit and i <= pursuit.maximum then
            color = i <= pursuit.level and amber or rail
        end
        box(28 + (i - 1) * 58, 180, 50, 16, color, 4)
    end
end)
