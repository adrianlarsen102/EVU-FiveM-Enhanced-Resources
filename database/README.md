# Database

The builder copies the initial `legacy.sql` from the selected ESX core commit. Review it before import. Some add-ons may require separate SQL files. Do not import over existing player data. Back up the existing database, use a dedicated database and restricted user, and apply schema changes separately from game server updates. Keep passwords and dumps outside Git. Use an interactive password prompt, not a password on the command line.
