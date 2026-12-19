-- python3 tools/runtime_tests.py lua graphics
-- python3 tools/runtime_tests.py luau graphics
local function failed(code,value,err)
    assert(value == nil and err and err.code == code, "expected "..code)
end
local function ok(value,err)
    assert(not err, err and err.operation.." failed with "..err.code)
    return value
end
local function close(a,b)
    assert(math.abs(a-b) < 0.000001, tostring(a).." differs from "..tostring(b))
end
local function running(r)
    if r.state ~= "running" then
        for _,e in ipairs(r.events) do
            if e.kind == "fault" then error(e.data.message or "Callback failed") end
        end
        error("Unexpected VM state "..tostring(r.state))
    end
end

local function testDisplayList(new)
    local r = new({"graphics.draw"})
    local pass = 0
    r.start(function(L)
        local M,D = L.Math,L.Draw
        local color = ok(L.Color.hex("#fd236ca0"))
        assert(color.r == 253 and color.g == 35 and color.b == 108 and color.a == 160)
        local black = ok(L.Color.rgba(0,0,0))
        assert(black.a == 255 and ok(L.Color.withAlpha(black,0)).a == 0)
        assert(ok(L.Color.lerp(black,color,0.5)).r == 127)
        failed("INVALID_ARGUMENT",L.Color.rgba(0,0,256))
        failed("INVALID_ARGUMENT",L.Color.hex("#123"))
        failed("INVALID_ARGUMENT",L.Color.lerp(black,color,-1))
        local box = M.rect(2,4,80,40)
        assert(ok(L.Layout.contains(box,M.vec2(2,4))))
        assert(not ok(L.Layout.contains(box,M.vec2(82,5))))
        assert(ok(L.Layout.intersect(box,M.rect(82,0,1,50))) == nil)
        assert(ok(L.Layout.inset(box,100)).x == 42)
        assert(ok(L.Layout.fit(box,1)).x == 22)
        assert(ok(L.Layout.point(box,1,1)).y == 44)
        failed("INVALID_ARGUMENT",L.Layout.point(box,-1,0))
        failed("WRONG_PHASE",D.rect(box,color))
        failed("DENIED",L.Texture.load("assets/panel.png"))
        L.Events.onDraw(function(frame)
            pass = pass + 1
            if pass == 2 then return end
            assert(ok(L.Graphics.viewport()).width == frame.width)
            assert(ok(L.Graphics.safeArea()).width == 1800)
            local p = ok(L.Graphics.project(M.vec3(0,0,0)))
            assert(p.x == frame.width/2 and p.y == frame.height/2)
            assert(ok(L.Graphics.project(M.vec3(2,0,0))) == nil)
            failed("INVALID_ARGUMENT",D.pop())
            failed("INVALID_ARGUMENT",D.scale(65))
            failed("INVALID_ARGUMENT",D.rect(box,color,21))
            failed("INVALID_ARGUMENT",D.polygon({M.vec2(0,0),M.vec2(10,10),M.vec2(0,10),M.vec2(10,0)},color))
            failed("INVALID_ARGUMENT",D.arc(p,8,90,361,color))
            failed("INVALID_ARGUMENT",D.line(p,p,{r=255,g=20,b=-1,a=0}))
            failed("INVALID_ARGUMENT",D.rect({x=0,y=0,width=-1,height=20},color))
            for _,bad in ipairs({{r=1,g=2,b=3}, {r=0,g=0,b=0,a=1.5},
                {r=0/0,g=1,b=1,a=0},{r=0,g=0,b=0,a=255,extra=true},
                {r=1,g="1",b=0,a=0},{r=1,g=2,b=3,a=256}}) do
                failed("INVALID_ARGUMENT",D.rect(box,bad))
            end
            failed("INVALID_ARGUMENT",D.rect({x=0,y=0,height=1},color))
            failed("INVALID_ARGUMENT",D.rect({x=0,y=math.huge,width=5,height=1},color))
            failed("INVALID_ARGUMENT",D.rect({x=0,y=0,width=5,height=1,[0]=0},color))
            failed("INVALID_ARGUMENT",D.translate({x=0}))
            failed("INVALID_ARGUMENT",D.translate({x=0,y=0,z=0}))
            failed("INVALID_ARGUMENT",D.translate({x=0,y=0/0}))
            assert(ok(L.Graphics.usage()).commands == 0)
            ok(D.push())
            ok(D.layer(3))
            ok(D.opacity(0.75))
            ok(D.translate(M.vec2(100,40)))
            ok(D.clip(M.rect(0,0,50,50)))
            ok(D.rotate(45))
            failed("UNSUPPORTED",D.clip(box))
            ok(D.rotate(45))
            ok(D.rect(box,color,12))
            color.r,box.x = 0,0
            ok(D.pop())
            for i=1,16 do ok(D.push()) end
            failed("LIMIT",D.push())
            ok(D.layer(-1))
            ok(D.gradient(box,black,color))
            -- Deliberately leave pushed states to test per-handler isolation.
        end)
        L.Events.onDraw(function()
            local usage = ok(L.Graphics.usage())
            assert(usage.depth == 0)
            if pass == 2 then assert(usage.commands == 0) return end
            assert(usage.commands == 2 and usage.points == 8)
            ok(D.outline(box,black))
            local points = {M.vec2(1,1), M.vec2(8,3), M.vec2(2,10)}
            ok(D.polyline(points,color,1,true))
            ok(D.polygon(points,black))
            ok(D.line(points[1],points[2],black))
            ok(D.arc(points[1],12,90,-120,black))
            ok(D.circle(points[1],8,color))
            points[1].x = 30
            assert(ok(L.Graphics.usage()).points == 22)
        end)
    end)
    running(r)
    r.tick(0,{safeArea={x=60,y=20,width=1800,height=1000},viewProjection={
        1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1
    }})
    local list = r.draw(1,1920,1080)
    running(r)
    assert(#list == 8 and list[1].op == "gradient" and list[2].op == "outline")
    assert(list[2].layer == 0 and list[2].clip.width == 1920 and list[3].points[1].x == 1)
    local top = list[8]
    assert(top.op == "rect" and top.layer == 3 and top.order == 1 and top.opacity == 0.75)
    assert(top.color.r == 253 and top.rect.x == 2 and top.clip.x == 100 and top.clip.y == 40)
    close(top.transform.a*10+top.transform.tx,100)
    close(top.transform.b*10+top.transform.ty,50)
    assert(#r.draw(2,1920,1080) == 0 and #list == 8)
    running(r)
    r.stop("stopped")
end

local function testTextAndLimits(new)
    local r = new({"graphics.draw"})
    r.start(function(L)
        local M = L.Font.measure
        local style = {size=10,maxWidth=24,align="right",overflow="wrap"}
        local ink,point = L.Color.rgba(1,2,3),L.Math.vec2(0,0)
        L.Events.onTick(function()
            assert(ok(M("")).lines == 0)
            assert(ok(M("a\r\nb\n")).lines == 3)
            assert(ok(M("e\204\129")).glyphs == 1)
            assert(ok(M("aaa bbbb",style)).lines == 2)
            failed("INVALID_ARGUMENT",M("a\tb"))
            failed("INVALID_ARGUMENT",M("\255"))
            failed("INVALID_ARGUMENT",M("abc",{lineHeight=4}))
            failed("LIMIT",M(string.rep("x",2049)))
            for i=5,64 do ok(M("A")) end
            failed("LIMIT",M("A"))
        end)
        L.Events.onDraw(function()
            local metrics = ok(M("aaa bbbb",style))
            assert(metrics.glyphs == 7 and metrics.width == 24 and not metrics.truncated)
            ok(L.Draw.text("aaa bbbb",point,ink,style))
            style.overflow = "ellipsis"
            ok(L.Draw.text("12345",point,ink,style))
            assert(ok(L.Graphics.usage()).glyphs == 11)
            ok(L.Draw.text(string.rep("a",2048),point,ink))
            ok(L.Draw.text(string.rep("b",2037),point,ink))
            failed("LIMIT",L.Draw.text("x",point,ink))
            assert(ok(L.Graphics.usage()).glyphs == 4096)
            local points = {}
            for i=1,256 do points[i] = L.Math.vec2(i,i) end
            for i=1,16 do ok(L.Draw.polyline(points,ink)) end
            failed("LIMIT",L.Draw.circle(point,10,ink))
            assert(ok(L.Graphics.usage()).points == 4096)
        end)
    end)
    r.tick(0,{})
    local list = r.draw(1,1920,1080)
    running(r)
    assert(#list == 20 and list[1].style.overflow == "wrap")
    assert(list[1].lines[2].x == -24 and list[1].lines[2].text == "bbbb")
    assert(list[2].lines[1].text == "123…" and list[2].metrics.truncated)
    r.stop("stopped")

    r = new({"graphics.draw"})
    r.start(function(L)
        L.Events.onDraw(function()
            local p,c = L.Math.vec2(20,30),L.Color.hex("#FFFFFF")
            for i=1,512 do ok(L.Draw.circle(p,8,c)) end
            failed("LIMIT",L.Draw.circle(p,8,c))
            assert(ok(L.Graphics.usage()).commands == 512)
        end)
    end)
    r.tick(0,{})
    assert(#r.draw(1,1920,1080) == 512)
    running(r)
    r.stop("stopped")
end

local function testController(new)
    local r = new({"input.read"})
    local s
    r.start(function(L)
        local I = L.Input
        assert(ok(I.label("dpadRight")) == "D-pad Right")
        L.Events.onTick(function()
            failed("DENIED",I.focus())
            failed("INVALID_ARGUMENT",I.stick("left",1))
            failed("INVALID_ARGUMENT",I.repeatPressed("cross",0,10))
            s = {
                available=ok(I.available()), pressed=ok(I.pressed("cross")), held=ok(I.held("cross")),
                release=ok(I.released("cross")), elapsed=ok(I.heldMs("cross")),
                pulse=ok(I.repeatPressed("cross")), stick=ok(I.stick("left",0.2)),
                trigger=ok(I.trigger("r2")), digital=ok(I.held("r2"))
            }
            assert(s.pressed == I.pressed("cross") and s.pulse == I.repeatPressed("cross"))
        end)
    end)
    local function step(time,down,value,available)
        r.tick(time,{input={available=available,buttons={cross=down},left={x=0.6,y=0},r2=value}})
        running(r)
    end
    step(0,true,0)
    assert(s.available and not s.held)
    step(10,false,0)
    assert(not s.release)
    step(20,true,0.55)
    close(s.stick.x,0.5)
    assert(s.pressed and s.held and s.pulse and s.elapsed == 0 and s.digital)
    step(369,true,0.50)
    assert(not s.pressed and not s.pulse and s.digital)
    step(370,true,0.45)
    assert(s.pulse and s.elapsed == 350 and not s.digital)
    step(700,true,0.1)
    assert(s.pulse and s.trigger == 0.1)
    step(701,true,0.1)
    assert(not s.pulse)
    step(710,false,0.1)
    assert(s.release and not s.held and s.elapsed == 0)
    step(730,true,0.9)
    step(740,true,0.9,false)
    assert(not s.available and not s.release and s.trigger == 0 and s.stick.x == 0)
    step(750,true,0.9)
    assert(not s.held and not s.digital)
    step(760,false,0)
    r.suspend()
    r.resume()
    step(800,true,0)
    assert(not s.pressed and not s.held)
    r.stop("stopped")
end

local function testFocus(new)
    local owners,grants = {},{"input.read","input.focus"}
    local function participant(id)
        local r = new(grants,{id=id,owners=owners})
        local s = {}
        r.start(function(L)
            L.Events.onTick(function()
                if s.request then
                    s.pending = ok(L.Input.focus())
                    s.request = false
                elseif s.pending then
                    s.lease,s.err = L.Task.result(s.pending)
                    s.pending = nil
                end
                s.focus,s.canRead,s.down = L.Input.focused(),L.Input.available(),L.Input.held("circle")
                if s.release then
                    assert(ok(L.Lease.release(s.lease)))
                    s.release = false
                end
            end)
        end)
        return r,s
    end
    local a,sa = participant("org.example.a")
    local b,sb = participant("org.example.b")
    local function step(time,pressed,available)
        local snapshot = {input={available=available,buttons={circle=pressed}}}
        a.tick(time,snapshot)
        b.tick(time,snapshot)
        running(a)
        running(b)
    end
    sa.request,sb.request = true,true
    step(0,false)
    step(10,true)
    assert(sa.focus and sa.lease and sa.down and not sb.canRead and not sb.down)
    failed("CONFLICT",sb.lease,sb.err)
    sa.release = true
    step(20,true)
    step(30,true)
    assert(not sa.focus and sb.canRead and not sb.down)
    sb.request = true
    step(40,false)
    step(50,false)
    assert(sb.focus)
    step(60,false,false)
    assert(not sb.focus and not owners["input.focus"])
    a.stop("stopped")
    b.stop("stopped")
end

local function testAssets(new)
    local grants = {"graphics.draw","graphics.assets"}
    local r = new(grants,{assets={
        ["assets/panel.png"]={kind="png",width=2048,height=2048,bytes=128},
        ["assets/text.ttf"]={kind="ttf",bytes=300},
        ["assets/tile.png"]={kind="png",width=1,height=1,bytes=64}
    }})
    local image, font, pending, stopDrawing
    r.start(function(L)
        local T,F = L.Texture,L.Font
        failed("INVALID_ARGUMENT",T.load("assets/../panel.png"))
        failed("INVALID_ARGUMENT",F.load("assets/text.png"))
        failed("INVALID_ARGUMENT",T.load("assets//panel.png"))
        local png = ok(T.load("assets/panel.png"))
        local ttf = ok(F.load("assets/text.ttf"))
        local excess = ok(T.load("assets/tile.png"))
        local missing = ok(T.load("assets/other.png"))
        failed("LIMIT",T.load("assets/tile.png"))
        L.Events.onTick(function(tick)
            if tick.sequence == 1 then
                image = ok(L.Task.result(png))
                font = ok(L.Task.result(ttf))
                assert(ok(T.size(image)).width == 2048)
                failed("LIMIT",L.Task.result(excess))
                failed("NOT_FOUND",L.Task.result(missing))
                pending = ok(F.load("assets/text.ttf"))
                assert(ok(L.Task.cancel(pending)))
            elseif tick.sequence == 2 then
                failed("CANCELLED",L.Task.result(pending))
                ok(T.release(image))
                ok(F.release(font))
                failed("STALE_HANDLE",T.size(image))
                failed("STALE_HANDLE",F.measure("x",{font=font}))
                stopDrawing = true
                pending = ok(T.load("assets/tile.png"))
            elseif tick.sequence == 3 then
                -- The previous complete display list still references the released image.
                failed("LIMIT",L.Task.result(pending))
                pending = ok(T.load("assets/tile.png"))
            elseif tick.sequence == 4 then
                local tile = ok(L.Task.result(pending))
                assert(ok(T.size(tile)).width == 1)
                ok(T.release(tile))
            end
        end)
        L.Events.onDraw(function()
            if stopDrawing then return end
            local dest = L.Math.rect(40,20,20,10)
            failed("INVALID_ARGUMENT",L.Draw.image(image,dest,nil,L.Math.rect(10,0,2040,5)))
            ok(L.Draw.image(image,dest))
            ok(L.Draw.text("Hi",L.Math.vec2(1,1),L.Color.hex("#FFE1BD"),{font=font}))
        end)
    end)
    r.tick(0,{})
    running(r)
    local frame = r.draw(1)
    running(r)
    assert(#frame == 2 and frame[1].texture == "assets/panel.png" and frame[1].source.width == 2048)
    assert(frame[2].style.font == "assets/text.ttf")
    r.tick(2,{})
    r.tick(3,{})
    assert(#r.draw(4) == 0)
    r.tick(5,{})
    running(r)
    r.stop("stopped")
end

return function(new)
    testDisplayList(new)
    testTextAndLimits(new)
    testController(new)
    testFocus(new)
    testAssets(new)
end
