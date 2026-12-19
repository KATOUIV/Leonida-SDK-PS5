-- Byte format for one JSON-compatible value. It has no executable expressions.
-- f/t, A..X + 1..24 decimal bytes, byteCount:UTF-8, [values], {sorted key/value pairs}.
-- Empty tables use []. Each token costs at most twice its compact JSON spelling.
local byte, sub = string.byte, string.sub
local limit, depthLimit = 65536, 16

local function textSize(s, stringBytes)
    if #s > limit - 2 or not utf8.len(s) then return nil end
    -- Optional host accelerator includes both quotes and rejects embedded NUL.
    if stringBytes then return stringBytes(s) end
    local n = #s + 2
    for i = 1, #s do
        local c = byte(s, i)
        if c < 32 then
            if c == 0 then return nil end
            if c == 8 or c == 9 or c == 10 or c == 12 or c == 13 then
                n = n + 1
            else
                n = n + 5
            end
        elseif c == 34 or c == 92 then
            n = n + 1
        end
    end
    return n
end

local function decimal(n)
    if n ~= n or n == math.huge or n == -math.huge then return nil end
    if n == 0 then return 1 / n < 0 and "-0" or "0" end
    -- Preserve exact Lua integers. Most short decimals already round-trip.
    local s = tostring(n)
    if #s > 2 and sub(s, -2) == ".0" then s = sub(s, 1, -3) end
    if #s <= 24 and tonumber(s) == n then return s end
    -- Lua 5.4 tostring can round a double to 14 significant digits.
    s = string.format("%.15g", n)
    if tonumber(s) == n then return s end
    s = string.format("%.16g", n)
    if tonumber(s) == n then return s end
    s = string.format("%.17g", n)
    if #s <= 24 and tonumber(s) == n then return s end
end

local function encode(value, stringBytes)
    local parts, active, cost = {}, {}, 0
    local function putString(s)
        local n = textSize(s, stringBytes)
        if not n or cost + n > limit then return false end
        cost = cost + n
        parts[#parts + 1] = #s .. ":" .. s
        return true
    end
    local function write(v, depth)
        local kind = type(v)
        if kind == "boolean" then
            parts[#parts + 1] = v and "t" or "f"
            cost = cost + (v and 4 or 5)
        elseif kind == "number" then
            local s = decimal(v)
            if not s then return false end
            parts[#parts + 1] = string.char(64 + #s) .. s
            cost = cost + #s
        elseif kind == "string" then
            return putString(v)
        elseif kind == "table" then
            if depth == 0 or active[v] or (getmetatable and getmetatable(v) ~= nil) then return false end
            active[v] = true
            local count, last, keys = 0, 0, nil
            cost = cost + 2
            for k in pairs(v) do
                count = count + 1
                if count > 1 then cost = cost + 1 end -- comma
                if type(k) == "string" then
                    if last > 0 or #k > limit - 2 then return false end
                    keys = keys or {}
                    keys[count] = k
                    cost = cost + 1 -- colon
                elseif type(k) == "number" and not keys and k > 0 and k % 1 == 0 then
                    if k > last then last = k end
                else
                    return false
                end
                if cost + count > limit then return false end
            end
            if keys then
                table.sort(keys)
                parts[#parts + 1] = "{"
                for _, k in ipairs(keys) do
                    if not putString(k) or not write(v[k], depth - 1) then return false end
                end
                parts[#parts + 1] = "}"
            else
                if last ~= count then return false end
                parts[#parts + 1] = "["
                for i = 1, count do
                    if not write(v[i], depth - 1) then return false end
                end
                parts[#parts + 1] = "]"
            end
            active[v] = nil
        else
            return false
        end
        return cost <= limit
    end
    if not write(value, depthLimit) then return nil end
    return table.concat(parts), cost
end

-- Check decimal grammar before tonumber (which also accepts whitespace and hex).
local function digit(c)
    return c and c >= 48 and c <= 57
end
local function number(s)
    local i = byte(s, 1) == 45 and 2 or 1
    if not digit(byte(s, i)) then return nil end
    if byte(s, i) == 48 then
        i = i + 1
    else
        repeat i = i + 1 until not digit(byte(s, i))
    end
    if byte(s, i) == 46 then
        i = i + 1
        if not digit(byte(s, i)) then return nil end
        repeat i = i + 1 until not digit(byte(s, i))
    end
    if byte(s, i) == 101 or byte(s, i) == 69 then
        i = i + 1
        if byte(s, i) == 45 or byte(s, i) == 43 then i = i + 1 end
        if not digit(byte(s, i)) then return nil end
        repeat i = i + 1 until not digit(byte(s, i))
    end
    if i <= #s then return nil end
    if s == "-0" then return -0.0 end
    local n = tonumber(s)
    if not n or n ~= n or n == math.huge or n == -math.huge or (n == 0 and s ~= "0") then return nil end
    return n
end

local function decode(blob, stringBytes)
    if type(blob) ~= "string" or #blob == 0 or #blob > 2 * limit then return nil end
    local pos, cost = 1, 0
    local function readString()
        local start, length = pos, 0
        while digit(byte(blob, pos)) do
            if pos - start >= 5 then return nil end
            length = length * 10 + byte(blob, pos) - 48
            pos = pos + 1
        end
        if pos == start or byte(blob, pos) ~= 58 or pos + length > #blob then return nil end
        if pos - start > 1 and byte(blob, start) == 48 then return nil end
        local s = sub(blob, pos + 1, pos + length)
        pos = pos + length + 1
        local n = textSize(s, stringBytes)
        if not n or cost + n > limit then return nil end
        cost = cost + n
        return s
    end
    local function read(depth)
        local tag = byte(blob, pos)
        if not tag or cost >= limit then return nil end
        if digit(tag) then return readString() end
        pos = pos + 1
        if tag == 116 then cost = cost + 4 return true end -- t
        if tag == 102 then cost = cost + 5 return false end -- f
        if tag >= 65 and tag <= 88 then
            local first = pos
            pos = pos + tag - 64
            if pos > #blob + 1 then return nil end
            cost = cost + pos - first
            return number(sub(blob, first, pos - 1))
        end
        if depth == 0 or (tag ~= 91 and tag ~= 123) then return nil end
        local object = tag == 123
        local close = object and 125 or 93
        local result, previous, count = {}, nil, 0
        cost = cost + 2
        while byte(blob, pos) ~= close do
            count = count + 1
            if count > 1 then cost = cost + 1 end
            local key = count
            if object then
                key = readString()
                if not key or (previous and previous >= key) then return nil end
                previous = key
                cost = cost + 1
            end
            local v = read(depth - 1)
            if v == nil then return nil end
            result[key] = v
        end
        pos = pos + 1
        return result
    end
    local value = read(depthLimit)
    if pos ~= #blob + 1 or cost > limit then return nil end
    return value
end

return {encode = encode, decode = decode}
