# Unreleased — Enhanced startup dependency fix

- Separate oxmysql and the ESX framework from the other resource categories.
- Remove mapmanager; use runtime chat and the Cfx spawn manager.
- Declare missing direct-import dependencies in nine ESX core manifests.
- Load the ESX imports before the progress bar script.
- Add the scoped remove_ace permission to the private config example.
- Preserve both ESX cache modules and the pinned upstream versions.
- Keep add-ons opt-in; HUD asset conversion and runtime acceptance tests remain outstanding.

# v0.1.0-alpha (starter)

- Build an AMP-compatible resource tree from upstream sources.
- Record Git commits and the oxmysql release archive digest.
- Include a default-deny development admission resource and private config example.
- Stage ESX add-ons without starting them. No Enhanced runtime certification.
