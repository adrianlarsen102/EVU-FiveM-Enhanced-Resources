local intervalMs = 20000
local endpoint = GetConvar('evu_telemetry_endpoint', 'https://www.evulotionary.dk/api/fivem/players')
local reportingKey = GetConvar('evu_telemetry_key', '')
local siteToken = GetConvar('evu_telemetry_site_access_token', '')

local function log(message)
    print('[evu_telemetry] ' .. message)
end

local origin = endpoint:match('^https://([^/]+)/api/fivem/players$')
if not origin or not (origin:match('^[%w.%-]+$') or origin:match('^[%w.%-]+:%d+$')) then
    log('Set evu_telemetry_endpoint to an HTTPS URL ending in /api/fivem/players.')
    return
end

if #reportingKey ~= 68 or not reportingKey:match('^evu_[0-9a-f]+$') then
    log('Set evu_telemetry_key using the key for this server in EVU Network’s Live counts settings.')
    return
end

local headers = { ['Content-Type'] = 'application/json', ['X-EVU-FiveM-Key'] = reportingKey }
if siteToken ~= '' then
    headers['OAI-Sites-Authorization'] = 'Bearer ' .. siteToken
end

local pending = false
local lastStatus

local function report()
    if pending then return end

    local payload = { players = #GetPlayers() }
    local capacity = GetConvarInt('sv_maxclients', 0)
    if capacity > 0 then payload.capacity = capacity end

    pending = true
    PerformHttpRequest(endpoint, function(status)
        pending = false
        if status == lastStatus then return end
        lastStatus = status
        if status == 204 then
            log('Live player reporting is active.')
        elseif status == 401 or status == 403 then
            log(('EVU Network returned HTTP %d. Check this server’s reporting key and site access.'):format(status))
        else
            log(('Report failed (HTTP %s). Check the endpoint and connection. Will retry.'):format(tostring(status)))
        end
    end, 'POST', json.encode(payload), headers, { followLocation = false })
end

CreateThread(function()
    while true do
        report()
        Wait(intervalMs)
    end
end)
