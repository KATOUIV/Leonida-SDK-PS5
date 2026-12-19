-- Start here with no permissions. The SDK reads the package ID from manifest.json.
local L = require("@leonida/sdk")

-- This runs once at startup and again after each reload.
L.Events.onStart(function()
    local id, err = L.SDK.modId()
    if not err and id then L.Debug.log("Started " .. id) end
end)

-- Add tick or draw callbacks below. Check your profile before adding an operation
-- and declare any permissions it needs in manifest.json.
