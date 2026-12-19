-- The same short jobs run in Lua 5.4 and Luau under the Notices profile.
return function(new)
    local r = new({})
    local hits, steps, delayed, sum = {}, 0, 0, 0
    local ok, err = r.start(function(L)
        local repeating
        repeating = assert(L.Timer.every(250, function(tick)
            hits[#hits + 1] = tick.time
            if #hits == 3 then assert(L.Events.off(repeating)) end
        end))
        assert(L.Timer.after(1100, function(tick)
            assert(tick.time == 5350)
            delayed = delayed + 1
        end))
        local cursor = 1
        assert(L.Events.onTick(function()
            steps = steps + 1
            local last = math.min(cursor + 7, 42)
            for i = cursor, last do sum = sum + i end
            cursor = last + 1
        end))
        assert(L.Events.onStop(function()
            assert(not L.Events.off(repeating))
        end))
    end)
    assert(ok, err)
    local function step(time)
        local success, problem = r.tick(time, {})
        assert(success, problem)
    end
    step(0)
    step(249)
    assert(#hits == 0)
    step(250)
    step(900) -- two deadlines have passed. Only one callback runs.
    assert(#hits == 2 and hits[1] == 250 and hits[2] == 900)
    r.suspend()
    assert(not r.tick(3000, {}))
    r.resume()
    step(5150)
    step(5249)
    assert(#hits == 2 and delayed == 0)
    step(5250)
    assert(#hits == 3 and hits[3] == 5250 and delayed == 0)
    step(5350)
    step(9999)
    assert(#hits == 3 and delayed == 1 and steps == 9 and sum == 903)
    r.stop()
    assert(r.state == "stopped" and not r.tick(10000, {}))
end
