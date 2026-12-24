#!/usr/bin/env bash
# Weekly check: has GGG reopened OAuth application registration?
# Pops up a desktop notification only when the "unable to process" line is gone.
set -u
URL="https://www.pathofexile.com/developer/docs"
CLOSED="unable to process new applications"
LOG="$HOME/.local/state/poe2-companion/ggg-check.log"
mkdir -p "$(dirname "$LOG")"

page=$(curl -sL --max-time 30 -A "Mozilla/5.0 (X11; Linux x86_64)" "$URL")
stamp=$(date '+%F %T')

if ! grep -q "Registering your Application" <<<"$page"; then
    echo "$stamp  could not read the page (site down or blocked) — no change assumed" >> "$LOG"
    exit 0
fi

if grep -qi "$CLOSED" <<<"$page"; then
    echo "$stamp  still closed" >> "$LOG"
else
    echo "$stamp  OPEN — registration text changed" >> "$LOG"
    notify-send -u critical "GGG developer registration may be open" \
        "Check $URL — the draft is in ~/Projects/PoE2 Build Companion/docs/ggg-application.md"
fi
