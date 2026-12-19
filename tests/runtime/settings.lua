-- Settings profile exercises the same task and grant boundaries as the host.
return function(new)
    local both={"storage.read","storage.write"}
    local function expect(code,value,err)
        assert(value==nil and err and err.code==code,code)
    end
    local a,b,c
    local store={persisted=false}
    local r=new(both,{store=store})
    assert(r.start(function(L)
        L.Events.onStart(function()
            assert(L.Storage.get("persisted")==false)
            expect("WRONG_PHASE",L.Storage.remove("persisted"))
        end)
        L.Events.onTick(function(t)
            if t.sequence==1 then
                local value={color={12,34,56},title="©®©®"}
                a=assert(L.Storage.set("prefs",value))
                value.color[1]=0
                b=assert(L.Storage.set("other",false))
                c=assert(L.Storage.remove("persisted"))
                expect("BUSY",L.Storage.set("other",true))
                expect("INVALID_ARGUMENT",L.Storage.set("bad",a))
                expect("INVALID_ARGUMENT",L.Storage.set("bad",string.char(0)))
                expect("INVALID_ARGUMENT",L.Storage.get("../x"))
                expect("LIMIT",L.Storage.set("large",string.rep('"',32768)))
                assert(L.Storage.get("prefs")==nil)
            elseif t.sequence==2 then
                assert(L.Task.result(a))
                assert(L.Task.status(b)=="pending" and L.Task.status(c)=="pending")
                local value=L.Storage.get("prefs")
                assert(value.color[1]==12 and value.title=="©®©®")
                value.title="edit"
                assert(L.Storage.get("prefs").title=="©®©®")
                assert(L.Task.cancel(b))
            elseif t.sequence==3 then
                expect("CANCELLED",L.Task.result(b))
                expect("DENIED",L.Task.result(c))
                assert(L.Storage.get("persisted")==false)
                expect("DENIED",L.Storage.remove("prefs"))
                assert(table.concat(L.Storage.keys(),",")=="persisted,prefs")
            elseif t.sequence==4 then
                expect("DENIED",L.Storage.get("prefs"))
                expect("DENIED",L.Storage.keys())
                assert(L.Storage.set("lost",1))
            end
        end)
    end))
    assert(r.tick(0,{}) and r.tick(10,{}))
    r.setGrants({"storage.read"})
    assert(r.tick(20,{}))
    r.setGrants({"storage.write"})
    assert(r.tick(30,{}))
    assert(r.stop())
    assert(store.prefs.title=="©®©®" and store.lost==nil and store.other==nil)

    -- A failed host commit keeps the old value and frees the key for a retry.
    local failed=true
    local function persist(op,key,blob,size)
        if op=="keys" then return {"x"} end
        if key=="corrupt" then return "invalid" end
        assert(key=="x")
        if op=="get" then return failed and "f" or "1:y" end
        assert(op=="commit" and blob=="1:y" and size==3)
        if failed then return nil,"IO" end
        return true
    end
    local s=new(both,{persistence=persist})
    assert(s.start(function(L)
        L.Events.onTick(function(t)
            if t.sequence==1 then
                expect("IO",L.Storage.get("corrupt"))
                assert(L.Storage.keys()[1]=="x")
                a=assert(L.Storage.set("x","y"))
            elseif t.sequence==2 then
                expect("IO",L.Task.result(a))
                assert(L.Storage.get("x")==false)
                failed=false
                a=assert(L.Storage.set("x","y"))
            else
                assert(L.Task.result(a) and L.Storage.get("x")=="y")
            end
        end)
    end))
    assert(s.tick(0,{}) and s.tick(1,{}) and s.tick(2,{}))
    assert(s.stop())

    local many={}
    for i=1,1024 do many["key"..i]=false end
    local full=new(both,{store=many})
    assert(full.start(function(L)
        L.Events.onTick(function(t)
            if t.sequence==1 then
                a=assert(L.Storage.set("extra",false))
            elseif t.sequence==2 then
                expect("LIMIT",L.Task.result(a))
                b=assert(L.Storage.set("key1",true))
            else
                assert(L.Task.result(b) and L.Storage.get("key1")==true)
            end
        end)
    end))
    assert(full.tick(0,{}) and full.tick(1,{}) and full.tick(2,{}))
    assert(full.stop() and many.extra==nil)
end
