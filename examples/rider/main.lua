-- Rider v1. The vehicle, seat and ragdoll state are independent observations.
local L = require("@leonida/sdk")
if not L.SDK.supports("Player.seat") or not L.SDK.supports("Ped.seat")
    or not L.SDK.supports("Ped.isRagdoll") then return end

local shadow = L.Color.hex("#07091466")
local ink = L.Color.hex("#15192D")
local rim = L.Color.hex("#414960")
local white = L.Color.hex("#FCFCFF")
local grey = L.Color.hex("#B6BFD5")
local mint = L.Color.hex("#78E9B7")
local yellow = L.Color.hex("#FFCF5A")
local lilac = L.Color.hex("#BEABFF")
local coral = L.Color.hex("#FF8573")
local sample

local function enabled()
    return L.SDK.has("graphics.draw") and L.SDK.has("player.read") and L.SDK.has("ped.read")
end

L.Events.onTick(function()
    -- Build a fresh card. Never carry a seat or a fall over to the next character.
    sample = nil
    if not enabled() then return end
    local ped, pedError = L.Player.ped()
    if pedError or not ped then return end
    local vehicle, vehicleError = L.Player.vehicle()
    if vehicleError then return end

    local role, accent = "ON FOOT", mint
    if vehicle then
        local seat, seatError = L.Player.seat()
        local confirmed, confirmationError = L.Ped.seat(ped)
        if seatError or confirmationError or seat == nil or seat ~= confirmed then
            role, accent = "SEAT UNKNOWN", grey
        elseif seat == 0 then
            role, accent = "DRIVER", yellow
        else
            role, accent = "PASSENGER " .. tostring(seat), lilac
        end
    end

    local falling, err = L.Ped.isRagdoll(ped)
    if err and err.code ~= "NOT_READY" then return end
    local status, light = "RAGDOLL --", grey
    if not err and falling == true then
        status, light = "RAGDOLL ON", coral
    elseif not err and falling == false then
        status, light = "RAGDOLL OFF", mint
    end
    sample = {role = role, accent = accent, status = status, light = light}
end)

L.Events.onDraw(function()
    if not sample or not enabled() then return end
    local area, err = L.Graphics.safeArea()
    if err or not area or area.width < 404 or area.height < 162 then return end
    local left, top = area.x + 18, area.y + 18
    local function point(x, y)
        return L.Math.vec2(left + x, top + y)
    end
    local function box(x, y, w, h, color, radius)
        L.Draw.rect(L.Math.rect(left + x, top + y, w, h), color, radius)
    end
    local function stroke(x1, y1, x2, y2, width)
        L.Draw.line(point(x1, y1), point(x2, y2), ink, width)
    end

    box(0, 6, 368, 120, shadow, 20)
    box(0, 0, 368, 120, rim, 20)
    box(2, 2, 364, 116, ink, 18)
    box(14, 14, 92, 92, sample.accent, 13)

    -- Transit pictograms show the travel role even when the physics sample is missing.
    if sample.role == "ON FOOT" then
        box(39, 43, 16, 29, ink, 8)
        box(39, 76, 16, 10, ink, 5)
        box(65, 29, 16, 29, ink, 8)
        box(65, 62, 16, 10, ink, 5)
    elseif sample.role == "DRIVER" then
        L.Draw.circle(point(60, 60), 29, ink)
        L.Draw.circle(point(60, 60), 22, yellow)
        stroke(36, 55, 84, 55, 7)
        stroke(60, 55, 60, 85, 7)
        L.Draw.circle(point(60, 59), 10, ink)
    elseif sample.role == "SEAT UNKNOWN" then
        for x = 40, 80, 20 do L.Draw.circle(point(x, 60), 6, ink) end
    else
        L.Draw.circle(point(47, 37), 9, ink)
        stroke(46, 50, 53, 69, 13)
        stroke(47, 67, 77, 67, 12)
        stroke(72, 65, 83, 87, 10)
        stroke(31, 51, 41, 82, 5)
        stroke(39, 81, 65, 81, 5)
    end

    L.Draw.text("RIDER", point(126, 16), sample.accent, {size = 16})
    box(193, 24, 152, 2, rim, 1)
    L.Draw.circle(point(345, 25), 4, sample.accent)
    L.Draw.text(sample.role, point(125, 40), white, {size = 29})
    L.Draw.circle(point(132, 93), 6, sample.light)
    L.Draw.text(sample.status, point(149, 82), sample.light, {size = 17})
end)
