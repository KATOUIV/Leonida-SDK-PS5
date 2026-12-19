-- A missing grant never causes a write. Save during tick, never during shutdown.
local L = require("@leonida/sdk")
local nextCount, save
L.Events.onStart(function()
    if not L.SDK.has("storage.read") or not L.SDK.has("storage.write") then return end
    local n, err = L.Storage.get("starts")
    if err then L.Debug.warn(err.code) return end
    if n == nil then n = 0 end
    if type(n) ~= "number" or n < 0 or n % 1 ~= 0 then
        L.Debug.warn("Unexpected settings format")
        return
    end
    nextCount = n + 1
end)
L.Events.onTick(function()
    if nextCount then
        local task, err = L.Storage.set("starts", nextCount)
        nextCount = nil
        if err then L.Debug.warn(err.code) return end
        save = task
    elseif save then
        local ok, err = L.Task.result(save)
        if err and err.code == "NOT_READY" then return end
        save = nil
        if err then L.Debug.warn(err.code)
        elseif ok then
            local count, readError = L.Storage.get("starts")
            if readError then L.Debug.warn(readError.code)
            elseif type(count) == "number" then L.Debug.log("Counter committed " .. tostring(count))
            else L.Debug.warn("Unexpected settings format") end
        end
    end
end)
