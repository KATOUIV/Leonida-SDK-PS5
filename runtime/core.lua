-- Leonida contract runtime. Portable Lua 5.4 / Luau. Hosts provide isolation and clocks.
-- A restricted host can remove protected calls and catch faults at its VM boundary.
-- Such a host must discard the whole generation on error, including external resources.
local protected = pcall or function(fn,...) return true,fn(...) end
local function hasMeta(v) return getmetatable and getmetatable(v)~=nil end
local function set(values)
    local result = {}
    for _,v in ipairs(values or {}) do result[v] = true end
    return result
end
local function sortedKeys(t)
    local list = {}
    for k in pairs(t) do list[#list+1] = k end
    table.sort(list)
    return list
end
local function finite(v)
    return type(v)=="number" and v==v and math.abs(v)<math.huge
end
local function text(v)
    if type(v)~="string" or utf8.len(v)==nil then return false end
    for i=1,#v do if string.byte(v,i)==0 then return false end end
    return true
end
local function dense(t)
    local i=0
    for k in pairs(t) do
        if type(k)~="number" or k<1 or k%1~=0 then return false end
        i=i+1
    end
    return i==#t
end
local function jsonStringBytes(s)
    local _,slashes = s:gsub('["\\\b\f\n\r\t]',"")
    local _,other = s:gsub('[%z\1-\7\11\14-\31]',"")
    return #s+2+slashes+5*other
end
local function sizeOf(v,depth,seen,handles,limit,stringBytes)
    if type(v)=="boolean" then return v and 4 or 5 end
    if finite(v) then return #tostring(v) end
    if type(v)=="string" then
        if stringBytes then
            if not utf8.len(v) then return nil end
            return stringBytes(v)
        end
        if text(v) then return jsonStringBytes(v) end
        return nil
    end
    if type(v)~="table" or depth<1 or seen[v] or handles[v] or hasMeta(v) then return nil end
    local bytes,list,first=2,dense(v),true
    seen[v]=true
    for k,x in pairs(v) do
        if not list then
            if type(k)~="string" then return nil end
            local keySize=sizeOf(k,0,seen,handles,limit,stringBytes)
            if not keySize then return nil end
            bytes=bytes+keySize+1
        end
        local n=sizeOf(x,depth-1,seen,handles,limit,stringBytes)
        if not n then return nil end
        bytes=bytes+n+(first and 0 or 1)
        if bytes>limit then return bytes end
        first=false
    end
    seen[v]=nil
    return bytes
end

-- Shared by generations created from this factory. Independent Lua states
-- also need a distinct public catalogGeneration supplied by the host.
local catalogInstance=0
return function(config,installers)
    local limits=config.limits.script
    local R={L={},config=config,phase="start",state="ready",time=0,sequence=0,snapshot={},
             events={},commands={},grants={},finite=finite,supported={}}
    config.owners=config.owners or {}
    config.store=config.store or {}
    config.assets=config.assets or {}
    local registry=config.registry
    local allowed=set(config.manifest and config.manifest.permissions or config.grants)
    local weakHandles=config.weakHandles or (setmetatable and setmetatable({},{__mode="k"}))
    local handles=weakHandles or {}
    local handleMeta={__metatable="opaque"}
    local operation="SDK"
    local hooks={}
    local dispatching=false
    local function inGrants(name)
        for _,k in ipairs(registry[name].permissions) do
            if not R.grants[k] then return false end
        end
        return true
    end
    local function grant(list)
        R.grants={}
        for _,k in ipairs(list or {}) do
            if allowed[k] then R.grants[k]=true end
        end
    end
    grant(config.grants)
    function R.handle(kind,data)
        local token=setmetatable and setmetatable({},handleMeta) or {}
        handles[token]={kind=kind,data=data}
        return token
    end
    function R.get(token,kind)
        local h=handles[token]
        if h and not h.revoked and h.kind==kind then return h.data end
    end
    function R.invalidate(token)
        local h=handles[token]
        if h then h.revoked=true h.data=nil end
        if not weakHandles then handles[token]=nil end
    end
    local function copy(v,seen)
        if type(v)~="table" or handles[v] then return v end
        if seen[v] then return seen[v] end
        local result={}
        seen[v]=result
        for k,x in pairs(v) do result[k]=copy(x,seen) end
        return result
    end
    function R.copy(v) return copy(v,{}) end
    function R.error(code,message,name)
        return {code=code,message=message or code,operation=name or operation,
                retryable=code=="BUSY" or code=="NOT_READY"}
    end
    function R.fail(code,message) return nil,R.error(code,message) end
    function R.emit(kind,data)
        local event={kind=kind,sequence=R.sequence,time=R.time,data=R.copy(data or {})}
        if config.emit then config.emit(event) else R.events[#R.events+1]=event end
    end
    function R.hook(name,fn)
        local list=hooks[name] or {}
        hooks[name]=list
        list[#list+1]=fn
    end
    local function fire(name,...)
        for _,fn in ipairs(hooks[name] or {}) do fn(...) end
    end
    -- Each color, position and rectangle is checked on every draw. Resolve
    -- their scalar fields directly while still rejecting unknown keys below.
    local function channel(v)
        return type(v)=="number" and v>=0 and v<=255 and v%1==0
    end
    local function check(t,v)
        if t=="number" then return finite(v) end
        if t:byte(-1)==63 then
            if v==nil then return true end
            return check(t:sub(1,-2),v)
        end
        if t=="string" then return text(v) end
        if t=="integer" then return finite(v) and v%1==0 and v>=-9007199254740991 and v<=9007199254740991 end
        if t=="boolean" then return type(v)=="boolean" end
        if t=="Json" then
            return sizeOf(v,config.limits.storage.maxDepth,{},handles,config.limits.storage.valueBytes,
                          config.stringBytes)~=nil
        end
        if t=="Task<T>" then t="Task" end
        if t:sub(-2)=="[]" then
            if type(v)~="table" or hasMeta(v) or not dense(v) then return false end
            for i=1,#v do
                local valid,reason=check(t:sub(1,-3),v[i])
                if not valid then return false,reason end
            end
            return true
        end
        local info=config.types[t]
        if not info then return false end
        if info.kind=="callback" then return type(v)=="function" end
        if info.kind=="enum" then
            for _,member in ipairs(info.values) do if v==member then return true end end
            return false
        end
        if info.kind=="handle" then
            if R.get(v,t) then return true end
            if t=="Lease" and type(v)=="table" and rawequal then
                -- Owners are shared between instances of the same host. An
                -- unknown table alone is never evidence of another owner.
                for _,token in pairs(config.owners) do
                    if rawequal(token,v) then return false,"NOT_OWNED" end
                end
            end
            return false,"STALE_HANDLE"
        end
        if info.kind~="record" or type(v)~="table" or hasMeta(v) then return false end
        for k in pairs(v) do if not info.fields[k] then return false end end
        if t=="Rect" then
            return finite(v.x) and finite(v.y) and finite(v.width) and finite(v.height)
                and v.width>=0 and v.height>=0
        end
        if t=="Vec2" then return finite(v.x) and finite(v.y) end
        if t=="Color" then return channel(v.r) and channel(v.g) and channel(v.b) and channel(v.a) end
        if t=="BlipStyle" and v.sprite~=nil then
            local id=v.sprite
            if type(id)~="string" or #id~=9 or id:sub(1,5)~="blip."
                or id<"blip.0001" or id>"blip.1609" then return false end
            for i=6,9 do
                local c=id:byte(i)
                if c<48 or c>57 then return false end
            end
        end
        for field,fieldType in pairs(info.fields) do
            local ok,reason=check(fieldType,v[field])
            if not ok then return false,reason end
        end
        return true
    end
    function R.define(name,fn)
        if config.restricted and not registry[name] then return end
        local meta=assert(registry[name],"undeclared operation "..name)
        local dot=1
        while dot<=#name and name:byte(dot)~=46 do dot=dot+1 end
        assert(dot>1 and dot<#name,"invalid operation name")
        local module,key=name:sub(1,dot-1),name:sub(dot+1)
        local api=R.L[module] or {}
        R.L[module]=api
        assert(not api[key],"duplicate operation "..name)
        local phases=set(meta.phases)
        R.supported[name]=true
        -- Reuse the validator across callbacks. Allocate it once per operation.
        local function apply(...)
            if not dispatching or not phases[R.phase] then return R.fail("WRONG_PHASE") end
            if not inGrants(name) then return R.fail("DENIED") end
            -- Lua expands the final expression into all its returns, including the optional nil error.
            for i=#meta.params+1,select("#",...) do
                if select(i,...)~=nil then return R.fail("INVALID_ARGUMENT","Too many arguments") end
            end
            for i,t in ipairs(meta.params) do
                if name=="Entity.exists" and i==1 then
                    local h=handles[select(1,...)]
                    if h and h.kind=="EntityRef" and h.revoked then return false end
                end
                local valid,reason=check(t,(select(i,...)))
                if not valid then return R.fail(reason or "INVALID_ARGUMENT","Expected "..t.." at argument "..i) end
            end
            return fn(...)
        end
        api[key]=function(...)
            local before=operation
            operation=name
            local value,err=apply(...)
            operation=before
            return value,err
        end
    end

    local activeLeases={}
    local function remove(list,token)
        for i,v in ipairs(list) do
            if v==token then table.remove(list,i) return end
        end
    end
    function R.lease(key,cleanup)
        if config.owners[key] then return R.fail("CONFLICT") end
        if #activeLeases>=limits.leases then return R.fail("LIMIT") end
        local data={key=key,cleanup=cleanup,origin=operation,active=true}
        local token=R.handle("Lease",data)
        config.owners[key]=token
        activeLeases[#activeLeases+1]=token
        return token
    end
    function R.active(token)
        local d=R.get(token,"Lease")
        return d~=nil and d.active and config.owners[d.key]==token
    end
    function R.release(token)
        local d=R.get(token,"Lease")
        if not d or not d.active then return false end
        d.active=false
        remove(activeLeases,token)
        if config.owners[d.key]~=token then return false end
        if d.cleanup then
            local ok=protected(d.cleanup)
            if not ok then
                R.emit("cleanupError",{operation=d.origin})
                return R.fail("INTERNAL","Could not restore a lease")
            end
        end
        config.owners[d.key]=nil
        return true
    end
    -- Only public calls may request an issuer check. Internal cleanup must
    -- always be able to release any owned lease on stop or revocation.
    local function forIssuer(action)
        return function(token,issuer)
            if issuer~=nil then
                local d=R.get(token,"Lease")
                if not d or #issuer>=#d.origin or d.origin:sub(1,#issuer+1)~=issuer.."." then
                    return R.fail("INVALID_ARGUMENT","Lease issued by a different module")
                end
            end
            return action(token)
        end
    end
    R.define("Lease.active",forIssuer(R.active))
    R.define("Lease.release",forIssuer(R.release))

    local pending,terminal={},{}
    local submitted=0
    function R.task(poll,cancel,timeoutMs)
        if #pending>=limits.activeTasks or submitted>=limits.commandsPerTick then return R.fail("LIMIT") end
        local token=R.handle("Task",{origin=operation,poll=poll,cancel=cancel,state="pending",
                             deadline=R.time+(timeoutMs or 10000),sequence=R.sequence})
        pending[#pending+1]=token
        submitted=submitted+1
        R.emit("request",{operation=operation})
        return token
    end
    local function evict(token)
        local task=R.get(token,"Task")
        if not task then return end
        if R.get(task.value,"Lease") then R.release(task.value) end
        if handles[task.value] then fire("evict",task.value) end
        R.invalidate(token)
    end
    local function finish(token,d,value,err)
        if d.state~="pending" then return end
        remove(pending,token)
        if err and d.cancel then
            if not protected(d.cancel) then R.emit("cleanupError",{operation=d.origin}) end
        end
        d.state=not err and "succeeded" or err.code=="CANCELLED" and "cancelled" or "failed"
        d.value,d.err,d.poll,d.cancel=value,err,nil,nil
        terminal[#terminal+1]=token
        R.emit("completion",{operation=d.origin,state=d.state,code=err and err.code})
        if #terminal>limits.terminalTasks then evict(table.remove(terminal,1)) end
    end
    local function cancel(token,code)
        local d=R.get(token,"Task")
        if d and d.state=="pending" then
            finish(token,d,nil,R.error(code or "CANCELLED",nil,d.origin))
            return true
        end
        return false
    end
    R.define("Task.cancel",cancel)
    R.define("Task.status",function(token) return R.get(token,"Task").state end)
    R.define("Task.result",function(token)
        local d=R.get(token,"Task")
        if d.state=="pending" then return R.fail("NOT_READY") end
        remove(terminal,token)
        R.invalidate(token)
        return d.value,d.err
    end)
    local function settle()
        for _,token in ipairs(R.copy(pending)) do
            local d=R.get(token,"Task")
            if d and d.state=="pending" and d.sequence<R.sequence then
                operation=d.origin
                if not inGrants(d.origin) then cancel(token,"DENIED")
                elseif R.time>=d.deadline then cancel(token,"TIMEOUT")
                else
                    local value,err=d.poll()
                    if value~=nil or err then finish(token,d,value,err) end
                end
                operation="SDK"
            end
        end
    end
    local function revoke(all)
        for _,token in ipairs(R.copy(pending)) do
            local d=R.get(token,"Task")
            if all or not inGrants(d.origin) then cancel(token,all and "CANCELLED" or "DENIED") end
        end
        for i=#activeLeases,1,-1 do
            local token=activeLeases[i]
            local d=R.get(token,"Lease")
            if d and (all or not inGrants(d.origin)) then R.release(token) end
        end
        R.commands={}
    end

    local handlers={start={},tick={},draw={},stop={}}
    local registrations,timers,serial,activeMs=0,0,0,0
    local timerList={}
    local evaluating=true
    local function subscribe(kind,fn,delay,period)
        if kind=="start" and not evaluating then return R.fail("CONFLICT") end
        if registrations>=limits.subscriptions or (delay and timers>=limits.timers) then return R.fail("LIMIT") end
        serial=serial+1
        local d={fn=fn,active=true,order=serial,period=period}
        local token=R.handle("Subscription",d)
        registrations=registrations+1
        if delay then
            d.due=activeMs+delay
            timers=timers+1
            timerList[#timerList+1]=token
        else
            local list=handlers[kind]
            list[#list+1]=token
        end
        return token
    end
    local function off(token)
        local d=R.get(token,"Subscription")
        if not d or not d.active then return false end
        d.active=false
        registrations=registrations-1
        if d.due then timers=timers-1 remove(timerList,token) end
        return true
    end
    R.define("Events.off",off)
    for name,kind in pairs({onStart="start",onTick="tick",onDraw="draw",onStop="stop"}) do
        R.define("Events."..name,function(fn) return subscribe(kind,fn) end)
    end
    R.define("Timer.now",function() return R.time end)
    R.define("Timer.after",function(ms,fn)
        if ms<0 or ms>86400000 then return R.fail("INVALID_ARGUMENT") end
        return subscribe("timer",fn,ms)
    end)
    R.define("Timer.every",function(ms,fn)
        if ms<1 or ms>86400000 then return R.fail("INVALID_ARGUMENT") end
        return subscribe("timer",fn,ms,ms)
    end)
    local function due(tick)
        local queue=R.copy(timerList)
        table.sort(queue,function(a,b)
            local x,y=R.get(a,"Subscription"),R.get(b,"Subscription")
            if x.due==y.due then return x.order<y.order end
            return x.due<y.due
        end)
        for _,token in ipairs(queue) do
            local d=R.get(token,"Subscription")
            if d.active and d.due<=activeMs then
                if d.period then d.due=d.due+(math.floor((activeMs-d.due)/d.period)+1)*d.period
                else off(token) end
                d.fn(R.copy(tick))
            end
        end
    end
    R.define("SDK.version",function() return config.version or "0.1.0" end)
    R.define("SDK.language",function() return config.language end)
    R.define("SDK.modId",function() return config.id end)
    R.define("SDK.has",function(cap) return R.grants[cap]==true end)
    R.define("SDK.supports",function(name) return R.supported[name]==true end)
    local logTimes={}
    for _,kind in ipairs({"log","warn"}) do
        R.define("Debug."..kind,function(message)
            while logTimes[1] and logTimes[1]<=R.time-1000 do table.remove(logTimes,1) end
            if #message>limits.logBytes or #logTimes>=limits.logsPerSecond then return R.fail("LIMIT") end
            logTimes[#logTimes+1]=R.time
            R.emit(kind,{message=message})
        end)
    end
    R.define("Math.vec2",function(x,y) return {x=x,y=y} end)
    R.define("Math.vec3",function(x,y,z) return {x=x,y=y,z=z} end)
    R.define("Math.rect",function(x,y,w,h)
        if w<0 or h<0 then return R.fail("INVALID_ARGUMENT") end
        return {x=x,y=y,width=w,height=h}
    end)
    R.define("Math.clamp",function(v,lo,hi)
        if lo>hi then return R.fail("INVALID_ARGUMENT") end
        return math.max(lo,math.min(hi,v))
    end)
    local function number(n)
        if finite(n) then return n end
        return R.fail("INVALID_ARGUMENT","Non-finite result")
    end
    R.define("Math.lerp",function(a,b,t) return number(a+(b-a)*t) end)
    local function dot(a,b) return a.x*b.x+a.y*b.y+a.z*b.z end
    R.define("Math.dot",function(a,b) return number(dot(a,b)) end)
    R.define("Math.distance",function(a,b)
        return number(math.sqrt((a.x-b.x)^2+(a.y-b.y)^2+(a.z-b.z)^2))
    end)
    R.define("Math.normalize",function(v)
        local length=math.sqrt(dot(v,v))
        if length==0 or not finite(length) then return R.fail("INVALID_ARGUMENT") end
        return {x=v.x/length,y=v.y/length,z=v.z/length}
    end)
    catalogInstance=catalogInstance+1
    local generation=config.catalogGeneration or 0
    assert(finite(generation) and generation>=0 and generation%1==0 and generation<=9007199254740991,
           "invalid catalog generation")
    local scope=string.format("page:%.0f:%.0f:",generation,catalogInstance)
    local cursors,cursorSerial={},0
    -- Installers can add entries before start. Freeze each kind on first use,
    -- retaining only the fields of AssetInfo, including a private copy of tags.
    local directory={}
    local function assets(kind)
        if directory[kind] then return directory[kind] end
        local group={ids={},byId={}}
        for _,asset in ipairs(config.catalog or {}) do
            if type(asset)=="table" and asset.kind==kind and text(asset.id) and #asset.id>0
                and text(asset.label) and not group.byId[asset.id] and check("string[]",asset.tags) then
                local tags={}
                for i,tag in ipairs(asset.tags) do tags[i]=tag end
                group.byId[asset.id]={kind=kind,id=asset.id,label=asset.label,tags=tags}
                group.ids[#group.ids+1]=asset.id
            end
        end
        table.sort(group.ids)
        directory[kind]=group
        return group
    end
    R.define("Catalog.find",function(kind,id)
        return R.copy(assets(kind).byId[id])
    end)
    R.define("Catalog.browse",function(kind,prefix,cursor)
        prefix=prefix or ""
        if #prefix>64 then return R.fail("INVALID_ARGUMENT") end
        local index=1
        if cursor then
            local d=cursors[cursor]
            if not d or d.kind~=kind or d.prefix~=prefix then return R.fail("STALE_HANDLE") end
            index=d.index
        end
        local group,page=assets(kind),{items={}}
        for i=index,#group.ids do
            local id=group.ids[i]
            if id:sub(1,#prefix)==prefix then
                if #page.items==32 then
                    cursorSerial=cursorSerial+1
                    page.nextCursor=scope..cursorSerial
                    cursors[page.nextCursor]={kind=kind,prefix=prefix,index=i}
                    if cursorSerial>128 then cursors[scope..(cursorSerial-128)]=nil end
                    break
                end
                page.items[#page.items+1]=R.copy(group.byId[id])
            end
        end
        return page
    end)
    -- The allowlist is scoped to the selected registry. Discovery never changes grants.
    local published={}
    for alias,info in pairs(config.aliases or {}) do
        local entry=type(info)=="table" and registry[info.operation]
        if text(alias) and #alias>0 and entry and info.name==alias
            and text(info.operation) and text(info.since) and #info.since>0
            and #entry.permissions<=1 and entry.permissions[1]==info.capability then
            published[alias]={name=alias,operation=info.operation,since=info.since,capability=info.capability}
        end
    end
    R.define("Native.describe",function(name) return R.copy(published[name]) end)
    R.define("Native.aliases",function(name)
        local result={}
        for alias,info in pairs(published) do
            if info.operation==name then result[#result+1]=alias end
        end
        table.sort(result)
        return result
    end)

    local storage=config.limits.storage
    local writes={}
    local function keyValid(key)
        if #key==0 or #key>storage.keyBytes then return false end
        for i=1,#key do
            local c=key:byte(i)
            if not ((c>=65 and c<=90) or (c>=97 and c<=122) or (c>=48 and c<=57)
                    or c==45 or c==46 or c==95) then return false end
        end
        return true
    end
    local persist,codec=config.persistence,config.codec
    local lastCommit
    R.define("Storage.keys",function()
        if not persist then return sortedKeys(config.store) end
        local keys,err=persist("keys")
        if err then return R.fail(err) end
        return keys
    end)
    R.define("Storage.get",function(key)
        if not keyValid(key) then return R.fail("INVALID_ARGUMENT") end
        if persist then
            local blob,err=persist("get",key)
            if err then return R.fail(err) end
            if blob==nil then return nil end
            local value=codec.decode(blob,config.stringBytes)
            if value==nil then return R.fail("IO") end
            return value
        end
        return R.copy(config.store[key])
    end)
    local function write(key,value)
        if not keyValid(key) then return R.fail("INVALID_ARGUMENT") end
        if writes[key] then return R.fail("BUSY") end
        local function bytes(x) return sizeOf(x,storage.maxDepth,{},handles,storage.valueBytes,config.stringBytes) end
        local blob,size
        if value~=nil then
            if codec then
                blob,size=codec.encode(value,config.stringBytes)
                if not blob or #blob>131072 then return R.fail("LIMIT") end
            else
                size=bytes(value)
            end
            if not size then return R.fail("INVALID_ARGUMENT") end
            if size>storage.valueBytes then return R.fail("LIMIT") end
            -- The encoded snapshot is immutable, even when the caller edits its table.
            if persist then value=nil else value=R.copy(value) end
        end
        local function clear() writes[key]=nil end
        local token,err=R.task(function()
            -- Bound snapshot replacements. Other keys stay queued in request
            -- order and can be cancelled or revoked before their turn.
            if codec then
                if lastCommit==R.sequence then return nil end
                lastCommit=R.sequence
            end
            if persist then
                local result,reason=persist("commit",key,blob,size)
                if reason then return R.fail(reason) end
                clear()
                return result
            end
            local existed=config.store[key]~=nil
            local total,count,encoded=2,0,0
            for k,v in pairs(config.store) do
                if k~=key then
                    local cost
                    if codec then
                        local stored,n=codec.encode(v)
                        if not stored then return R.fail("IO") end
                        cost=n
                        encoded=encoded+#stored
                    else
                        cost=bytes(v)
                    end
                    total=total+jsonStringBytes(k)+1+cost+(count>0 and 1 or 0)
                    count=count+1
                end
            end
            if value~=nil then
                total=total+jsonStringBytes(key)+1+size+(count>0 and 1 or 0)
                count=count+1
                encoded=encoded+(blob and #blob or 0)
            end
            if codec and (count>1024 or encoded>2097152) then return R.fail("LIMIT") end
            if total>storage.totalBytes then return R.fail("LIMIT") end
            if config.commit and not config.commit(key,R.copy(value)) then return R.fail("IO") end
            config.store[key]=value
            clear()
            return value~=nil or existed
        end,clear)
        if token then writes[key]=true end
        return token,err
    end
    R.define("Storage.set",write)
    R.define("Storage.remove",write)

    local lastTick,lastFrame
    local function time(t)
        assert(finite(t) and t>=R.time,"non-monotonic clock")
        R.time=t
    end
    local function dispatch(phase,fn)
        assert(not dispatching,"nested dispatch")
        dispatching=true
        R.phase=phase
        local ok,cause=protected(fn)
        dispatching=false
        if not ok then
            R.emit("fault",{phase=phase,message=tostring(cause):sub(1,512)})
            R.state="faulted"
            R.stop("fault")
            return nil,tostring(cause)
        end
        return true
    end
    local function callbacks(kind,payload)
        for _,token in ipairs(handlers[kind]) do
            local d=R.get(token,"Subscription")
            if d and d.active then
                if kind=="draw" then fire("drawHandler",payload) end
                if payload==nil then d.fn() else d.fn(R.copy(payload)) end
            end
        end
    end
    function R.start(entry,now)
        assert(R.state=="ready","start requires a fresh runtime")
        time(now or 0)
        R.state="starting"
        local success,err=dispatch("start",function()
            fire("start")
            entry(R.L)
            evaluating=false
            callbacks("start")
        end)
        if success then R.state="running" R.emit("started",{id=config.id}) end
        return success,err
    end
    function R.tick(now,snapshot)
        time(now)
        if R.state~="running" then return false end
        local delta=lastTick and now-lastTick or 0
        activeMs=activeMs+delta
        lastTick=now
        R.snapshot=config.ownedSnapshot and (snapshot or {}) or R.copy(snapshot or {})
        R.sequence=R.sequence+1
        submitted=0
        local info={time=now,delta=delta/1000,sequence=R.sequence}
        return dispatch("tick",function()
            fire("beforeTick",info)
            settle()
            fire("tick",info)
            due(info)
            callbacks("tick",info)
        end)
    end
    function R.draw(now,width,height)
        time(now)
        R.commands={}
        if R.state~="running" then return R.commands end
        width,height=width or 1920,height or 1080
        assert(finite(width) and finite(height) and width>0 and height>0,"invalid viewport")
        local frame={time=now,delta=lastFrame and (now-lastFrame)/1000 or 0,
                     width=math.floor(width*1080/height+0.5),height=1080}
        lastFrame=now
        dispatch("draw",function()
            fire("beforeDraw",frame)
            callbacks("draw",frame)
            fire("afterDraw",frame)
        end)
        return R.commands
    end
    function R.suspend()
        if R.state~="running" then return false end
        R.state="suspended"
        revoke(true)
        R.snapshot={}
        fire("suspend")
        R.emit("suspended")
        return true
    end
    function R.resume()
        if R.state~="suspended" then return false end
        R.state="running"
        lastTick,lastFrame=nil,nil
        fire("resume")
        R.emit("resumed")
        return true
    end
    function R.setGrants(list)
        grant(list)
        revoke(false)
        fire("grants")
        R.emit("grants",{permissions=sortedKeys(R.grants)})
    end
    function R.stop(reason)
        if R.state=="stopped" or R.state=="stopping" then return false end
        reason=reason or "stopped"
        R.state="stopping"
        R.phase="stop"
        dispatching=true
        for i=#handlers.stop,1,-1 do
            local d=R.get(handlers.stop[i],"Subscription")
            if d and d.active and not protected(d.fn,reason) then R.emit("cleanupError",{phase="stop"}) end
        end
        dispatching=false
        revoke(true)
        for _,token in ipairs(terminal) do evict(token) end
        fire("stop",reason)
        for token in pairs(handles) do R.invalidate(token) end
        R.snapshot={}
        R.state="stopped"
        R.emit("stopped",{reason=reason})
        return true
    end
    for _,install in ipairs(installers or {}) do install(R) end
    return R
end
