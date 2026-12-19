return function(new)
    local r = new({})
    local codec = r.config.codec
    local function round(value, jsonBytes)
        local blob, size = codec.encode(value)
        assert(type(blob) == "string" and #blob <= 131072 and #blob <= 2 * size)
        if jsonBytes then assert(size == jsonBytes, "unexpected JSON size " .. size) end
        local copy = codec.decode(blob)
        assert(copy ~= nil and type(copy) == type(value))
        if type(value) ~= "table" then assert(copy == value) end
        local again, bytes = codec.encode(copy)
        assert(again == blob and bytes == size)
        return copy, blob
    end

    assert(round(false, 5) == false)
    assert(round(true, 4) == true)
    round(0, 1)
    round(0.1, 3)
    round(-12.125, 7)
    round(1.0000000000000002)
    round(1.2345678901234567)
    round(-1.7976931348623157e308)
    round(2.2250738585072014e-308)
    round(9007199254740991)
    if math.maxinteger then
        round(math.maxinteger)
        round(math.mininteger)
    end
    round("", 2)
    round("Café / 東京 / 🚲")
    round('"' .. string.char(92, 8, 9, 10, 12, 13, 1, 11, 31), 2 + 7 * 2 + 3 * 6)
    round("[]{}A0t1:f", 12)
    round({}, 2)
    local value = {z = true, a = {false, "x"}}
    local copy, blob = round(value, #'{"a":[false,"x"],"z":true}')
    assert(blob == "{1:a[f1:x]1:zt}" and blob == codec.encode({a = {false, "x"}, z = true}))
    assert(copy.z and copy.a[1] == false and copy.a[2] == "x")
    copy.a[2] = "changed"
    assert(value.a[2] == "x" and codec.decode(blob).a[2] == "x")
    local shared = round({value, value, {[""] = false, ["🚲"] = "é"}})
    assert(shared[1] ~= shared[2] and shared[3][""] == false and shared[3]["🚲"] == "é")

    local deep = false
    for _ = 1, 16 do deep = {deep} end
    local _, nested = round(deep, 37)
    assert(codec.encode({deep}) == nil and codec.decode("[" .. nested .. "]") == nil)
    local long = string.rep("a", 65534)
    round(long, 65536)
    assert(codec.encode(long .. "a") == nil)
    assert(codec.decode("65535:" .. long .. "a") == nil)
    assert(codec.decode("[" .. "65534:" .. long .. "]") == nil)
    assert(codec.decode(string.rep("t", 131073)) == nil)
    local quotes = string.rep('"', 32767)
    round(quotes, 65536)
    assert(codec.encode(quotes .. '"') == nil)
    assert(codec.decode("32768:" .. quotes .. '"') == nil)
    local decimals = {}
    for i = 1, 1000 do decimals[i] = 0.1 end
    round(decimals, 4001)

    local cycle = {}
    cycle.self = cycle
    assert(codec.encode(nil) == nil)
    for _, bad in ipairs({cycle, {cycle}, {1, extra = 2}, {[1] = 1, [4] = 4}, {[0] = 1},
        {[1.5] = 1}, {[true] = true}, function() end, math.huge, -math.huge, 0/0}) do
        assert(codec.encode(bad) == nil)
    end
    if setmetatable then
        assert(codec.encode(setmetatable({}, {__metatable = false})) == nil)
    end
    for _, bad in ipairs({"a" .. string.char(0), string.char(128), string.char(192, 128),
        string.char(237, 160, 128), string.char(244, 144, 128, 128)}) do
        assert(codec.encode(bad) == nil and codec.encode({[bad] = true}) == nil)
        assert(codec.decode(#bad .. ":" .. bad) == nil)
        assert(codec.decode("{" .. #bad .. ":" .. bad .. "f}") == nil)
    end

    assert(codec.decode(nil) == nil and codec.decode(false) == nil and codec.decode({}) == nil)
    for i = 0, #blob - 1 do assert(codec.decode(blob:sub(1, i)) == nil) end
    for _, bad in ipairs({"?", "tX", "ff", "[", "{", "[t}", "{1:x}", "{tf}", "{1:at1:af}",
        "{1:bt1:af}", "A", "B1", "Z1", ":", "01:x", "2:x", "9999999999:", "1:xjunk",
        "return 1", string.rep("[", 50000)}) do
        assert(codec.decode(bad) == nil)
    end
    for _, bad in ipairs({"0x12", "01", ".5", "1.", "1e", "1e+", "--3", "+1", " 2", "2 ",
        "1e9999", "1e-9999", "inf", "nan", "1" .. string.char(0)}) do
        assert(codec.decode(string.char(64 + #bad) .. bad) == nil)
    end

    -- The optional host counter handles key and value strings, never UTF-8 validation.
    local calls = 0
    local function count(s)
        calls = calls + 1
        if s == "x" or s == "z" or s == "a" then return 3 end
        return nil
    end
    local accelerated, bytes = codec.encode(value, count)
    assert(accelerated == blob and bytes == #'{"a":[false,"x"],"z":true}' and calls == 3)
    assert(codec.decode(blob, count).a[1] == false and calls == 6)
    assert(codec.encode(string.char(0), count) == nil and codec.decode("1:" .. string.char(0), count) == nil)
    assert(calls == 8)
    assert(codec.encode(string.char(128), count) == nil and codec.decode("1:" .. string.char(128), count) == nil)
    assert(calls == 8)
end
