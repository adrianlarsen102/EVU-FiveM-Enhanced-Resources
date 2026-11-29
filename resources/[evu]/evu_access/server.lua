-- Default deny while the server is under development. Not a replacement for firewall rules.
AddEventHandler('playerConnecting', function(_, setKickReason)
    if GetConvar('evu_admin_only', '1') ~= '0' and not IsPlayerAceAllowed(source, 'evu.connect') then
        setKickReason('Server maintenance: administrator access only.')
        CancelEvent()
    end
end)
