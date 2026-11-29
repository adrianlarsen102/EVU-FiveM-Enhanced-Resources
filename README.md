# EVU FiveM Enhanced Resources — v0.1.0-alpha

Experimental ESX distribution for the regular AMP FiveM Enhanced runtime. AMP manages the runtime; a Git repository supplies resources. No txAdmin recipe execution is required. The starter is **not** a ready-to-clone resource tree until the builder has downloaded dependencies. No FXServer runtime is bundled.

## Build (Linux, macOS or Windows with Git and Python 3.10+)

Extract the starter. Run from its root:

```sh
python3 scripts/build.py ../EVU-FiveM-Enhanced-Resources
```

On Windows use `py -3` instead of `python3` if necessary. The builder requires internet access and Git. It resolves the official recipe's upstream branch heads once, downloads oxmysql v2.14.3, records commits and a SHA-256 digest, and writes only a new output folder. To reproduce later use `--lock /path/to/versions.lock.json`. A failed build leaves no output directory. No server files or database are changed.

The build includes ESX core, add-ons (not enabled by default), the Cfx spawn manager, pma-voice, oxmysql, SQL and local admission control. It excludes mapmanager (incompatible with ESX), legacy maps, the basic gamemode, the archived Cfx chat and bob74_ipl to reduce initial compatibility risks. The tested Enhanced runtime supplies system chat; hardcap is not required by this startup list. Review any add-on that requires these excluded resources. No ox_inventory/ox_target substitutions in the baseline.

## Publish

Review THIRD_PARTY.md, the generated resource tree, licenses and the lock file. Do not publish credentials, live config, personal identifiers, logs, database dumps or paid assets. After review, create a new GitHub repo (public only if necessary for AMP's custom URL feature), and push the *built* folder, not this unbuilt starter. With GitHub CLI authenticated, from the built folder:

```sh
git init -b main
git add .
git diff --cached --stat
git commit -m 'Initial EVU Enhanced resource distribution'
gh repo create EVU-FiveM-Enhanced-Resources --public --source=. --remote=origin --push
```

The final command creates a public repository. Run it only after review. If you already created a repo, add its remote instead and push to main (do not force push). Keep private custom assets in a separate deployment channel.

## AMP deployment

1. Check that the installed Enhanced template exposes Resource GitHub Repo and Custom Repo URL. The standard AMP template requires a public main/master repo URL ending in `.git`; Enhanced behavior is not verified here.
2. Keep game access restricted at the firewall/VPN during setup. Admin-only mode supplied by txAdmin may not apply once txAdmin is disabled. Save AMP settings and back up server-data and the database. Stop the instance. Use a reversible rename/backup rather than deleting server-data outright. Select the new repo and run AMP's update; check the resulting `server-data/resources` tree.
3. Keep license, endpoints, OneSync, game build and database settings in AMP or a local private config. The AMP-generated server.cfg can overwrite manual changes. Use AMP's supported extra-settings and resource-list fields; remove conflicting default `ensure` entries (especially basic-gamemode). Do not force an old Legacy build on Enhanced. Set OneSync as required by ESX. Verify that AMP executes the resource config from server-data; otherwise enter its settings in the UI.
4. Before resource startup, load private database connection and ACE configuration (see config/private.example.cfg). In AMP Starting Resources, replace the old list with the resource commands in config/resources.cfg, or use `exec config/resources.cfg` only if AMP executes it relative to server-data. Do not combine individual startup commands and their category. Use the existing reachable DB endpoint inside the container; do not expose MariaDB to the Internet. Review and import database/legacy.sql into a new empty database only if needed. Never run database initialization automatically on updates.
5. Verify the evu_access resource starts and that unapproved players cannot connect, then verify approved access. The ACE is default deny, but only while the resource is running; keep network restrictions until tested. This is admission control only, not a full replacement for txAdmin management. No administrative identifiers are included.
6. Test connection with an Enhanced client, ESX startup, character creation, persistence, inventory, voice, and logs. Enable add-ons individually only after reviewing dependencies and SQL. Keep access restrictions until acceptance tests pass.

## Resource categories and startup order

The deployment separates the database ([database]), ESX framework ([framework]), core UI/player resources ([core]), voice ([standalone]), and optional add-ons ([esx_addons]). System chat is supplied by the runtime. Start esx_lib and es_extended explicitly in that order; do not also start [framework]. Other categories start once. Add-ons remain opt-in until tested. The builder applies direct-import dependency fixes to nine core manifests and checks for both cache modules. The deprecated HUD minimap texture is not converted; test the HUD on Enhanced and convert assets separately if needed.

## Updates and rollback

Build a new candidate in a separate folder. Inspect the lock changes, review upstream code/licenses, test on an isolated or admin-only instance, and promote a reviewed commit. Use version tags and keep pre-update backups of resources, local configs and database. Rollback requires the matching database schema; do not blindly restore over live player data. AMP may pull the default branch, so tags alone do not pin its updates.

## Current limitations

No upstream downloads or FiveM runtime test were performed in the preparation environment. First-build branch heads and exact release-archive contents must be verified. No claims of compatibility certification or GDPR compliance are made. Limit player data collection and retention, and keep player identifiers and logs private. Confirm AMP Enhanced template behavior before deployment.
