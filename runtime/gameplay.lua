-- Shared typed gameplay dispatch. A host installs a private R.gameplay adapter before this
-- chunk. No adapter means no advertised gameplay operations. All names still go through
-- R.define for contract validation, phase checks, support discovery and grant enforcement.
return function(R)
    local adapter = R.gameplay
    if not adapter then return end
    if R.config.installStatus then R.config.installStatus(R,adapter.reads) end
    if R.config.installNotices then R.config.installNotices(R,adapter.commands) end
    for name, observe in pairs(adapter.reads) do
        R.define(name, function(...)
            local value, err = observe(...)
            if err then return nil,err end
            return R.copy(value),nil
        end)
    end
    for name, prepare in pairs(adapter.commands) do
        R.define(name, function(...)
            -- prepare may inspect the stable snapshot and reserve capacity. Only poll can
            -- commit. On acceptance core owns cancellation, including timeout and stop.
            local job, err = prepare(R.copy({...}))
            if not job then return nil,err end
            local task, rejected = R.task(job.poll, job.cancel, job.timeoutMs)
            if not task then
                if job.cancel then job.cancel() end
                return nil,rejected
            end
            return task,nil
        end)
    end
end

