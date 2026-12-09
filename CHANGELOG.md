# Changelog

## [0.7.12] - 2026-12-09 (own-computation notice in hero)

### Changed
- Hero lede now states explicitly that scores, labels and verdicts shown are
  computed by GapWatch from CoinGecko market data and are GapWatch's own,
  not CoinGecko fields or ratings (Long Tail Builder Kit KIT.md section 5:
  "Any scores, labels or trading decisions you compute are yours, not
  Coingecko fields. Say so in the UI."). The footer notice from v0.7.11
  stays. No data, metrics or layout changes beyond this one sentence.

## [0.7.11] - 2026-12-09 (explicit own-computation notice)

### Changed
- Footer now states explicitly that gap metrics, closure statistics and alert
  labels are computed by GapWatch from CoinGecko API data and are not
  CoinGecko API fields (previously only implied by the hero copy), following
  the practice the Long Tail Builder Kit trading recipe models.

## [0.7.10] - 2026-12-09 (audit fix N1 + live refresh)

### Fixed
- Alert log refresh bug (audit finding N1): when an alert record for an asset
  and reference session already existed, update_live.py refreshed only
  last_seen and corrected_gap_pct. raw_gap_pct (and reserve_usd,
  session_status) stayed at the values from the first fire, so alerts.json
  drifted from live.json (e.g. MSFT raw 1.019 vs live 2.545 on 2026-12-08).
  Re-fires now update all current-state fields; raw_gap_pct in alerts.json
  matches live.json again.
- Refreshed data/live.json + data/alerts.json with current CoinGecko prices
  (audit finding F2: live snapshot was from 2026-12-08T21:14Z).

## [0.7.9] - 2026-12-09 (Closing Bell, session 2026-12-08)

First valid bell. Snapshot built 21:15:09 UTC (after the 21:00 UTC close),
5 assets, largest corrected gap MSFT +2.436%; SHA-256 posted as a devnet memo.
The 2026-12-08 misfire entry (empty snapshot bug, v0.7.2) is marked superseded
and kept visible in the log.

### Fixed
- Bell tab now says bells are sent manually at each close; automation is
  post-hackathon work

## [0.7.8] - 2026-12-08 (late night, post-v0.7.7 re-audit)

Both reviewers re-audited v0.7.7 (8.1/10). Four findings, all verified in code,
all fixed. Version note: v0.7.4 and v0.7.6 were reserved for bell releases that
kept getting preempted by review rounds; from here tags are sequential - this is
v0.7.8, and tomorrow's bell release will be v0.7.9.

### Fixed
- README line 18 had a literal "\n\n" that swallowed the "How CoinGecko API is
  used" heading
- README intro no longer says "live and historically" (snapshots and history)
- fetch_av.py is now import-safe: the fetch loop runs under __main__, so tests
  import the module instead of exec'ing a slice of its source (brittleness fix)
- renderBell: firstReal.date and the truncated hash now go through esc()

## [0.7.7] - 2026-12-08 (late night, third re-audit pass)

Fourth external review round (both reviewers re-audited v0.7.5; all findings Low).
Verified per claim against code before fixing. Tag v0.7.4 was skipped (numbering
reserved for the bell release, which moved to v0.7.8).

### Fixed
- Last raw interpolation: asset symbol in the live-chart SVG label now esc()'d
- Bell log: esc() on the entry date (text, data-date, element id)
- og:description no longer says "Measured live" (matches the meta description)
- README CSP note now covers card.html (unsafe-inline scripts, inline renderer)
  and the Google Fonts origins
- fetch_av load_key: strips before checks, rejects whitespace-only keys and
  unexpected formats, refactored to be testable (injectable env/argv/path)
- README documents the test command (stdlib unittest, no pytest)
- New tests/test_fetch_av.py: 8 tests for load_key (env, keyfile, .env, missing,
  whitespace, bad format) - 21/21 pass
- Evidence "plausible" block: "around or above 1.0 in point estimates; bootstrap
  intervals include 1.0 for NVDA and CRCL" (matches backtest_results.json)
- backtest.py: comment that net_edge_bp is gap size after cost, an upper bound
  on opportunity, not a realized return

## [0.7.5] - 2026-12-08 (night, second re-audit pass)

Third external review round (both reviewers re-audited v0.7.3). Every finding was
verified against code and data before fixing; invalid ones were not changed.

### Fixed
- tests/test_engine.py: last hardcoded home path removed (derives from __file__)
- Bell log: misfire rows no longer carry the green "memo" badge
- verifyBell: a failed chain read no longer shows green "verified" styling -
  it now reports "unverified: hash matches the bell log, chain read unavailable"
  in warn styling (honesty fix)
- esc() on the last raw interpolations: heatmap row labels and cell titles,
  explorer href in the bell log
- "LIVE SIGNAL" kicker renamed "TOP OF SNAPSHOT"; meta description no longer
  says "live"
- Evidence "plausible" block calibrated to the numbers: closure above 1.0 for
  the three single stocks, weaker for SPY (0.93) and MSFT (0.79), n small
- Share card numbers now labeled "CORRECTED GAP VS NYSE LAST CLOSE"
- fetch_av validates keys from the keyfile argument and .env (empty = clear error)
- requirements.txt: notes that tests are stdlib unittest (no pytest), pins have
  no hashes and transitive deps float - bell-sender-only packages
- README: documents the meta-CSP limits and that snapshots/bells are currently
  manual (hourly, one bell per close); venue note discloses share rounding

### Not changed (reviewed, rejected)
- Commit author metadata: the persona name + GitHub noreply is intended
- pytest added to requirements: not needed, tests use stdlib unittest
- Lockfile/hashes: accepted risk for a devnet-only sender, documented instead

## [0.7.3] - 2026-12-08 (late night)

Second external review pass (re-audits by the same two reviewers). All verified
findings fixed; counts below are exact, not "all fixed".

### Fixed
- Remaining `~/gapwatch-solana` hardcodes removed: OUT dirs in fetch_minutes,
  run_backtest, fetch_prices, update_live, fetch_venues now derive from __file__
  (v0.7.2 had only fixed the sys.path inserts)
- Bell header: misfires no longer counted as "bells posted" (separate misfires
  tile); "first bell" now shows the oldest real bell, not the newest entry
- Bell log renders most recent first, matching its kicker
- web-alt/ removed (stale alternate design that loaded Chart.js from a CDN
  without SRI or CSP)
- card.html: esc() on symbol, .catch on fetch, CSP meta added
- esc() on the remaining app.js sinks: ticker, signal line, alert rows
- "LIVE" wording replaced with "hourly snapshot" where the data is an hourly
  snapshot (hero eyebrow, live-card kicker)
- Venue table: share denominator stated ("split across the N pools listed")
- Countdown text now updates under prefers-reduced-motion (it is text, not
  animation); share card has a fallback row when the snapshot is unavailable
- .env.example now documents both keys with placeholders; fetch_av accepts
  ALPHAVANTAGE_API_KEY env var or a keyfile argument, not only .env
- Backtest skips events whose token price at close is stale (>2h), matching the
  existing pre-open check (rerun: aggregates unchanged)
- requirements.txt pins exact versions (solana 0.38.0, solders 0.27.1)
- Tab router reacts to hash changes (back/forward switches tabs)
- Mobile tab strip scrolls the active tab into view
- Alert outcomes read "evaluates at the next NYSE open" instead of a bare
  "awaiting evaluation"
- Evidence section gains the two honesty blocks: "Why the number is plausible"
  and "Where it can go wrong"

### Changed
- Hero tiles get an explicit asset caption ("backtest tiles: SYM")
- v0.7.2 changelog entry corrected: it claimed Evidence copy that was not in
  the code; that claim is removed and the copy is actually added here
- CSP meta-tag limits (frame-ancestors, report-uri) documented in a comment

## [0.7.2] - 2026-12-08 (night)

External review pass (two independent code reviewers). 20 findings verified against
code and data, all fixed.

### Fixed
- closing_bell.py: snapshot built from live data (gaps are live-vs-close); builder
  injectable for tests; dedupe/superseded flags in bells.json; 2026-12-08 entry
  marked misfire (empty-snapshot bug) with an on-site note
- data_gate.py: removed `or True` so the staleness gate actually gates
- update_live.py: --set open computed from the current time; fetch_venues.py merges
  into live.json (read-modify-write) instead of clobbering
- session_calendar.py: 2026-06-19 (Juneteenth) added (Python and JS calendars)
- Bell verify: recomputes SHA-256, checks the bells.json log, and reads the
  on-chain memo via public devnet RPC from the browser; commit ref removed from
  bell copy (irrelevant to the hash)
- boot() wrapped in try/catch with an error banner; price age measured from
  price_ts, not the candle bucket; scroll 'instant' for reduced-motion/snapshot
- XSS hardening: esc() applied to venue table rows and dynamic symbol values

### Changed
- Tiles relabeled: "median closure ratio", "median gap size after cost"; hero note
  ties gap-after-cost to backtest stats (opportunity, not realized return);
  README limits section now states the simplified realized model has a negative
  median in the current window
- Chart: dashed level labeled "adj. NYSE close"; board subtitle shows snapshot UTC
- Alert note now says the log is market-wide; bell entry for 2026-12-08 shows a
  misfire badge; Alpha Vantage named in README (with terms note)
- Chart.js vendored (web/vendor/) + CSP meta tag - no CDN dependency
- Mobile: sticky-tab scroll-margin, table scroll hint, NYSE pill wraps
- Scripts derive the repo root from their own path; .gitignore excludes keypairs

### Added
- tests/test_closing_bell.py (3 tests); 13/13 pass

## [0.7.1] - 2026-12-08
### Fixed
- Tab router: a smooth scrollTo left a blank page when the URL hash was #board under reduced-motion/headless browsers; scrolling is now instant for reduced-motion users and smooth otherwise.
- Honest stat labels: hero and Evidence tiles said "gaps measured" / "events (n)" while showing the usable-event count (n_usable); labels now read "usable gaps (n)" / "usable events (n)".
### Changed
- New brand mark (Session Ring, picked by the project owner): lime ring = the 24/7 token, gray arc = NYSE hours, the missing arc is the gap. Applied to favicon, top bar and share card.

## [0.7.0] - 2026-12-08
### Added
- Full web redesign (new layout, brand identity, dot-grid texture, custom icons, motion):
  - Hero 2-col grid with live card (48h hourly chart vs NYSE last close, corrected gap, 4 stat tiles).
  - LIVE SIGNAL gauge, sparkline column, 5x14 closure heatmap, branded section headers (01-05).
  - Alert Log tab (data/alerts.json via update_live.py; deduped per asset + reference session, outcomes filled from the backtest).
  - Scatter gap-vs-closure and Gap Replay (data/replay.json; animated SVG, verdict badges).
  - Share card generator (web/card.html -> web/share/card-latest.png, 1200x630) + OG/Twitter meta tags for link previews.
  - Bell verifier: recomputes the SHA-256 on-device from the repo snapshot and compares it with the notarized memo.
  - Closing Bell tab enriched: 3-step notarization explainer, bell stats, hero mini on non-board tabs.
- Live NYSE session countdown (top bar + live card): JS port of the session calendar (holidays, early closes, America/New_York), ticks every second.
- Honest Context panel under Venue Forensics: Solana DEX pools are only the onchain slice; shown shares are the split among verified pools, not global market share.
- pipeline/make_replay.py: builds data/replay.json replay events from the backtest results.

## [0.1.0] - 2026-12-08
### Added
- Data gate pipeline: RWA discovery, contract-verified pool selection, liquidity/trades/OHLCV checks. Universe: NVDA, TSLA, CRCL, SPY, MSFT (xStocks on Solana).
- NYSE session calendar (holidays, early closes, overnight/weekend/holiday classification).
- Gap-closure backtest engine: premium baseline, corrected gaps, signed closure ratio + categories, bootstrap CIs, cost haircut, event buckets. Unit tests.
- Fetchers: pool hourly OHLCV (paged), reference daily closes (compact), venue panel snapshot.
- Web UI: Gap Board, asset detail (verdict, stats, timeline, categories, venue panel), Closing Bell tab.
- First full backtest results (Jul-Dec 2026 window).

## [0.2.0] - 2026-12-08
### Added
- Issuer multipliers verified against the official xStocks API (current + full history per asset, cached in data/raw/mult_history_*.json). Backtest engine applies the per-event multiplier at close (pre-first-node uses earliest previousMultiplier).
- Minute-precision pass: minute OHLCV fetched around every event's t_pre (1h before next open); backtest uses the minute candle when within 30 min of t_pre, hourly fallback otherwise.
- README: product overview, CoinGecko API usage, Solana usage, setup, honest limits.
### Changed
- Backtest results re-run with multipliers + minute-precision t_pre. Conclusion unchanged: NVDA/TSLA/CRCL show weekend gaps closing at the next open; SPY/MSFT do not clear costs.

## [0.3.0] - 2026-12-08
### Added
- Closing Bell module: canonical daily snapshot (assets, largest corrected gap, SHA-256), signed memo transaction on Solana devnet. First bell sent and finalized on-chain.
- Devnet wallet funded (5 SOL, Solana Foundation faucet, GitHub-verified).

## [0.4.0] - 2026-12-08
### Added
- update_live.py: live.json now carries current price, raw gap, baseline premium (median of last 20 session closes), corrected gap per asset - same log-space math as the backtest - plus venue 24h volume shares, share-denominator note, and single-point-of-failure badge (top pool >= 80% of listed volume).

## [0.4.1] - 2026-12-08
### Added
- data/bells.json feed for the Closing Bell tab; closing_bell.py appends each sent bell. First bell (2026-12-08) recorded.
### Fixed
- Gap Board ranks by live corrected gap (was: last backtest event); raw gap and baseline premium shown from the live snapshot.
- Venue panel uses snapshot volume shares and the 80% SPOF rule.
### Changed
- GitHub Pages enabled (main branch, root): live demo at /gapwatch-solana/web/.

## [0.4.2] - 2026-12-08
### Fixed
- Link color readable on the dark theme (bell explorer links).

## [0.4.3] - 2026-12-08
### Added
- tests/test_engine.py: 10 unit tests - session calendar (bounds, weekend, holiday, event types), closure categories (matched/undershoot/overshoot/opposite on synthetic events), multiplier application.

## [0.4.4] - 2026-12-08
### Added
- README: live demo link (GitHub Pages) + two screenshots (Gap Board/asset detail, Closing Bell).

## [0.5.0] - 2026-12-08
### Added
- requirements.txt (stdlib pipeline; solana/solders for the bell sender).
### Fixed
- All pipeline scripts now read COINGECKO_API_KEY from .env or the environment (keyfile path still accepted) - README setup steps now run as written. Verified update_live.py end-to-end from .env.

## [0.6.0] - 2026-12-08
### Added
- Alert flag per asset in data/live.json (|corrected gap| >= 0.5% and venue reserve >= $50k) with an "alert" badge on the Gap Board - the usual premium is not an alert; alerts need a liquidity floor.

## [0.6.1] - 2026-12-08
### Fixed
- Asset Detail tab was a no-op (identical to Gap Board); it now scrolls focus to the asset detail panel.
