-- Project one observation into the public catalog. Never extrapolate between ticks.
return function(catalog)
    local known={}
    for _,entry in ipairs(catalog) do
        if entry.kind=="animation" then known[entry.id]=true end
    end
    return function(sample,layer)
        if layer~="fullBody" or type(sample)~="table" or not known[sample.clip] then return nil end
        local progress,rate=sample.progress,sample.rate
        if type(progress)~="number" or not (progress>=0 and progress<=1) or
            type(rate)~="number" or not (rate>=0.25 and rate<=2) or type(sample.looping)~="boolean" then
            return nil
        end
        return {clip=sample.clip,progress=progress,rate=rate,looping=sample.looping}
    end
end
