-- Portable display-list recorder for the offline Leonida simulator.
-- Text uses deterministic cell advances. No platform font or image decoder is required.
local min, max, floor = math.min, math.max, math.floor
local function rect(x, y, w, h)
    return {x=x, y=y, width=w, height=h}
end
local function vec(x, y)
    return {x=x, y=y}
end
local function rgba(r, g, b, a)
    return {r=r, g=g, b=b, a=a or 255}
end
local function intersect(a, b)
    local x, y = max(a.x,b.x), max(a.y,b.y)
    local right = min(a.x+1.0*a.width, b.x+1.0*b.width)
    local bottom = min(a.y+1.0*a.height, b.y+1.0*b.height)
    if right > x and bottom > y then return rect(x, y, right-x, bottom-y) end
end

-- Every turn must have the same strict sign. Count crossings of the two
-- horizontal rays in edge direction space: exactly one revolution is allowed.
-- A star can pass the local turn test but winds more than once.
local function convex(points)
    local sign,changes=nil,0
    for i, a in ipairs(points) do
        local j = i % #points + 1
        local b,c = points[j],points[j%#points+1]
        local dx,dy = 1.0*b.x-a.x,1.0*b.y-a.y
        local u,v = 1.0*c.x-b.x,1.0*c.y-b.y
        local cross = dx*v-dy*u
        if cross==0 or cross~=cross or math.abs(cross)==math.huge then return false end
        if sign==nil then sign=cross>0 end
        if sign~=(cross>0) then return false end
        if (dy>0 or (dy==0 and dx>0)) ~= (v>0 or (v==0 and u>0)) then changes=changes+1 end
    end
    return changes==2
end

-- Group common combining marks, variation selectors and ZWJ sequences with
-- the preceding base. This deliberately does not attempt full Unicode shaping.
local function cells(line)
    local result, first, join = {}, nil, false
    for pos, code in utf8.codes(line) do
        local attached = (code >= 0x300 and code <= 0x36F)
            or (code >= 0xFE00 and code <= 0xFE0F)
            or (code >= 0x1F3FB and code <= 0x1F3FF) or code == 0x200D
        if not first then
            first = pos
        elseif not join and not attached then
            result[#result+1] = string.sub(line, first, pos-1)
            first = pos
        end
        join = code == 0x200D
    end
    if first then result[#result+1] = string.sub(line, first) end
    return result
end

-- A shared layout path keeps the measured and recorded text in agreement.
local function layoutText(text, style, wholeCells)
    local advance = style.size * 0.6
    local maxWidth = style.maxWidth or math.huge
    local capacity = floor(maxWidth / advance)
    local lines, truncated = {}, false
    local function append(chars, first, last)
        if #lines >= style.maxLines then return false end
        local count = last-first+1
        local crop = count > capacity
        if crop then count = wholeCells and capacity or min(count, math.ceil(maxWidth / advance)) end
        lines[#lines+1] = {
            text=table.concat(chars, "", first, first+count-1),
            glyphs=count, width=min(maxWidth, count*advance), crop=crop
        }
        return true
    end

    local more = false
    if #text > 0 then
        local start = 1
        while start <= #text+1 do
            local finish = start
            while finish <= #text and text:byte(finish) ~= 10 do finish = finish+1 end
            local raw = text:sub(start,finish-1)
            start = finish+1
            local chars = cells(raw)
            local first = 1
            if style.overflow == "wrap" then
                local fit = max(1, capacity)
                while #chars-first+1 > fit do
                    local boundary = first + fit
                    local gap = boundary
                    while gap > first and chars[gap] ~= " " do gap = gap-1 end
                    if gap > first then boundary = gap end
                    if not append(chars, first, boundary-1) then more = true break end
                    first = boundary
                    if chars[first] == " " then first = first+1 end
                end
            end
            if more or (first <= max(1, #chars) and not append(chars, first, #chars)) then
                more = true
                break
            end
        end
    end

    local width, glyphs = 0, 0
    for i, line in ipairs(lines) do
        if line.crop or (i == #lines and more) then
            truncated = true
            if style.overflow == "ellipsis" then
                local chars = cells(line.text)
                if capacity == 0 then
                    line.text, line.glyphs = "", 0
                else
                    local keep = min(capacity-1, #chars)
                    line.text, line.glyphs = table.concat(chars, "", 1, keep) .. "…", keep+1
                end
                line.width = line.glyphs * advance
            end
        end
        line.crop = nil
        line.x = style.align == "right" and -line.width or style.align == "center" and -line.width/2 or 0
        line.y = (i-1)*style.lineHeight
        width, glyphs = max(width, line.width), glyphs+line.glyphs
    end
    return {
        width=width, height=#lines*style.lineHeight, lines=#lines, glyphs=glyphs,
        baseline=#lines > 0 and (style.lineHeight*0.5 + style.size*0.35) or 0, truncated=truncated
    }, lines
end

-- The core validates argument counts, declared shapes, finite values, enum
-- members and opaque references. Domain ranges are checked here.
local function installPure(R)
    local function byte(n) return n >= 0 and n <= 255 end
    R.define("Color.rgba", function(r,g,b,a)
        if not (byte(r) and byte(g) and byte(b) and byte(a or 255)) then
            return R.fail("INVALID_ARGUMENT", "Expected RGBA bytes")
        end
        return rgba(r,g,b,a)
    end)
    R.define("Color.hex", function(value)
        if (#value ~= 7 and #value ~= 9) or value:byte(1)~=35 then
            return R.fail("INVALID_ARGUMENT", "Expected #RRGGBB or #RRGGBBAA")
        end
        local bytes={}
        for i=2,#value do
            local c=value:byte(i)
            if c>=48 and c<=57 then c=c-48
            elseif c>=65 and c<=70 then c=c-55
            elseif c>=97 and c<=102 then c=c-87
            else return R.fail("INVALID_ARGUMENT","Expected hexadecimal digits") end
            local k=floor(i/2)
            bytes[k]=(bytes[k] or 0)*16+c
        end
        return rgba(bytes[1],bytes[2],bytes[3],bytes[4])
    end)
    R.define("Color.withAlpha", function(color,alpha)
        if not byte(alpha) then return R.fail("INVALID_ARGUMENT", "Expected an alpha byte") end
        return rgba(color.r,color.g,color.b,alpha)
    end)
    R.define("Color.lerp", function(a,b,t)
        if t < 0 or t > 1 then return R.fail("INVALID_ARGUMENT", "Expected t in 0..1") end
        local function mix(x,y) return floor(x+(y-x)*t+0.5) end
        return rgba(mix(a.r,b.r), mix(a.g,b.g), mix(a.b,b.b), mix(a.a,b.a))
    end)
    -- Lua integer addition can wrap where Luau uses floating point.
    local function bounded(b)
        return R.finite(b.x+1.0*b.width) and R.finite(b.y+1.0*b.height)
    end
    R.define("Layout.inset", function(bounds,h,v)
        if not bounded(bounds) then return R.fail("INVALID_ARGUMENT") end
        v = v or h
        if h < 0 or v < 0 then return R.fail("INVALID_ARGUMENT", "Insets must be nonnegative") end
        h, v = min(h,bounds.width/2), min(v,bounds.height/2)
        return rect(bounds.x+1.0*h, bounds.y+1.0*v, bounds.width-2.0*h, bounds.height-2.0*v)
    end)
    R.define("Layout.point", function(bounds,u,v)
        if not bounded(bounds) or u < 0 or u > 1 or v < 0 or v > 1 then
            return R.fail("INVALID_ARGUMENT", "Expected fractions in 0..1")
        end
        return vec(bounds.x+1.0*u*bounds.width, bounds.y+1.0*v*bounds.height)
    end)
    R.define("Layout.contains", function(b,p)
        if not bounded(b) then return R.fail("INVALID_ARGUMENT") end
        return p.x >= b.x and p.y >= b.y and p.x < b.x+1.0*b.width and p.y < b.y+1.0*b.height
    end)
    R.define("Layout.intersect", function(a,b)
        if not bounded(a) or not bounded(b) then return R.fail("INVALID_ARGUMENT") end
        return intersect(a,b)
    end)
    R.define("Layout.fit", function(b,aspect)
        if not bounded(b) or aspect <= 0 then return R.fail("INVALID_ARGUMENT") end
        local w,h = min(b.width,1.0*b.height*aspect), min(b.height,b.width/aspect)
        return rect(b.x+(b.width-w)/2, b.y+(b.height-h)/2, w, h)
    end)
end

local function installAssets(R, limits)
    local pending, assets = 0, {}
    local function validPath(path, suffix)
        if #path > 160 or path:sub(1,7) ~= "assets/" or path:sub(-4) ~= suffix then return false end
        local count, first = 0, 1
        for i=1,#path+1 do
            local c=path:byte(i)
            if not c or c==47 then
                count=count+1
                if count>8 or i==first or i-first>64 or path:byte(first)==46 or path:byte(i-1)==46 then return false end
                first=i+1
            elseif not (c==45 or c==46 or c==95 or (c>=48 and c<=57) or (c>=65 and c<=90)
                or (c>=97 and c<=122)) then return false end
        end
        return true
    end
    local function load(path, kind, suffix)
        if not validPath(path, suffix) then
            return R.fail("INVALID_ARGUMENT","Expected a package path under assets/")
        end
        if pending >= limits.assetTasks then return R.fail("LIMIT","Too many asset tasks") end
        local function done() pending = pending-1 end
        local function resolve()
            local info = (R.config.assets or {})[path]
            if not info then return R.fail("NOT_FOUND","Asset missing from package") end
            if info.kind ~= suffix:sub(2) or not R.finite(info.bytes) or info.bytes < 1 then
                return R.fail("UNSUPPORTED","Expected validated asset metadata")
            end
            local textures, bytes, fonts = 0, 0, 0
            for _, item in pairs(assets) do
                if item.kind == "TextureRef" then
                    textures,bytes = textures+1,bytes+item.width*item.height*4
                else
                    fonts = fonts+1
                end
            end
            local asset = {path=path,kind=kind}
            if kind == "TextureRef" then
                local w,h = info.width,info.height
                if not R.finite(w) or not R.finite(h) or w%1 ~= 0 or h%1 ~= 0 or w < 1 or h < 1 then
                    return R.fail("UNSUPPORTED","Invalid image dimensions")
                end
                if w > limits.textureEdge or h > limits.textureEdge or textures >= limits.textures
                    or info.bytes > R.config.limits.package.assetFileBytes or bytes+4*w*h > limits.textureBytes then
                    return R.fail("LIMIT","Image exceeds texture budget")
                end
                asset.width,asset.height = w,h
            elseif fonts >= limits.fonts or info.bytes > limits.fontFileBytes then
                return R.fail("LIMIT","Font exceeds typeface budget")
            end
            local handle = R.handle(kind, asset)
            assets[handle] = asset
            done()
            return handle
        end
        local task, err = R.task(resolve,done)
        if task then pending = pending+1 end
        return task, err
    end
    local function release(handle)
        local asset = assets[handle]
        if not asset or asset.closed then return R.fail("STALE_HANDLE","Resource is no longer live") end
        R.invalidate(handle)
        asset.closed = true
        if not asset.retained then assets[handle] = nil end
    end
    R.define("Texture.load",function(path) return load(path,"TextureRef",".png") end)
    R.define("Font.load",function(path) return load(path,"FontRef",".ttf") end)
    R.define("Texture.size",function(handle)
        local asset = assets[handle]
        return {width=asset.width,height=asset.height}
    end)
    R.define("Texture.release",release)
    R.define("Font.release",release)
    R.hook("evict",function(handle)
        if assets[handle] then release(handle) end
    end)
    local function retire()
        for handle,asset in pairs(assets) do
            asset.retained = false
            if asset.closed then assets[handle] = nil end
        end
    end
    -- No asset tasks settle during draw. Retire the preceding list just
    -- before recording its replacement, then pin only accepted references.
    R.hook("beforeDraw",retire)
    R.hook("suspend",retire)
    R.hook("grants",function()
        -- A grant change discards the entire published display list.
        retire()
        if not R.grants["graphics.assets"] then
            for handle in pairs(assets) do R.invalidate(handle) end
            assets = {}
        end
    end)
    R.hook("stop",function() assets = {} end)
end

local function installGraphics(R, limits)
    local view, state, stack, used, measures
    local function invalid(message) return R.fail("INVALID_ARGUMENT",message) end
    local function viewport()
        if not view then return R.fail("NOT_READY","Waiting for first frame") end
        return R.copy(view)
    end
    R.define("Graphics.viewport",viewport)
    R.define("Graphics.safeArea",function()
        local box = R.snapshot.safeArea
        if not box then return viewport() end
        if not view then return R.fail("NOT_READY","Waiting for first frame") end
        if type(box) ~= "table" or not R.finite(box.x) or not R.finite(box.y)
            or not R.finite(box.width) or not R.finite(box.height) then return viewport() end
        return intersect(view,box) or rect(0,0,0,0)
    end)
    R.define("Graphics.project",function(p)
        local m = R.snapshot.viewProjection
        if type(m) ~= "table" then return R.fail("NOT_READY","No camera projection in the snapshot") end
        for i=1,16 do
            if not R.finite(m[i]) then return R.fail("NOT_READY","Invalid camera matrix") end
        end
        local function row(i)
            return m[i]*p.x + m[i+1]*p.y + m[i+2]*p.z + m[i+3]
        end
        local x,y,z,w = row(1),row(5),row(9),row(13)
        if not (R.finite(x) and R.finite(y) and R.finite(z) and R.finite(w)) then
            return invalid("Projection overflow")
        end
        if w <= 0 or math.abs(x)>w or math.abs(y)>w or math.abs(z)>w then return nil end
        return vec((1+x/w)*view.width/2, (1-y/w)*view.height/2)
    end)
    R.hook("beforeTick",function() measures = 0 end)
    R.hook("beforeDraw",function(frame)
        view = rect(0,0,frame.width,frame.height)
        measures = 0
        used = {commands=0, glyphs=0, points=0}
    end)
    local function reset()
        state = {
            layer=0, opacity=1, transform={a=1,b=0,c=0,d=1,tx=0,ty=0},
            scale=1, clip=R.copy(view)
        }
        stack = {}
    end
    R.hook("drawHandler",reset)
    R.hook("afterDraw",function()
        if R.drawStats then
            local stats=R.drawStats
            stats.charged,stats.glyphs,stats.points=used.commands,used.glyphs,used.points
            stats.measurements=measures
            stats.culled=used.commands-#R.commands
        end
        table.sort(R.commands,function(a,b)
            if a.layer == b.layer then return a.order < b.order end
            return a.layer < b.layer
        end)
    end)
    R.define("Graphics.usage",function()
        local counts = R.copy(used)
        counts.depth, counts.measurements = #stack, measures
        return counts
    end)

    local function fits(count,points)
        return used.commands+count<=limits.commands and used.points+points<=limits.geometryPoints
    end
    -- One failed batch can account for several commands. The simulator owns
    -- this optional record. It is separate from the public Graphics.usage().
    local function reject(count,points,glyphs)
        local _,err=R.fail("LIMIT","Display list budget exceeded")
        local stats=R.drawStats
        if stats then
            stats.rejectedCalls=stats.rejectedCalls+1
            stats.rejectedCommands=stats.rejectedCommands+count
            if not stats.firstReject then
                local reason=used.commands+count>limits.commands and "commands"
                    or used.points+points>limits.geometryPoints and "points" or "glyphs"
                stats.firstReject={operation=err.operation,resource=reason,charged=used.commands,
                    commands=count,points=points,glyphs=glyphs or 0}
            end
        end
        return nil,err
    end
    -- The panel profile shares a rectangle/label renderer with the compact host.
    -- Resolve the clip in screen space before submitting to either renderer.
    local identity = {a=1,b=0,c=0,d=1,tx=0,ty=0}
    local function panelVisible(data,lineWidth,screen)
        local c,t,s=state.clip,state.transform,state.scale
        if screen then t,s=identity,1 end
        if c.width<=0 or c.height<=0 then return false end
        local b=data.rect or data.bounds or data.position
        local x,y=b.x*s+t.tx,b.y*s+t.ty
        local w,h=(b.width or lineWidth)*s,(b.height or data.style.lineHeight)*s
        if w<=0 or h<=0 then return false end
        if x>=c.x and y>=c.y and x+w<=c.x+c.width and y+h<=c.y+c.height then
            return true
        end
        -- There is no partial glyph or curved-corner representation on this host.
        if not data.rect or data.radius~=0 then return false end
        local cut=intersect(c,rect(x,y,w,h))
        if not cut then return false end
        data.rect=rect((cut.x-t.tx)/s,(cut.y-t.ty)/s,cut.width/s,cut.height/s)
        return true
    end
    local function record(op,data,points,glyphs,asset,lineWidth,screen)
        if not fits(1,points)
            or used.glyphs+(glyphs or 0) > limits.glyphs then
            return reject(1,points,glyphs)
        end
        used.commands, used.points = used.commands+1,used.points+points
        used.glyphs = used.glyphs+(glyphs or 0)
        -- Charge before culling so a clipped batch still has a bounded cost.
        local symbol=op=="button" or op=="blip"
        if (state.panel or symbol) and not data.points and not panelVisible(data,lineWidth,screen) then return end
        data.op, data.order, data.layer, data.opacity = op,#R.commands+1,state.layer,state.opacity
        if R.config.compactHud then
            -- Snapshot mutable arguments immediately for the compact renderer.
            local c = data.color or data.tint
            data.color = rgba(c.r,c.g,c.b,c.a)
            if screen then
                -- Rotation already produced a private list of screen-space vertices or a circle.
            elseif op=="text" then
                local s,t=state.scale,state.transform
                data.position = vec(data.position.x*s+t.tx,data.position.y*s+t.ty)
                data.style.size = data.style.size*s
                if data.boxWidth then data.boxWidth=data.boxWidth*s end
            elseif op=="rect" or op=="image" or symbol then
                local b = data.rect or data.bounds
                local s,t=state.scale,state.transform
                data.rect = rect(b.x*s+t.tx,b.y*s+t.ty,b.width*s,b.height*s)
                if not symbol then data.radius = (data.radius or 0)*s end
            elseif R.config.paths and data.points then
                local s,t=state.scale,state.transform
                for i,p in ipairs(data.points) do data.points[i]=vec(p.x*s+t.tx,p.y*s+t.ty) end
                if data.width then data.width=data.width*s end
            else
                return R.fail("UNSUPPORTED")
            end
            R.commands[#R.commands+1] = data
        else
            data.transform, data.clip = screen and identity or state.transform,state.panel and view or state.clip
            R.commands[#R.commands+1] = R.copy(data)
        end
        if asset then asset.retained = true end
    end
    R.define("Draw.push",function()
        if #stack >= limits.stackDepth then return R.fail("LIMIT","Drawing state stack full") end
        stack[#stack+1] = R.copy(state)
    end)
    R.define("Draw.pop",function()
        if #stack == 0 then return invalid("Drawing state stack empty") end
        state = table.remove(stack)
    end)
    R.define("Draw.layer",function(index)
        if index < -128 or index > 127 then return invalid("Layer outside -128..127") end
        state.layer = index
    end)
    R.define("Draw.opacity",function(value)
        if value < 0 or value > 1 then return invalid("Opacity outside 0..1") end
        state.opacity = value
    end)
    local function transformPoint(t,x,y)
        return t.a*x+t.c*y+t.tx, t.b*x+t.d*y+t.ty
    end
    R.define("Draw.translate",function(offset)
        local t = state.transform
        local x,y = transformPoint(t,offset.x,offset.y)
        if not R.finite(x) or not R.finite(y) then return invalid("Transform too large") end
        t.tx,t.ty = x,y
    end)
    local function rotateScale(c,s,pivot,factor,angle)
        local t = state.transform
        local a,b = t.a*c+t.c*s, t.b*c+t.d*s
        if angle then a,b=c*state.scale,s*state.scale end
        local x,y = t.tx,t.ty
        if pivot then
            x = x+(t.a-a)*pivot.x+(t.c+b)*pivot.y
            y = y+(t.b-b)*pivot.x+(t.d-a)*pivot.y
        end
        if not R.finite(x) or not R.finite(y) then return invalid("Transform too large") end
        state.transform = {a=a,b=b,c=-b,d=a,tx=x,ty=y}
        state.scale = state.scale*factor
        if angle then state.rotation = angle~=0 and angle or nil end
    end
    R.define("Draw.scale",function(factor,pivot)
        local scale = state.scale*factor
        if scale < 1/64 or scale > 64 then return invalid("Cumulative scale outside 1/64..64") end
        return rotateScale(factor,0,pivot,factor)
    end)
    R.define("Draw.rotate",function(degrees,pivot)
        if R.config.rotation then
            -- Recompute from the accumulated angle to avoid drift across full turns.
            local angle=((state.rotation or 0)+degrees%360)%360
            local snapped=floor(angle/90+0.5)*90
            if math.abs(angle-snapped)<1e-10 then angle=snapped%360 end
            local c,s
            if angle==0 then c,s=1,0
            elseif angle==90 then c,s=0,1
            elseif angle==180 then c,s=-1,0
            elseif angle==270 then c,s=0,-1
            else
                local radians=math.rad(angle)
                c,s=math.cos(radians),math.sin(radians)
            end
            return rotateScale(c,s,pivot,1,angle)
        end
        local radians = math.rad(degrees%360)
        return rotateScale(math.cos(radians),math.sin(radians),pivot,1)
    end)
    R.define("Draw.clip",function(bounds)
        local t = state.transform
        if (state.rotation and state.rotation%90~=0) or (math.abs(t.a)>1e-10 and math.abs(t.b)>1e-10) then
            return R.fail("UNSUPPORTED","Set the clip before rotating the content")
        end
        local x,y = transformPoint(t,bounds.x,bounds.y)
        local u,v = transformPoint(t,bounds.x+1.0*bounds.width,bounds.y+1.0*bounds.height)
        local w,h = math.abs(u-x), math.abs(v-y)
        if not R.finite(w) or not R.finite(h) then return invalid("Clip too large") end
        state.clip = intersect(state.clip,rect(min(x,u),min(y,v),w,h)) or rect(0,0,0,0)
        state.panel=R.config.panelClip
    end)

    -- Check the entire shape before expanding it. A failed operation emits no partial border or strip.
    local function inRange(x,y,w,h)
        local t,s=state.transform,state.scale
        return math.abs(x*s+t.tx)<=16384 and math.abs(y*s+t.ty)<=16384
            and w*s<=3840 and h*s<=2160
    end
    local path
    local function corners(x,y,w,h)
        return {vec(x,y),vec(x+w,y),vec(x+w,y+h),vec(x,y+h)}
    end
    local function rotatedFill(box,color,r)
        local x,y,w,h=box.x,box.y,box.width,box.height
        if w*state.scale>3840 or h*state.scale>2160 then return invalid("Shape outside canvas range") end
        if w==0 or h==0 then return end
        if r==0 then return path(corners(x,y,w,h),color) end
        local points={}
        local function corner(cx,cy,dx,dy,skipFirst,skipLast)
            for step=skipFirst and 1 or 0,skipLast and 3 or 4 do
                local a=step*math.pi/8
                local c,s=step==4 and 0 or math.cos(a),step==4 and 1 or math.sin(a)
                points[#points+1]=vec(cx+r*(dx*c-dy*s),cy+r*(dx*s+dy*c))
            end
        end
        -- Skip shared arc endpoints on a capsule, including the closing edge.
        corner(x+r,y+r,-1,0)
        corner(x+w-r,y+r,0,-1,w==2*r)
        corner(x+w-r,y+h-r,1,0,h==2*r)
        corner(x+r,y+h-r,0,1,w==2*r,h==2*r)
        return path(points,color)
    end
    local function fill(box,color,radius)
        if state.rotation then return rotatedFill(box,color,radius) end
        if R.config.canvas and not inRange(box.x,box.y,box.width,box.height) then
            return invalid("Shape outside canvas range")
        end
        return record("rect",{rect=box,color=color,radius=radius},4)
    end
    local function piece(x,y,w,h,color)
        if state.rotation then
            local points=corners(x,y,w,h)
            for i,p in ipairs(points) do points[i]=vec(transformPoint(state.transform,p.x,p.y)) end
            return record("polygon",{points=points,color=color},4,nil,nil,nil,true)
        end
        record("rect",{rect=rect(x,y,w,h),color=color,radius=0},4)
    end
    local function batch(box,n)
        if not fits(n,4*n) then return reject(n,4*n) end
        if state.rotation then
            local c=state.clip
            if box.width*state.scale>3840 or box.height*state.scale>2160 then
                return invalid("Shape outside canvas range")
            end
            local clipped=box.width==0 or box.height==0
            for _,p in ipairs(corners(box.x,box.y,box.width,box.height)) do
                local x,y=transformPoint(state.transform,p.x,p.y)
                if not (math.abs(x)<=16384 and math.abs(y)<=16384) then return invalid("Shape outside canvas range") end
                if state.panel and (x<c.x or y<c.y or x>c.x+c.width or y>c.y+c.height) then clipped=true end
            end
            if clipped then
                used.commands,used.points=used.commands+n,used.points+4*n
                return
            end
            return true
        end
        if not inRange(box.x,box.y,box.width,box.height)
            or not inRange(box.x+box.width,box.y+box.height,0,0) then
            return invalid("Shape outside canvas range")
        end
        return true
    end
    R.define("Draw.rect",function(box,color,radius)
        radius = radius or 0
        if radius < 0 or radius > min(box.width,box.height)/2 then return invalid("Corner radius outside bounds") end
        return fill(box,color,radius)
    end)
    R.define("Draw.outline",function(box,color,width,radius)
        width,radius = width or 1,radius or 0
        local half = min(box.width,box.height)/2
        if radius < 0 or radius > half or width <= 0 or width > half then
            return invalid("Border thickness or corner radius outside bounds")
        end
        if R.config.canvas then
            if radius~=0 then return R.fail("UNSUPPORTED","Rounded outlines unavailable") end
            local x,y,w,h=box.x,box.y,box.width,box.height
            local middle=h-2*width
            local ok,err=batch(box,middle>0 and 4 or 2)
            if not ok then return nil,err end
            piece(x,y,w,width,color)
            piece(x,y+h-width,w,width,color)
            if middle>0 then
                piece(x,y+width,width,middle,color)
                piece(x+w-width,y+width,width,middle,color)
            end
            return
        end
        return record("outline",{rect=box,color=color,width=width,radius=radius},4)
    end)
    R.define("Draw.gradient",function(box,first,last,axis)
        if R.config.canvas then
            local ok,err=batch(box,8)
            if not ok then return nil,err end
            local horizontal=axis=="horizontal"
            local w,h=box.width,box.height
            local function mix(a,b,i) return floor((a*(7-i)+b*i)/7+0.5) end
            for i=0,7 do
                local c=rgba(mix(first.r,last.r,i),mix(first.g,last.g,i),
                    mix(first.b,last.b,i),mix(first.a,last.a,i))
                if horizontal then piece(box.x+i*w/8,box.y,w/8,h,c)
                else piece(box.x,box.y+i*h/8,w,h/8,c) end
            end
            return
        end
        return record("gradient",{rect=box,first=first,last=last,axis=axis or "vertical"},4)
    end)
    -- One list entry carries up to ten points. Adjacent stroke batches share
    -- one endpoint. A triangle fan also shares its first vertex between batches.
    path=function(points,color,width,closed)
        local polygon=width==nil
        local n=#points
        local last=n+(closed and 1 or 0)
        local count=polygon and math.ceil((n-2)/8) or math.ceil((last-1)/9)
        local charge=last+(count-1)*(polygon and 2 or 1)
        local scale,t,c=state.scale,state.transform,state.clip
        local radius=(width or 0)*scale/2
        if width and (radius<=0 or radius>128) then return invalid("Stroke outside 0..256") end
        local clipped=false
        local screen=state.rotation and {}
        for i,p in ipairs(points) do
            local x,y=1.0*p.x*scale+t.tx,1.0*p.y*scale+t.ty
            if screen then
                x,y=transformPoint(t,p.x,p.y)
                screen[i]=vec(x,y)
            end
            if not (math.abs(x)<=16384 and math.abs(y)<=16384) then return invalid("Path outside canvas range") end
            if state.panel and (x-radius<c.x or y-radius<c.y or x+radius>c.x+c.width or y+radius>c.y+c.height) then
                clipped=true
            end
            if not polygon and (i<n or closed) then
                local nextPoint=points[i%n+1]
                if p.x==nextPoint.x and p.y==nextPoint.y then return invalid("Zero-length edge") end
            end
        end
        if polygon and not convex(points) then return invalid("Expected strictly convex boundary") end
        if not fits(count,charge) then return reject(count,charge) end
        if clipped then
            used.commands,used.points=used.commands+count,used.points+charge
            return
        end
        if screen then
            points=screen
            if width then width=width*scale end
        end
        local first=polygon and 2 or 1
        while first<last do
            local batchPoints=polygon and {points[1]} or {}
            local stop=min(first+(polygon and 8 or 9),last)
            for i=first,stop do batchPoints[#batchPoints+1]=points[i>n and 1 or i] end
            local data={points=batchPoints,color=color,width=width}
            if not polygon then data.closed=false end
            record(polygon and "polygon" or "polyline",data,#batchPoints,nil,nil,nil,screen~=nil)
            first=stop
        end
    end
    R.define("Draw.line",function(a,b,color,width)
        width = width or 1
        if width <= 0 then return invalid("Line width must be positive") end
        if R.config.canvas then
            if state.rotation then return path({a,b},color,width,false) end
            if a.x==b.x then return fill(rect(a.x-width/2,min(a.y,b.y),width,math.abs(a.y-b.y)),color,0) end
            if a.y==b.y then return fill(rect(min(a.x,b.x),a.y-width/2,math.abs(a.x-b.x),width),color,0) end
            if R.config.paths then return path({a,b},color,width,false) end
            return R.fail("UNSUPPORTED","Canvas lines must be horizontal or vertical")
        end
        return record("line",{a=a,b=b,color=color,width=width},2)
    end)
    R.define("Draw.polyline",function(points,color,width,closed)
        width = width or 1
        if width <= 0 or #points < (closed and 3 or 2) or #points > 256 then
            return invalid("Invalid polyline width or vertex count")
        end
        if R.config.layout then
            local count = closed and #points or #points-1
            if state.rotation then return path(points,color,width,closed) end
            if R.config.paths then
                for i=1,count do
                    local a,b=points[i],points[i%#points+1]
                    if a.x~=b.x and a.y~=b.y then return path(points,color,width,closed) end
                end
            end
            if not fits(count,4*count) then return reject(count,4*count) end
            -- Validate the closing segment and all transformed bounds before writing anything.
            local edges = {}
            for i=1,count do
                local a,b = points[i],points[i%#points+1]
                local box
                if a.x==b.x and a.y~=b.y then
                    box = rect(a.x-width/2,min(a.y,b.y),width,math.abs(a.y-b.y))
                elseif a.y==b.y and a.x~=b.x then
                    box = rect(min(a.x,b.x),a.y-width/2,math.abs(a.x-b.x),width)
                else
                    return invalid("Expected nonzero horizontal or vertical edges")
                end
                if not inRange(box.x,box.y,box.width,box.height) then return invalid("Edge outside canvas range") end
                edges[i] = box
            end
            for _,edge in ipairs(edges) do fill(edge,color,0) end
            return
        end
        return record("polyline",{points=points,color=color,width=width,closed=closed or false},#points)
    end)
    R.define("Draw.polygon",function(points,color)
        if #points < 3 or #points > 256 then return invalid("Expected 3..256 vertices") end
        if R.config.paths then return path(points,color) end
        if not convex(points) then
            return invalid("Expected 3..256 strictly convex vertices in boundary order")
        end
        return record("polygon",{points=points,color=color},#points)
    end)
    R.define("Draw.circle",function(center,radius,color)
        if radius <= 0 then return invalid("Circle radius must be positive") end
        if state.rotation then
            local x,y=transformPoint(state.transform,center.x,center.y)
            local r=radius*state.scale
            if not (r<=1080 and math.abs(x)+r<=16384 and math.abs(y)+r<=16384) then
                return invalid("Circle outside canvas range")
            end
            return record("rect",{rect=rect(x-r,y-r,2*r,2*r),color=color,radius=r},4,nil,nil,nil,true)
        end
        if R.config.layout then
            return fill(rect(center.x-radius,center.y-radius,radius*2,radius*2),color,radius)
        end
        return record("circle",{center=center,radius=radius,color=color},1)
    end)
    R.define("Draw.arc",function(center,radius,start,sweep,color,width)
        width = width or 1
        if radius <= 0 or width <= 0 or width > 2.0*radius or sweep < -360 or sweep > 360 then
            return invalid("Invalid arc radius, sweep or thickness")
        end
        if R.config.paths then
            if sweep==0 then return end
            local segments=math.ceil(math.abs(sweep)/10)
            local vertices={}
            for i=0,segments do
                local theta=(start%360+sweep*i/segments)*math.pi/180
                vertices[i+1]=vec(center.x+radius*math.cos(theta),center.y+radius*math.sin(theta))
            end
            if math.abs(sweep)==360 then vertices[#vertices]=vertices[1] end
            return path(vertices,color,width,false)
        end
        return record("arc",{center=center,radius=radius,startDegrees=start,
            sweepDegrees=sweep,color=color,width=width},1)
    end)
    local function drawSymbol(op,name,center,size)
        if size<8 or size>256 or size*state.scale<8 or size*state.scale>256 then
            return invalid("Symbol size must be 8..256 before and after scaling")
        end
        local t=state.transform
        if state.rotation or t.a<=0 or math.abs(t.b)>1e-10 then
            return R.fail("UNSUPPORTED","Restore the unrotated transform before drawing symbols")
        end
        local x,y=center.x-size/2,center.y-size/2
        if not inRange(x,y,size,size) then return invalid("Symbol outside canvas range") end
        -- No radius field: a symbol must fit whole, even when it uses a square bounds record.
        return record(op,{name=name,rect=rect(x,y,size,size),color=rgba(255,255,255)},4)
    end
    R.define("Draw.button",function(button,center,size)
        return drawSymbol("button",button,center,size)
    end)
    R.define("Draw.blip",function(sprite,center,size)
        if #sprite~=9 or sprite:sub(1,5)~="blip." then return invalid("Invalid blip ID") end
        local index=0
        for i=6,9 do
            local digit=sprite:byte(i)-48
            if digit<0 or digit>9 then return invalid("Invalid blip ID") end
            index=index*10+digit
        end
        if index<1 or index>1609 then return invalid("Blip ID outside 0001..1609") end
        local kinds=R.config.blipKinds
        if (R.config.gameSymbols or kinds) and
            (type(kinds)~="string" or #kinds~=1609 or kinds:byte(index)~=49) then
            return R.fail("UNSUPPORTED","Only static blips can be drawn")
        end
        return drawSymbol("blip",sprite,center,size)
    end)
    R.define("Draw.image",function(texture,bounds,tint,source)
        local asset = R.get(texture,"TextureRef")
        if not asset then return R.fail("STALE_HANDLE","Texture is no longer live") end
        if R.config.textures then
            if bounds.width<=0 or bounds.height<=0 or bounds.width*state.scale>3840 or bounds.height*state.scale>2160 then
                return invalid("Invalid image size")
            end
            if state.rotation or (tint and (tint.r~=255 or tint.g~=255 or tint.b~=255))
                or (source and (source.x~=0 or source.y~=0 or source.width~=asset.width or source.height~=asset.height)) then
                return R.fail("UNSUPPORTED","Use an unrotated whole image with white tint")
            end
        end
        source = source or rect(0,0,asset.width,asset.height)
        if source.x%1 ~= 0 or source.y%1 ~= 0 or source.width%1 ~= 0 or source.height%1 ~= 0
            or source.x < 0 or source.y < 0 or source.width <= 0 or source.height <= 0
            or source.width > asset.width-source.x or source.height > asset.height-source.y then
            return invalid("Expected a positive whole-pixel crop within the image")
        end
        return record("image",{texture=asset.path,bounds=bounds,
            tint=tint or rgba(255,255,255),source=source},4,0,asset)
    end)
    local function prepareText(text,options)
        if R.config.layout then
            if #text>512 then return R.fail("LIMIT","Text exceeds 512 bytes") end
            if options and options.font then return R.fail("UNSUPPORTED") end
        end
        if #text > 2048 then return R.fail("LIMIT","Text exceeds 2048 bytes") end
        local start, parts = 1, {}
        for i=1,#text do
            local b = text:byte(i)
            if b==13 and text:byte(i+1)==10 then
                parts[#parts+1] = text:sub(start,i-1)
                start = i+1
            elseif (b<32 and b~=10) or b==127 or (b>=128 and b<160 and text:byte(i-1)==194) then
                return invalid("Unsupported control character")
            end
        end
        if start>1 then text = table.concat(parts)..text:sub(start) end
        if R.config.singleLine then
            if #text>79 then return R.fail("LIMIT","Text exceeds 79 bytes") end
            for i=1,#text do if text:byte(i)==10 then return R.fail("UNSUPPORTED") end end
            if options then
                for k in pairs(options) do if k~="size" then return R.fail("UNSUPPORTED") end end
            end
        end
        local style = R.copy(options or {})
        style.size = style.size or 24
        style.lineHeight = style.lineHeight or 1.25*style.size
        style.align,style.overflow = style.align or "left",style.overflow or "clip"
        local maxLines = R.config.layout and 8 or 32
        style.maxLines = style.maxLines or maxLines
        if style.size < 4 or style.size > 256 or style.maxLines < 1 or style.maxLines > maxLines
            or style.lineHeight < style.size or style.lineHeight > 4*style.size
            or (style.maxWidth and style.maxWidth <= 0) then
            return invalid("Invalid text size, line height or limits")
        end
        local asset
        if style.font then
            asset = R.get(style.font,"FontRef")
            if not asset then return R.fail("STALE_HANDLE","Font is no longer live") end
            style.font = asset.path
        end
        if R.config.compactHud and not R.config.layout then
            return {text=text,style=style,metrics={glyphs=utf8.len(text)}}
        end
        local metrics,lines = layoutText(text,style,R.config.layout)
        if R.config.layout then
            for _,line in ipairs(lines) do
                if #line.text>79 then return R.fail("LIMIT","Line exceeds 79 UTF-8 bytes") end
            end
        end
        return {text=text,style=style,metrics=metrics,lines=lines},nil,asset
    end
    R.define("Font.measure",function(text,style)
        if measures >= limits.measurements then return R.fail("LIMIT","Measurement budget exceeded") end
        local layout,err = prepareText(text,style)
        if err then return nil,err end
        measures = measures+1
        return layout.metrics
    end)
    -- One layout may occupy several shared slots. Check every line before the
    -- first submission and emit the same left-anchored labels on both hosts.
    local function labels(layout,position,color)
        local count,style=0,layout.style
        for _,line in ipairs(layout.lines) do
            if line.glyphs>0 then
                if not inRange(position.x+line.x,position.y+line.y,0,0) then
                    return invalid("Line outside canvas range")
                end
                count=count+1
            end
        end
        if not fits(count,0) or used.glyphs+layout.metrics.glyphs>limits.glyphs then
            return reject(count,0,layout.metrics.glyphs)
        end
        for _,line in ipairs(layout.lines) do
            if line.glyphs>0 then
                local item={text=line.text,color=color,position=vec(position.x+line.x,position.y+line.y),
                    style={size=style.size,align=style.align,overflow="clip",maxLines=1,lineHeight=style.lineHeight}}
                if R.config.compactHud and style.align~="left" then
                    item.boxWidth=line.width
                    item.anchor=style.align=="center" and 1 or 2
                end
                if not R.config.compactHud then
                    item.metrics={width=line.width,height=style.lineHeight,baseline=layout.metrics.baseline,
                        lines=1,glyphs=line.glyphs,truncated=false}
                    item.lines={{text=line.text,x=0,y=0,width=line.width,glyphs=line.glyphs}}
                end
                record("text",item,0,line.glyphs,nil,line.width)
            end
        end
    end
    R.define("Draw.text",function(text,position,color,style)
        if state.rotation then return R.fail("UNSUPPORTED","Restore the unrotated transform before drawing text") end
        local layout,err,asset = prepareText(text,style)
        if err then return nil,err end
        if R.config.canvas then
            local size=layout.style.size*state.scale
            if size<4 or size>256 or not inRange(position.x,position.y,0,0) then
                return invalid("Transformed text outside canvas range")
            end
        end
        if R.config.layout then return labels(layout,position,color) end
        layout.position,layout.color = position,color
        return record("text",layout,0,layout.metrics.glyphs,asset)
    end)
    if R.config.noticeDraw then R.config.noticeDraw(R,reset,cells) end
end

local labels = {
    cross="Cross", circle="Circle", square="Square", triangle="Triangle",
    dpadUp="D-pad Up",dpadRight="D-pad Right",dpadDown="D-pad Down",dpadLeft="D-pad Left",
    l1="L1",r1="R1",l2="L2",r2="R2",l3="L3",r3="R3",touchpad="Touchpad"
}
-- Simulated instances sharing the same owners table dispatch one tick each
-- per sample. Keep the route stable even if a callback releases it early.
local groups=setmetatable and setmetatable({},{__mode="k"})
local function simulatedFocus(R)
    local owners=R.config.owners
    local group=groups[owners]
    if not group then group={} groups[owners]=group end
    local id={}
    R.hook("beforeTick",function()
        if R.time~=group.time or group.seen[id] then
            group.time,group.seen,group.route=R.time,{},group.owner
        end
        group.seen[id]=true
        R.snapshot.focusTaken=group.route~=nil and group.route~=id
    end)
    return function(mode)
        if mode==1 and not group.owner and (not group.route or group.route==id) then
            group.owner=id
            return true
        elseif mode==2 then return group.owner==id and group.route==id
        elseif mode==0 and group.owner==id then group.owner=nil return true end
        return false
    end
end
local function installInput(R)
    local route=R.config.focusRoute
    if not route and R.config.simulated and groups then route=simulatedFocus(R) end
    local routed, focus, lease = false,false,nil
    -- Fixed menu clicks only. No sound names or free-running playback.
    local clicks={dpadUp=3,dpadDown=3,cross=4,circle=5,dpadLeft=6,dpadRight=6}
    local sounds,lastClick=false,nil
    local function feedback(button,hit)
        if hit and focus and sounds and clicks[button] and lastClick~=R.time then
            lastClick=R.time
            route(clicks[button])
        end
        return hit
    end
    local samples, sticks, triggers = {},{},{}
    local function disconnect()
        if lease then R.release(lease) end
        routed,focus,samples = false,false,{}
    end
    local function controller()
        local input = R.snapshot.input
        if type(input) == "table" then return input end
        return {}
    end
    local function connected()
        return R.grants["input.read"] and controller().available ~= false
    end
    R.hook("grants",function()
        if not R.grants["input.read"] then disconnect()
        elseif not R.grants["input.focus"] and lease then R.release(lease) end
    end)
    R.hook("suspend",disconnect)
    R.hook("stop",disconnect)
    R.hook("beforeTick",function()
        if R.snapshot.inputReset or not connected() or (lease and route and not route(2)) then
            disconnect()
        end
    end)
    local function axis(value)
        if not R.finite(value) then return 0 end
        return min(1,max(-1,value))
    end
    R.hook("tick",function()
        local input = controller()
        focus = lease ~= nil and R.active(lease)
        local taken = R.snapshot.focusTaken or R.config.owners["input.focus"]
        if not connected() or (taken and not focus) then
            routed,samples = false,{}
            return
        end
        local buttons = type(input.buttons) == "table" and input.buttons or {}
        for _, name in ipairs({"left","right"}) do
            local raw = type(input[name]) == "table" and input[name] or {}
            sticks[name] = vec(axis(raw.x),axis(raw.y))
        end
        for name in pairs(labels) do
            local previous = samples[name] or {}
            local raw = buttons[name] == true
            if name == "l2" or name == "r2" then
                local value = input[name]
                if value == nil then value = raw and 1 or 0 end
                triggers[name] = max(0,axis(value))
                raw = triggers[name] >= 0.55 or (previous.raw == true and triggers[name] > 0.45)
            end
            -- Suppress a physically held button at first connection or reroute.
            local blocked = raw and (not routed or previous.blocked == true)
            local held = raw and not blocked
            local started = held and previous.held and previous.started or R.time
            previous.pressed = held and not previous.held
            previous.released = not held and previous.held == true
            previous.last,previous.elapsed = previous.elapsed or 0,floor(R.time-started)
            previous.raw,previous.blocked,previous.held,previous.started = raw,blocked,held,started
            samples[name] = previous
        end
        routed = true
    end)
    R.define("Input.available",function() return routed end)
    R.define("Input.label",function(button) return labels[button] end)
    for _,field in ipairs({"held","pressed","released"}) do
        R.define("Input."..field,function(button,whileUp)
            -- A held button is suppressed on first routing. It is still physically down.
            if field=="released" and whileUp then return routed and not samples[button].raw end
            local hit=routed and samples[button][field] or false
            if field=="pressed" then return feedback(button,hit) end
            return hit
        end)
    end
    R.define("Input.heldMs",function(button)
        return routed and samples[button].elapsed or 0
    end)
    R.define("Input.repeatPressed",function(button,delay,interval)
        delay,interval = delay or 350,interval or 90
        if delay < 100 or delay > 2000 or interval < 33 or interval > 1000 then
            return R.fail("INVALID_ARGUMENT","Invalid repeat delay or interval")
        end
        if not routed then return false end
        local s = samples[button]
        return feedback(button,s.pressed or (s.held and s.elapsed >= delay
            and floor((s.elapsed-delay)/interval) > floor((s.last-delay)/interval)))
    end)
    R.define("Input.stick",function(stick,deadZone)
        deadZone = deadZone or 0.15
        if deadZone < 0 or deadZone > 0.95 then return R.fail("INVALID_ARGUMENT","Dead zone outside 0..0.95") end
        if not routed then return vec(0,0) end
        local s = sticks[stick]
        local length = math.sqrt(s.x*s.x+s.y*s.y)
        if length <= deadZone then return vec(0,0) end
        local scale = (min(length,1)-deadZone)/((1-deadZone)*length)
        return vec(s.x*scale,s.y*scale)
    end)
    R.define("Input.trigger",function(trigger) return routed and triggers[trigger] or 0 end)
    R.define("Input.focused",function() return focus and lease~=nil and R.active(lease) end)
    R.define("Input.focus",function(options)
        if not connected() and not R.snapshot.focusTaken then return R.fail("NOT_READY","Controller unavailable") end
        -- Reserve now, confirm on the next sample. A losing request never
        -- releases a winner, even if both requests came from the same mod.
        local play=options and options.sounds==true or false
        local capture=options and options.capture==true or false
        local reserved=route and route(1,capture,play)
        local function drop()
            if reserved then route(0) reserved=false end
        end
        local task,err=R.task(function()
            if not reserved then return R.fail("CONFLICT") end
            if R.snapshot.inputReset then return R.fail("CANCELLED") end
            if not connected() then return R.fail("NOT_READY","Controller unavailable") end
            if not route(2) then return R.fail("CANCELLED") end
            local granted,err = R.lease("input.focus",function() lease=nil sounds=false drop() end)
            if granted then lease = granted sounds=play end
            return granted,err
        end,drop)
        if not task then drop() end
        return task,err
    end)
end

return function(R)
    installPure(R)
    installAssets(R,R.config.limits.draw)
    installGraphics(R,R.config.limits.draw)
    installInput(R)
end
