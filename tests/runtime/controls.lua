-- Focus belongs to one generation. Never route the same tick differently
-- simply because the winner runs earlier or later in the catalog.
return function(new)
    local grants={"input.read","input.focus"}
    local function expect(code,v,e)
        assert(v==nil and e and e.code==code,"Expected "..code)
    end
    for _,reverse in ipairs({true,false}) do
        local owners={}
        local function client(name)
            local s={}
            local r=new(grants,{id=name,owners=owners})
            assert(r.start(function(L)
                assert(L.SDK.supports("Input.focus") and L.SDK.supports("Input.focused"))
                expect("WRONG_PHASE",L.Input.focus())
                L.Events.onTick(function()
                    s.available=L.Input.available()
                    s.held=L.Input.held("cross")
                    s.pressed=L.Input.pressed("cross")
                    s.released=L.Input.released("cross")
                    s.focused=L.Input.focused()
                    if s.action then s.action(L) s.action=nil end
                end)
            end))
            s.r=r
            return s
        end
        local a,b=client("org.example.a"),client("org.example.b")
        local now=0
        local function step(held,swap,connected)
            local sample={input={buttons={cross=held},available=connected}}
            now=now+50
            for _,s in ipairs(swap and {b,a} or {a,b}) do
                local ok,err=s.r.tick(now,sample)
                assert(ok,err)
            end
        end
        local function request(s)
            s.action=function(L)
                s.task=assert(L.Input.focus())
                assert(L.Task.status(s.task)=="pending")
                expect("NOT_READY",L.Task.result(s.task))
            end
        end
        local function result(s,code)
            s.action=function(L)
                if code then expect(code,L.Task.result(s.task))
                else
                    s.lease=assert(L.Task.result(s.task))
                    assert(L.Lease.active(s.lease) and L.Input.focused())
                end
                expect("STALE_HANDLE",L.Task.result(s.task))
            end
        end
        step(false)
        request(a) request(b)
        step(true,reverse)
        assert(a.pressed and b.pressed and not a.focused and not b.focused)
        local winner,loser=a,b
        if reverse then winner,loser=b,a end
        result(winner) result(loser,"CONFLICT")
        step(true,not reverse)
        assert(winner.focused and winner.held and not loser.available and not loser.released)
        winner.action=function(L)
            local duplicate=assert(L.Input.focus())
            assert(L.Task.cancel(duplicate))
            assert(L.Lease.active(winner.lease))
            assert(L.Lease.release(winner.lease))
            assert(not L.Input.focused() and not L.Lease.release(winner.lease))
        end
        request(loser)
        step(true,reverse)
        assert(not loser.available)
        result(loser,"CONFLICT")
        step(true)
        assert(loser.available and not loser.pressed and not loser.held)
        step(false)
        assert(not loser.released)
        step(true)
        assert(a.pressed and b.pressed)
        a.action=function(L)
            local t=assert(L.Input.focus())
            assert(L.Task.cancel(t))
            expect("CANCELLED",L.Task.result(t))
        end
        request(b)
        step(false)
        result(b)
        step(false)
        assert(b.focused and not a.available)
        b.r.setGrants({"input.read"})
        step(true)
        assert(a.available and not a.pressed)
        b.r.setGrants(grants)
        request(a)
        step(false)
        result(a,"NOT_READY")
        step(true,false,false)
        assert(not a.available and not b.available)
        step(false)
        request(b)
        step(false)
        result(b)
        step(false)
        assert(b.r.suspend())
        assert(not owners["input.focus"])
        assert(b.r.resume())
        step(true)
        assert(not b.focused and not a.pressed and not b.pressed)
        request(b)
        step(false)
        assert(b.r.stop())
        request(a)
        local ok,err=a.r.tick(now+50,{input={buttons={}}})
        assert(ok,err)
        result(a)
        ok,err=a.r.tick(now+100,{input={buttons={}}})
        assert(ok,err)
        assert(a.r.stop() and not owners["input.focus"])
    end

    -- Explicit menu options do not affect old focus requests. A repeated
    -- query reports the same edge without playing the same click twice.
    do
        local active, clicks, task = false, {}, nil
        local function route(mode,capture,sounds)
            if mode==1 then
                assert(capture and sounds)
                active=true
            elseif mode==0 then active=false
            elseif mode==2 then return active
            else
                assert(active)
                clicks[#clicks+1]=mode
            end
            return true
        end
        local r=new(grants,{focusRoute=route})
        assert(r.start(function(L)
            L.Events.onTick(function()
                if not task then
                    expect("INVALID_ARGUMENT",L.Input.focus({capture=1}))
                    expect("INVALID_ARGUMENT",L.Input.focus({unknown=true}))
                    task=assert(L.Input.focus({capture=true,sounds=true}))
                elseif L.Input.focused() then
                    L.Input.repeatPressed("dpadDown")
                    L.Input.repeatPressed("dpadDown")
                    L.Input.pressed("cross")
                    L.Input.pressed("cross")
                end
            end)
        end))
        for i,k in ipairs({"","","dpadDown","","cross"}) do
            assert(r.tick(i*50,{input={buttons={[k]=true}}}))
        end
        assert(#clicks==2 and clicks[1]==3 and clicks[2]==4)
        assert(r.stop() and not active)
    end

    -- A full command queue must return the initial reservation to the next caller.
    local reserved=false
    local function route(mode)
        if mode==1 and not reserved then reserved=true return true end
        if mode==2 then return reserved end
        if mode==0 then reserved=false return true end
        return false
    end
    local r=new(grants,{focusRoute=route})
    local task
    assert(r.start(function(L)
        L.Events.onTick(function(tick)
            if tick.sequence==1 then
                for i=1,r.config.limits.script.commandsPerTick do
                    local t=assert(L.Input.focus())
                    assert(L.Task.cancel(t) and not reserved)
                end
                expect("LIMIT",L.Input.focus())
                assert(not reserved)
            elseif tick.sequence==2 then
                task=assert(L.Input.focus())
                assert(reserved)
            elseif tick.sequence==3 then
                expect("CANCELLED",L.Task.result(task))
                assert(not reserved)
            else
                expect("DENIED",L.Input.focus())
            end
        end)
    end))
    assert(r.tick(0,{}))
    assert(r.tick(50,{}))
    assert(r.tick(100,{inputReset=true}))
    r.setGrants({"input.focus"})
    assert(r.tick(150,{}))
    assert(r.stop())
end
