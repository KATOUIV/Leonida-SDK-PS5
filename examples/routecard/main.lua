-- Canvas v3. A read-only trip card. The stepped track is a progress gauge.
local L = require("@leonida/sdk")
if not (L.SDK.supports("Font.measure") and L.SDK.supports("Draw.circle")
    and L.SDK.supports("Draw.polyline")) then return end

local shadow = L.Color.hex("#120C204D")
local card = L.Color.hex("#241F36F7")
local paper = L.Color.hex("#FFF9F0")
local muted = L.Color.hex("#C9C1DD")
local track = L.Color.hex("#554B70")
local mint = L.Color.hex("#82F1D0")
local gold = L.Color.hex("#FFD180")

local pinX, pinY, initial
local trips = 0
local title, reading, badge, note, accent, progress

local function canRead()
    return L.SDK.has("world.read") and L.SDK.has("player.read")
end

L.Events.onTick(function()
    title = nil
    if not canRead() then
        pinX, pinY, initial = nil, nil, nil
        return
    end
    local pin, pinError = L.World.waypoint()
    if pinError then return end
    if not pin then
        pinX, pinY, initial = nil, nil, nil
        title, reading, badge = "WAYPOINT", "-- m", "NO PIN"
        note, accent, progress = "Place a pin to start a trip.", muted, nil
        return
    end

    local player, playerError = L.Player.position()
    if playerError or not player then return end
    -- Marker altitude is only a hint. Compare horizontal positions in metres.
    local dx, dy = pin.x - player.x, pin.y - player.y
    local distance = math.sqrt(dx * dx + dy * dy)
    if pin.x ~= pinX or pin.y ~= pinY then
        pinX, pinY, initial = pin.x, pin.y, distance
        trips = trips + 1
    end

    title = string.format("TRIP  /  %02d", trips)
    reading = distance >= 1000 and string.format("%.2f km", distance / 1000)
        or string.format("%.0f m", distance)
    note = "Direct distance to waypoint"
    local change = initial > 0 and (initial - distance) / initial or 0
    progress = math.max(0, change)
    if distance < 1 then
        badge, accent, progress = "AT PIN", mint, 1
    elseif initial == 0 then
        badge, accent = "LEFT PIN", gold
    elseif math.abs(change) < 0.005 then
        badge, accent = "START", gold
    elseif change > 0 then
        badge, accent = string.format("%.0f%% CLOSER", math.min(99, change * 100)), mint
    else
        badge = change < -9.99 and "999%+ FARTHER" or string.format("%.0f%% FARTHER", -change * 100)
        accent = gold
    end
end)

local badgeStyle = {size = 21, align = "center", lineHeight = 26}
local noteStyle = {size = 24, maxWidth = 218, overflow = "wrap", maxLines = 2, lineHeight = 29}

L.Events.onDraw(function()
    if not title or not canRead() or not L.SDK.has("graphics.draw") then return end
    local area = L.Graphics.safeArea()
    if not area or area.width < 520 or area.height < 216 then return end
    local measured, err = L.Font.measure(badge, badgeStyle)
    if err or not measured then return end

    local left = area.x + (area.width - 520) / 2
    local top = area.y + area.height - 216
    local function point(x, y) return L.Math.vec2(left + x, top + y) end
    local function box(x, y, w, h) return L.Math.rect(left + x, top + y, w, h) end

    L.Draw.rect(box(0, 6, 520, 200), shadow, 20)
    L.Draw.rect(box(0, 0, 520, 200), card, 20)
    L.Draw.text(title, point(28, 22), muted, {size = 24})
    local width = measured.width + 32
    L.Draw.rect(box(492 - width, 16, width, 38), accent, 19)
    L.Draw.text(badge, point(492 - width / 2, 22), card, badgeStyle)
    L.Draw.text(reading, point(26, 64), paper, {size = math.min(52, 380 / #reading)})
    L.Draw.text(note, point(274, 66), muted, noteStyle)

    -- The five legs are 144, 20, 176, 20 and 144 points long.
    local path = {point(28, 170), point(172, 170), point(172, 150),
        point(348, 150), point(348, 170), point(492, 170)}
    L.Draw.polyline(path, track, 4)
    L.Draw.circle(path[6], 9, accent)
    L.Draw.circle(path[6], 5, card)
    if not progress then return end

    -- Snap to whole points so a nearly completed leg cannot create a zero-length segment.
    local remaining = math.floor(progress * 504 + 0.5)
    local covered = {path[1]}
    for i = 2, #path do
        if remaining <= 0 then break end
        local a, b = path[i - 1], path[i]
        local dx, dy = b.x - a.x, b.y - a.y
        local length = math.abs(dx) + math.abs(dy)
        local f = math.min(1, remaining / length)
        covered[i] = L.Math.vec2(a.x + dx * f, a.y + dy * f)
        remaining = remaining - length
    end
    if #covered > 1 then L.Draw.polyline(covered, accent, 4) end
    L.Draw.circle(covered[#covered], 7, paper)
end)
