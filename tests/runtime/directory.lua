-- Synthetic public metadata only. Both languages run the same probe.
return function(new)
    local prefix="test.fleet."
    local function id(i)
        return prefix..(i<=32 and "a" or "b")..string.format("%02d",i)
    end
    local function asset(i)
        return {kind="vehicle",id=id(i),label="Vehicle "..i,tags={"sample","fleet"},extra="host-only"}
    end
    local function alias(name)
        return {name=name,operation="Player.vehicle",capability="player.read",since="0.1.0",extra="host-only"}
    end
    local function instance(generation)
        local catalog={}
        for i=40,1,-1 do catalog[#catalog+1]=asset(i) end
        local aliases={TestZulu=alias("TestZulu"),TestAlpha=alias("TestAlpha"),
            Unpublished={name="Unpublished",operation="Missing.operation",since="0.1.0"},
            WrongGrant={name="WrongGrant",operation="Player.vehicle",capability="world.read",since="0.1.0"},
            MissingGrant={name="MissingGrant",operation="Player.vehicle",since="0.1.0"},
            Mismatch=alias("DifferentName")}
        return new({},{catalogGeneration=generation,catalog=catalog,aliases=aliases})
    end
    local function expect(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code)
    end
    local function missing(value,err)
        assert(value==nil and err==nil)
    end

    local first=instance(41)
    local cursor
    assert(first.start(function(L)
        local page=assert(L.Catalog.browse("vehicle",prefix))
        assert(#page.items==32 and type(page.nextCursor)=="string")
        for i,row in ipairs(page.items) do assert(row.id==id(i)) end
        cursor=page.nextCursor
        local exact=assert(L.Catalog.browse("vehicle",prefix.."a"))
        assert(#exact.items==32 and not exact.nextCursor)
        assert(#L.Catalog.browse("vehicle","Test.fleet.").items==0)
        assert(#L.Catalog.browse("vehicle",string.rep("é",32)).items==0)
        expect("INVALID_ARGUMENT",L.Catalog.browse("vehicle",string.rep("é",32).."x"))
        expect("STALE_HANDLE",L.Catalog.browse("vehicle",prefix.."a",cursor))
        expect("STALE_HANDLE",L.Catalog.browse("audio",prefix,cursor))
        expect("STALE_HANDLE",L.Catalog.browse("vehicle",prefix,"page1"))
        missing(L.Catalog.find("vehicle",prefix))
        missing(L.Catalog.find("ped",id(1)))
        assert(page.items[1].extra==nil)
        page.items[1].id="changed"
        page.items[1].tags[1]="changed"
        local exactRow=assert(L.Catalog.find("vehicle",id(1)))
        assert(exactRow.tags[1]=="sample" and exactRow.extra==nil)
        exactRow.label,exactRow.tags[2]="changed","changed"
        local again=assert(L.Catalog.find("vehicle",id(1)))
        assert(again.label=="Vehicle 1" and again.tags[2]=="fleet")

        missing(L.Native.describe("Unknown"))
        missing(L.Native.describe("testalpha"))
        missing(L.Native.describe("Unpublished"))
        missing(L.Native.describe("Mismatch"))
        missing(L.Native.describe("WrongGrant"))
        missing(L.Native.describe("MissingGrant"))
        assert(#L.Native.aliases("Missing.operation")==0)
        assert(#L.Native.aliases("Player.Vehicle")==0)
        local names=assert(L.Native.aliases("Player.vehicle"))
        assert(#names==2 and names[1]=="TestAlpha" and names[2]=="TestZulu")
        names[1]="changed"
        local info=assert(L.Native.describe("TestAlpha"))
        assert(info.operation=="Player.vehicle" and info.capability=="player.read" and info.extra==nil)
        info.operation="changed"
        assert(L.Native.describe("TestAlpha").operation=="Player.vehicle")
        assert(L.Native.aliases("Player.vehicle")[1]=="TestAlpha")
        L.Events.onTick(function()
            expect("DENIED",L.Player.vehicle())
            local tail=assert(L.Catalog.browse("vehicle",prefix,cursor))
            assert(#tail.items==8 and not tail.nextCursor)
            for i,row in ipairs(tail.items) do assert(row.id==id(i+32)) end
        end)
    end))
    assert(first.tick(1,{}))
    assert(first.stop("reload"))

    -- Issue the new VM's first cursor *before* presenting its predecessor.
    -- A per-VM sequence alone would now accidentally accept both as page one.
    local function fresh(generation,previous)
        local r=instance(generation)
        local current
        assert(r.start(function(L)
            current=assert(L.Catalog.browse("vehicle",prefix).nextCursor)
            expect("STALE_HANDLE",L.Catalog.browse("vehicle",prefix,previous))
            assert(current~=previous and #L.Catalog.browse("vehicle",prefix,current).items==8)
        end))
        assert(r.stop())
        return current
    end
    local reloaded=fresh(42,cursor)
    fresh(42,reloaded) -- two instances using the same factory and host generation
end
