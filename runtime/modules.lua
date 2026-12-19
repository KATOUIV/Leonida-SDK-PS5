-- One startup-only cache per package generation. No filesystem access.
return function(R,factories)
    local cache,loading={},{}
    local function run(path)
        if cache[path]~=nil then return cache[path] end
        assert(not loading[path],"circular import: "..path)
        local fn=assert(factories[path],"unknown local module: "..path)
        loading[path]=true
        local result=fn(function(name)
            assert(R.phase=="start","imports are restricted to startup")
            if name=="@leonida/sdk" then return R.L end
            assert(type(name)=="string" and name:sub(1,2)=="./","expected a relative module")
            assert(#name<=512,"invalid module path")
            local file=name:sub(3)
            -- Validate components without Lua patterns. Resolve against the importing file.
            local first=true
            for i=1,#file do
                local c=file:byte(i)
                if c==47 then
                    assert(not first and file:byte(i-1)~=46,"invalid module path")
                    first=true
                else
                    assert(c==45 or c==95 or (c==46 and not first) or (c>=48 and c<=57)
                        or (c>=65 and c<=90) or (c>=97 and c<=122),"invalid module path")
                    first=false
                end
            end
            assert(not first and file:byte(-1)~=46,"invalid module path")
            local slash=#path
            while slash>0 and path:byte(slash)~=47 do slash=slash-1 end
            local dest=path:sub(1,slash)..file.."."..R.config.language
            assert(dest:sub(1,8)=="scripts/","modules must be in scripts/")
            return run(dest)
        end)
        loading[path]=nil
        if path~=R.config.manifest.entry then assert(result~=nil,"module must return a value: "..path) end
        cache[path]=result
        return result
    end
    return function() run(R.config.manifest.entry) end
end
