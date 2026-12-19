-- Synthetic Notices v1. Observe private display state independently of layout.
return function(new)
    local grants={"hud.notify","graphics.draw"}
    local function expect(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code..", got "..tostring(err and err.code))
    end
    local function client(config,permissions)
        local r=new(permissions or grants,config)
        local action
        assert(r.start(function(L)
            for _,name in ipairs({"notify","prompt","updatePrompt"}) do
                assert(L.SDK.supports("HUD."..name))
                expect("WRONG_PHASE",L.HUD[name]())
            end
            assert(not L.SDK.supports("HUD.hide") and L.SDK.supports("World.advance"))
            L.Events.onTick(function() if action then action(L) end end)
            L.Events.onDraw(function() expect("WRONG_PHASE",L.HUD.notify("draw")) end)
        end))
        local function step(now,fn)
            action=fn
            local ok,err=r.tick(now,{ped=1,health=90})
            assert(ok,err)
        end
        local function visible(message,hint)
            local notice,prompt=r.noticeSnapshot(r.time)
            assert((notice and notice.message)==message,"Unexpected notice")
            assert((prompt and prompt.message)==hint,"Unexpected prompt")
            return notice
        end
        return r,step,visible
    end
    local function cancel(L,task)
        assert(task and L.Task.status(task)=="pending")
        expect("NOT_READY",L.Task.result(task))
        assert(L.Task.cancel(task))
        expect("CANCELLED",L.Task.result(task))
    end

    -- Different parameter combinations, delayed first presentation, an
    -- expired head and a long gap must preserve FIFO order on either adapter.
    for _,simulated in ipairs({true,false}) do
        local r,step,visible=client({simulated=simulated,story={advanceClock=true,
            submit=function() error("Unexpected external action") end,poll=function() end,cancel=function() end}})
        local tasks={}
        local full=string.rep("🌐",160)
        local hint=string.rep("é",96)
        step(0,function(L)
            for _,bad in ipairs({"","  "," \u{a0}\u{2003}\u{3000}","\u{200b}","x\n","x\t","x\0",
                "x\127","x\u{85}","~","a<b",">","x\u{202e}","\192\175","\255"}) do
                expect("INVALID_ARGUMENT",L.HUD.notify(bad))
                expect("INVALID_ARGUMENT",L.HUD.prompt(bad))
            end
            expect("INVALID_ARGUMENT",L.HUD.notify(full.."!"))
            expect("INVALID_ARGUMENT",L.HUD.prompt(hint.."!"))
            expect("INVALID_ARGUMENT",L.HUD.notify("Test","unknown"))
            for _,ms in ipairs({999,8001,3000.5}) do
                expect("INVALID_ARGUMENT",L.HUD.notify("Test",nil,ms))
            end
            cancel(L,L.HUD.notify("Cancelled"))
            cancel(L,L.HUD.prompt("Cancelled"))
            tasks[1]=assert(L.HUD.notify("First"))
            tasks[2]=assert(L.HUD.notify(full,"success",1000))
            tasks[3]=assert(L.HUD.notify("Last","warning",8000))
            tasks[4]=assert(L.HUD.prompt(hint))
            expect("CONFLICT",L.HUD.prompt("Duplicate"))
            expect("LIMIT",L.HUD.notify("Fourth"))
            for _,task in ipairs(tasks) do expect("NOT_READY",L.Task.result(task)) end
        end)
        visible()
        r.draw(0,1920,1080)
        assert(r.state=="running")
        local lease
        step(10,function(L)
            for i=1,3 do assert(L.Task.result(tasks[i])==true) end
            lease=assert(L.Task.result(tasks[4]))
            assert(L.Lease.active(lease))
            expect("CONFLICT",L.HUD.prompt("Duplicate"))
            expect("INVALID_ARGUMENT",L.HUD.updatePrompt(lease,hint.."!"))
            expect("INVALID_ARGUMENT",L.HUD.updatePrompt(lease,"  "))
        end)
        step(10009,function(L) expect("LIMIT",L.HUD.notify("Too soon")) end)
        step(10010,function(L) expect("BUSY",L.HUD.notify("Still full")) end)
        local first=visible("First",hint)
        assert(first.tone=="info" and first.durationMs==3000 and first.startedAt==10010 and first.expiresAt==13010)
        step(13009)
        visible("First",hint)
        step(13010)
        assert(visible(full,hint).tone=="success")
        step(50000)
        local last=visible("Last",hint)
        assert(last.tone=="warning" and last.expiresAt==58000)
        step(57999)
        visible("Last",hint)
        step(58000,function(L) assert(L.Lease.release(lease)) end)
        visible()
        assert(r.stop() and not next(r.config.owners))
    end

    -- A pending update cannot migrate to a new prompt. Ownership is local
    -- even when the host uses a common table to arbitrate gameplay leases.
    local owners={}
    local a,step,show=client({owners=owners})
    local b,other,peek=client({owners=owners})
    local task,lease,foreign,late
    step(0,function(L) task=assert(L.HUD.prompt("A")) end)
    other(0,function(L) foreign=assert(L.HUD.prompt("B")) end)
    other(1,function(L) foreign=assert(L.Task.result(foreign)) end)
    step(1,function(L)
        lease=assert(L.Task.result(task))
        expect("NOT_OWNED",L.HUD.updatePrompt(foreign,"Foreign"))
        expect("STALE_HANDLE",L.HUD.updatePrompt({},"Fake"))
        late=assert(L.HUD.updatePrompt(lease,"Too late"))
        assert(L.Lease.release(lease))
        expect("STALE_HANDLE",L.HUD.updatePrompt(lease,"Released"))
        task=assert(L.HUD.prompt("New"))
    end)
    show()
    peek(nil,"B")
    local updates={}
    step(2,function(L)
        expect("STALE_HANDLE",L.Task.result(late))
        lease=assert(L.Task.result(task))
        cancel(L,L.HUD.updatePrompt(lease,"Cancelled"))
        for i=1,4 do updates[i]=assert(L.HUD.updatePrompt(lease,"Edit "..i)) end
        expect("LIMIT",L.HUD.updatePrompt(lease,"Fifth"))
    end)
    show(nil,"New")
    step(3,function(L)
        for _,update in ipairs(updates) do assert(L.Task.result(update)==true) end
        for i=1,3 do assert(L.HUD.notify("Queued "..i)) end
    end)
    show(nil,"Edit 4")
    step(4)
    show("Queued 1","Edit 4")
    assert(a.suspend())
    show()
    peek(nil,"B")
    assert(a.resume())
    step(5,function(L)
        assert(not L.Lease.active(lease))
        task=assert(L.HUD.prompt("After resume"))
        expect("LIMIT",L.HUD.notify("No reset"))
    end)
    step(1002,function(L)
        lease=assert(L.Task.result(task))
        expect("LIMIT",L.HUD.updatePrompt(lease,"Too soon"))
    end)
    step(1003,function(L) assert(L.HUD.updatePrompt(lease,"Ready")) end)
    step(10003,function(L) expect("LIMIT",L.HUD.notify("Too soon")) end)
    show(nil,"Ready")
    step(10004,function(L) assert(L.HUD.notify("Ready")) end)
    step(10005)
    show("Ready","Ready")
    assert(a.stop())
    show()
    peek(nil,"B")
    assert(b.stop() and not next(owners))

    for _,remaining in ipairs({"graphics.draw","hud.notify"}) do
        local r,run,check=client()
        local t,p,u
        run(0,function(L)
            t=assert(L.HUD.prompt("Prompt"))
            assert(L.HUD.notify("Showing"))
        end)
        run(1,function(L)
            p=assert(L.Task.result(t))
            u=assert(L.HUD.updatePrompt(p,"Invisible"))
            t=assert(L.HUD.notify("Invisible"))
        end)
        check("Showing","Prompt")
        r.setGrants({remaining})
        check()
        run(2,function(L)
            expect("DENIED",L.Task.result(t))
            expect("DENIED",L.Task.result(u))
            expect("DENIED",L.HUD.notify("No"))
            expect("DENIED",L.HUD.prompt("No"))
            assert(not L.Lease.active(p))
        end)
        r.setGrants(grants)
        run(3,function(L)
            assert(L.HUD.notify("First"))
            assert(L.HUD.notify("Second"))
            expect("LIMIT",L.HUD.notify("No reset"))
        end)
        assert(r.suspend() and r.resume())
        run(4)
        check()
        assert(r.stop() and not next(r.config.owners))
    end

    -- Reduce private limits for deterministic allocation failures and eviction.
    local limits=a.copy(a.config.limits)
    limits.script.activeTasks=1
    limits.script.terminalTasks=1
    local r,run,check=client({limits=limits})
    run(0,function(L)
        task=assert(L.HUD.notify("Timeout"))
        expect("LIMIT",L.HUD.prompt("Rejected"))
    end)
    run(10000,function(L)
        expect("TIMEOUT",L.Task.result(task))
        task=assert(L.HUD.prompt("Unread"))
        expect("LIMIT",L.HUD.notify("Rejected"))
    end)
    run(10001,function(L) assert(L.HUD.notify("Only")) end)
    check(nil,"Unread")
    run(10002,function(L)
        expect("STALE_HANDLE",L.Task.result(task))
        task=assert(L.HUD.prompt("Free again"))
    end)
    check("Only")
    run(10003,function(L) assert(L.Lease.active(L.Task.result(task))) end)
    check("Only","Free again")
    assert(r.stop() and not next(r.config.owners))
    check()

    -- A valid, active lease for something else cannot be used as a prompt.
    -- If the lease pool fills between request and commit, release the claim.
    limits=a.copy(a.config.limits)
    limits.script.leases=1
    local limited,tick,screen=client({limits=limits},{"hud.notify","graphics.draw","input.read","input.focus"})
    local focus
    tick(0,function(L)
        focus=assert(L.Input.focus())
        task=assert(L.HUD.prompt("No room"))
    end)
    tick(1,function(L)
        focus=assert(L.Task.result(focus))
        expect("LIMIT",L.Task.result(task))
        expect("NOT_OWNED",L.HUD.updatePrompt(focus,"Wrong lease"))
        assert(L.Lease.release(focus))
        task=assert(L.HUD.prompt("Retry"))
    end)
    screen()
    tick(2,function(L)
        assert(L.Lease.active(L.Task.result(task)))
        task=assert(L.HUD.notify("Revoked"))
    end)
    screen(nil,"Retry")
    limited.setGrants({"hud.notify"})
    limited.setGrants(grants)
    tick(3,function(L) expect("DENIED",L.Task.result(task)) end)
    screen()
    assert(limited.stop() and not next(limited.config.owners))
end
