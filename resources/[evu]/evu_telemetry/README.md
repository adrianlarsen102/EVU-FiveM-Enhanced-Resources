# EVU Network FiveM telemetry

This server-side resource works with FXServer on QBCore and ESX. It reports the number of connected players and `sv_maxclients` every 20 seconds. It collects no player names, account identifiers, or IP addresses.

1. In the EVU Network website, go to **Staff panel → Live counts → Connect a FiveM server**. Generate the key for the matching QBCore or ESX listing. Each server needs its own key.
2. Keep the `evu_telemetry` directory intact and copy it into that server’s `resources` directory.
3. Copy the configuration shown by the website into that server’s `server.cfg`. The configuration should use `set` for the key, which keeps it server-side. Keep the configuration private.

   ```cfg
   set evu_telemetry_endpoint "https://www.evulotionary.dk/api/fivem/players"
   set evu_telemetry_key "REPLACE_WITH_THIS_SERVERS_REPORTING_KEY"
   ensure evu_telemetry
   ```

4. The resource starts with the next server restart. To load it without a full restart, put the three lines in a private `evu-telemetry.cfg` beside `server.cfg`, and put `exec evu-telemetry.cfg` in `server.cfg` in place of the three lines. From the server console, run `refresh` and then `exec evu-telemetry.cfg`. For a key rotation, update the private configuration and re-execute it. The `ensure` command starts or restarts the resource.
5. Confirm that the console prints `Live player reporting is active.` and that the matching listing is reporting in **Live counts**. The website marks the data stale after 75 seconds without a report. Add the listing’s public join address under **Staff panel → Servers** so players can join.

If your EVU Site is private, set `evu_telemetry_site_access_token` as an additional server-only convar before `ensure evu_telemetry`, using the Sites service-access token. The endpoint must be the final HTTPS URL, since the resource does not follow redirects when sending its credentials.
