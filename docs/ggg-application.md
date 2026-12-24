# GGG OAuth application — draft

**Status:** not submitted. GGG's developer docs (checked 2026-12-23) say: *"We are currently unable to process
new applications."* Recheck https://www.pathofexile.com/developer/docs and submit through
**Manage applications** in your pathofexile.com profile when it reopens.

---

## Application details

| Field | Value |
|---|---|
| Application name | PoE2 Build Companion |
| Client type | **Public** (desktop tool, runs on the user's own computer, no server) |
| Grant type | Authorization Code with PKCE (S256) |
| Redirect URI | `http://127.0.0.1:8650/callback` *(pick a free local port; must match exactly)* |
| Scopes | `account:profile`, `account:characters` |
| Realm | `poe2` |
| Contact | *(the email you want on the application — not filled in here)* |
| Commercial | No. Free, personal, open-source tool |

## Description (paste into the form)

PoE2 Build Companion is a free, open-source desktop tool for analysing a player's own Path of Exile 2
character. With the player's permission it reads their character (equipment, skills, passives) through the
`account:characters` scope and shows a dashboard of defences, resistances and damage, with suggestions on
where the build is weakest. Calculations use the open-source Path of Building engine locally.

It only reads data for the player who authorised it. It does not touch the game client or game files,
automate anything in game, access stashes or trade, or store credentials in its code. Tokens stay on the
user's machine.

Requests: the character is fetched when the player clicks refresh, or at most every few minutes while
the dashboard is open. The tool honours `X-Rate-Limit-*` and `Retry-After` headers and stops polling on any
4xx response.

## Compliance checklist (from GGG's docs)

- [ ] User-Agent on every request: `OAuth <clientId>/<version> (contact: <email>)`
- [ ] Show the notice: *"This product isn't affiliated with or endorsed by Grinding Gear Games in any way."*
- [ ] No client secret or tokens in the repo or in any distributed file
- [ ] One product per registered application
- [ ] Parse rate-limit headers; back off on `Retry-After`; avoid repeated 4xx errors
- [ ] Public client tokens: access 10 hours, refresh 7 days, so the user re-authorises after a week idle
- [ ] Never interact with the game client or game files
