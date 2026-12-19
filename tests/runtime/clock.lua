-- Synthetic Clock v1. A tick and its draw must see the same post-commit time.
return function(new)
    local grants={"world.read","world.time"}
    local function expect(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code..", got "..tostring(err and err.code))
    end
    local function clock(h,m,s) return {hour=h,minute=m,second=s} end
    local function instance(owners)
        local r=new(grants,{owners=owners or {}})
        local action,expected,draws
        local function check(L)
            if not expected then
                expect("DENIED",L.World.clock())
                return
            end
            local t=assert(L.World.clock())
            assert(t.hour==expected.hour and t.minute==expected.minute and t.second==expected.second,
                string.format("Tick %d got %02d:%02d:%02d",r.sequence,t.hour,t.minute,t.second))
            t.hour=99
            assert(L.World.clock().hour==expected.hour)
        end
        assert(r.config.advanceClock and r.config.rotation and not r.config.pursuit)
        assert(r.start(function(L)
            assert(L.SDK.supports("World.advance") and not L.SDK.supports("World.clockAt"))
            assert(not L.SDK.supports("Player.limitWanted"))
            expect("WRONG_PHASE",L.World.advance(60))
            L.Events.onTick(function()
                check(L)
                if action then action(L) end
                check(L)
            end)
            L.Events.onDraw(function()
                check(L)
                expect("WRONG_PHASE",L.World.advance(60))
                draws=draws+1
            end)
        end))
        local function step(delta,snapshot,time,fn)
            action,expected,draws=fn,time,0
            local ok,err=r.tick(r.time+delta,snapshot)
            assert(ok,err)
            r.draw(r.time,1920,1080)
            for _,e in ipairs(r.events) do
                if e.kind=="fault" or e.kind=="cleanupError" then error(e.data.message or e.kind) end
            end
            assert(draws==1 and r.state=="running")
        end
        return r,step
    end

    local r,step=instance()
    local active={player={id="a",health=100,control=true}}
    local noon=clock(12,0,0)
    local task,other
    local function unavailable(L) expect("NOT_READY",L.World.advance(1)) end
    local function conflict(L) expect("CONFLICT",L.World.advance(1)) end
    step(0,{},noon,unavailable)
    step(0,active,noon,function(L)
        for _,value in ipairs({-1,0,1.5,86401,math.huge}) do
            expect("INVALID_ARGUMENT",L.World.advance(value))
        end
        task=assert(L.World.advance(1))
        assert(L.Task.status(task)=="pending")
        expect("NOT_READY",L.Task.result(task))
    end)
    step(250,{},clock(12,0,1),function(L)
        assert(not L.Task.cancel(task) and L.Task.result(task)==true)
        expect("STALE_HANDLE",L.Task.result(task))
        task=assert(L.World.advance(86400))
        other=assert(L.World.advance(30))
    end)
    step(750,{},clock(12,0,2),function(L)
        assert(L.Task.result(task)==true)
        expect("CONFLICT",L.Task.result(other))
    end)
    -- Matching time samples are ordinary progression across the poll boundary.
    step(0,{world={clock=clock(23,59,58)}},clock(23,59,58),function(L)
        task=assert(L.World.advance(3))
    end)
    step(1000,{world={clock=clock(23,59,59)}},clock(0,0,2),function(L)
        assert(L.Task.result(task)==true)
        task=assert(L.World.advance(100))
        assert(L.Task.cancel(task))
        other=assert(L.World.advance(600))
    end)
    local patched=clock(10,11,12)
    step(0,{world={clock=patched}},patched,function(L)
        expect("CANCELLED",L.Task.result(task))
        expect("CONFLICT",L.Task.result(other))
        task=assert(L.World.advance(60))
    end)
    step(0,{world={clockOverride=true}},patched,function(L)
        expect("CONFLICT",L.Task.result(task))
        conflict(L)
    end)
    step(1000,{},patched,conflict)
    step(0,{world={clock=noon}},noon,conflict)
    step(1000,{world={clockOverride=false}},noon)
    -- Repeated subsecond steps must not lose a second to rounding.
    for i=1,50 do step(20,{},clock(12,0,i==50 and 1 or 0)) end
    local t=clock(12,0,1)
    local function submit(L) task=assert(L.World.advance(60)) end
    for _,case in ipairs({
        {{health=0},"NOT_READY"},{{control=false},"NOT_READY"},
        {{id="replacement"},"STALE_HANDLE"},{false,"STALE_HANDLE"}
    }) do
        step(0,active,t,submit)
        step(0,{player=case[1]},t,function(L)
            expect(case[2],L.Task.result(task))
            if case[2]=="NOT_READY" or case[1]==false then unavailable(L) end
        end)
    end
    step(0,active,t,submit)
    assert(r.suspend() and r.resume())
    step(9000,{},t,function(L)
        expect("CANCELLED",L.Task.result(task))
        submit(L)
    end)
    r.setGrants({"world.read"})
    step(0,{},t,function(L)
        expect("DENIED",L.Task.result(task))
        expect("DENIED",L.World.advance(1))
    end)
    r.setGrants({"world.time"})
    step(0,{},nil,submit)
    step(0,{},nil,function(L) assert(L.Task.result(task)==true) end)
    r.setGrants(grants)
    step(0,{},clock(12,1,1))
    local jumps={}
    for _,event in ipairs(r.events) do
        if event.kind=="gameplay" and event.data.operation=="World.advance" then
            jumps[#jumps+1]=event.data.effect
        end
    end
    assert(#jumps==4 and jumps[1].seconds==1 and jumps[1].days==0)
    assert(jumps[2].seconds==86400 and jumps[2].days==1)
    assert(jumps[3].seconds==3 and jumps[3].days==1 and jumps[4].seconds==60)
    assert(r.stop() and not next(r.config.owners))

    -- Separate simulated worlds can share a host's command arbitration.
    local owners={}
    local a,first=instance(owners)
    local b,second=instance(owners)
    first(0,active,noon,submit)
    second(0,active,noon,function(L) other=assert(L.World.advance(600)) end)
    first(0,{},clock(12,1,0),function(L) assert(L.Task.result(task)==true) end)
    second(0,{},noon,function(L) expect("CONFLICT",L.Task.result(other)) end)
    assert(a.stop() and b.stop() and not next(owners))
end
