-- Synthetic pursuit observations. Each maximum is the story baseline, even
-- while a mod has a lower cap. Reads and mutations have separate grants.
return function(new)
    local grants={"player.read","player.wanted"}
    local function expect(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code..", got "..tostring(err and err.code))
    end
    local function read(L,level,maximum)
        local state,err=L.Player.pursuit()
        assert(not err)
        if level==nil then
            assert(state==nil)
            return
        end
        assert(state and state.level==level and state.maximum==maximum)
        assert(state.active==nil and state.searching==nil)
        state.maximum=99
        assert(L.Player.pursuit().maximum==maximum)
    end
    local function sample(level,maximum)
        return {id="actor",control=true,health=90,maxHealth=100,mission=false,ordinaryPursuit=true,
                wanted=level or 3,maxWanted=maximum or 4}
    end
    local function instance(owners)
        local r=new(grants,{owners=owners or {}})
        assert(r.config.pursuit)
        local tick,draw
        assert(r.start(function(L)
            assert(L.SDK.supports("Player.limitWanted") and L.SDK.supports("Player.clearPursuit"))
            expect("WRONG_PHASE",L.Player.limitWanted(1))
            L.Events.onTick(function() tick(L) end)
            L.Events.onDraw(function()
                expect("WRONG_PHASE",L.Player.clearPursuit())
                if draw then draw(L) end
            end)
        end))
        local function step(player,onTick,onDraw)
            tick,draw=onTick,onDraw
            local ok,err=r.tick(r.time+20,{player=player})
            assert(ok,err)
            r.draw(r.time,1920,1080)
            for _,e in ipairs(r.events) do
                if e.kind=="fault" or e.kind=="cleanupError" then error(e.data.message or e.kind) end
            end
            assert(r.state=="running")
        end
        return r,step
    end
    local function denied(code)
        return function(L)
            expect(code,L.Player.limitWanted(0))
            expect(code,L.Player.clearPursuit())
        end
    end

    local r,step=instance()
    step(nil,denied("NOT_READY"))
    local noMission=sample()
    noMission.mission=nil
    step(noMission,denied("NOT_READY"),function(L) read(L,3,4) end)
    local mission=sample()
    mission.mission=true
    step(mission,denied("DENIED"),function(L) read(L,3,4) end)
    local protected,unknown,replaced=sample(),sample(),sample()
    protected.ordinaryPursuit=false
    unknown.ordinaryPursuit=nil
    replaced.limitRevision=2
    step(protected,denied("DENIED"))
    step(unknown,denied("NOT_READY"))
    for _,bad in ipairs({-1,7,0.5,math.huge}) do
        step(sample(bad,5),denied("NOT_READY"),function(L) read(L) end)
        step(sample(1,bad),denied("NOT_READY"),function(L) read(L) end)
    end

    local pending,second,clear,lease
    step(sample(),function(L)
        for _,n in ipairs({-1,0.1,5,7}) do expect("INVALID_ARGUMENT",L.Player.limitWanted(n)) end
        pending=assert(L.Player.limitWanted(0))
        second=assert(L.Player.limitWanted(2))
        expect("NOT_READY",L.Task.result(pending))
        read(L,3,4)
    end)
    step(sample(),function(L)
        lease=assert(L.Task.result(pending))
        expect("CONFLICT",L.Task.result(second))
        assert(L.Lease.active(lease))
        expect("CONFLICT",L.Player.limitWanted(0))
        expect("CONFLICT",L.Player.limitWanted(1))
        read(L,3,0)
    end,function(L) read(L,3,0) end)
    -- Existing stars may fall, but cannot rise through the cap.
    step(sample(2),function(L) read(L,2,0) end)
    step(sample(4),function(L)
        read(L,2,0)
        clear=assert(L.Player.clearPursuit())
        read(L,2,0)
    end)
    step(sample(4),function(L)
        assert(L.Task.result(clear)==true and L.Lease.active(lease))
        read(L,0,0)
    end,function(L) read(L,0,0) end)
    step(sample(4),function(L)
        assert(L.Lease.release(lease) and not L.Lease.release(lease))
        -- The current tick and its draw share a stable snapshot.
        read(L,0,0)
    end,function(L) read(L,0,0) end)
    step(sample(0),function(L) read(L,0,4) end)
    step(sample(6,0),function(L)
        read(L,6,0)
        expect("INVALID_ARGUMENT",L.Player.limitWanted(1))
        pending=assert(L.Player.limitWanted(0))
    end)
    step(sample(6,0),function(L)
        lease=assert(L.Task.result(pending))
        read(L,6,0)
        assert(L.Lease.release(lease))
    end)
    step(sample(0,6),function(L)
        pending=assert(L.Player.limitWanted(6))
        clear=assert(L.Player.clearPursuit())
        assert(L.Task.cancel(clear))
    end)
    step(sample(2,6),function(L)
        expect("CANCELLED",L.Task.result(clear))
        lease=assert(L.Task.result(pending))
        read(L,2,6)
        assert(L.Lease.release(lease))
    end)

    local dead,blocked,missing,changed=sample(),sample(),sample(),sample()
    dead.health,blocked.control,missing.wanted,changed.id=0,false,nil,"other"
    local noMaximum=sample()
    noMaximum.maxWanted=nil
    local function acquire()
        step(sample(),function(L) pending=assert(L.Player.limitWanted(1)) end)
        step(sample(),function(L)
            lease=assert(L.Task.result(pending))
            assert(L.Lease.active(lease))
            read(L,3,1)
        end)
    end
    local firstIncident,secondIncident=sample(),sample()
    firstIncident.pursuitId,secondIncident.pursuitId=1,2
    step(firstIncident,function(L) clear=assert(L.Player.clearPursuit()) end)
    step(secondIncident,function(L)
        expect("CONFLICT",L.Task.result(clear))
        read(L,3,4)
    end)
    -- Check both sides of the commit boundary for every invalidation.
    for _,case in ipairs({
        {mission,"DENIED"},{noMission,"NOT_READY"},{missing,"NOT_READY"},
        {protected,"DENIED"},{unknown,"NOT_READY"},{replaced,"CONFLICT"},
        {nil,"NOT_READY"},{noMaximum,"NOT_READY"},{dead,"NOT_READY"},{blocked,"NOT_READY"},
        {false,"STALE_HANDLE"},{changed,"STALE_HANDLE"},
        {sample(2,5),"CONFLICT"},{sample(2,1),"CONFLICT"}
    }) do
        local player,code=case[1],case[2]
        step(sample(),function(L)
            pending=assert(L.Player.limitWanted(1))
            clear=assert(L.Player.clearPursuit())
        end)
        step(player,function(L)
            expect(code,L.Task.result(pending))
            expect(code,L.Task.result(clear))
        end)
        acquire()
        step(player,function(L)
            assert(L.Lease.active(lease)==false)
            if player and player.wanted~=nil and player.maxWanted~=nil then read(L,player.wanted,player.maxWanted)
            else read(L) end
        end)
        assert(not next(r.config.owners))
    end
    acquire()
    assert(r.suspend() and r.resume() and not next(r.config.owners))
    step(sample(),function(L)
        assert(not L.Lease.active(lease))
        read(L,3,4)
    end)
    acquire()
    step(sample(),function(L) clear=assert(L.Player.clearPursuit()) end)
    r.setGrants({"player.read"})
    assert(not next(r.config.owners))
    step(sample(),function(L)
        expect("DENIED",L.Task.result(clear))
        assert(not L.Lease.active(lease))
        read(L,3,4)
        denied("DENIED")(L)
    end)
    r.setGrants({"player.wanted"})
    step(sample(),function(L)
        expect("DENIED",L.Player.pursuit())
        pending=assert(L.Player.limitWanted(1))
    end)
    step(sample(),function(L) assert(L.Lease.active(assert(L.Task.result(pending)))) end)
    assert(r.stop() and not next(r.config.owners))

    local owners={}
    local first,a=instance(owners)
    local other,b=instance(owners)
    a(sample(),function(L) pending=assert(L.Player.limitWanted(1)) end)
    b(sample(),function(L) second=assert(L.Player.limitWanted(2)) end)
    a(sample(),function(L) lease=assert(L.Task.result(pending)) end)
    b(sample(),function(L)
        expect("CONFLICT",L.Task.result(second))
        expect("NOT_OWNED",L.Lease.release(lease))
    end)
    assert(first.stop() and not next(owners))
    b(sample(),function(L) pending=assert(L.Player.limitWanted(2)) end)
    b(sample(),function(L)
        assert(L.Lease.active(assert(L.Task.result(pending))))
        read(L,3,2)
    end)
    assert(other.stop() and not next(owners))
end
