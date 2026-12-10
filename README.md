# GapWatch

Do 24/7 tokenized-stock gaps on Solana close at the next Wall Street open? GapWatch measures it from hourly snapshots and history, instead of guessing.

Tokenized stocks (xStocks) trade around the clock on Solana DEXs. Wall Street does not. When the NYSE is closed, the token price drifts away from the last close. Trackers show that gap. GapWatch answers the only question that matters: **has this kind of gap actually been closing at the next open, for this asset, after costs?**

**Live demo:** https://dannytungadi5.github.io/gapwatch-solana/web/ (snapshot data; refresh with `pipeline/update_live.py`)

## What it does

- **Gap Closure Backtest (flagship).** Per asset: every session close -> next open event, the corrected gap (raw gap minus the asset's own median premium at close over the prior 20 sessions), and the signed closure ratio at the next open. Results show n, closure categories (undershoot / matched / overshoot / opposite), 95% bootstrap confidence intervals, weekend vs overnight vs holiday buckets kept strictly separate, and net edge after a configurable cost haircut. If the history does not support trading the gap, GapWatch says so.
- **Gap Board (live).** Universe ranked by current corrected gap, with raw gap and baseline premium shown side by side, session status, pool liquidity, and data age. A token sitting at its usual premium does not alert. An asset alerts when its corrected gap passes the alert threshold (|corrected gap| >= 0.5%) **and** the selected venue clears the $50k liquidity floor - the same floor the data gate uses, so an alert never points at a pool you could not trade in.
- **Venue panel.** Per asset: the Solana pools behind the price, volume share per pool, the selected pool and the rule that picked it, and a single-point-of-failure badge when one pool carries the whole venue.
- **Closing Bell (optional, Solana devnet).** One memo transaction per trading day at the NYSE close (16:00 ET, 13:00 ET on early closes): session date, asset count, largest corrected gap, SHA-256 of the canonical snapshot. The snapshot lives in this repo; the memo notarizes it. Labeled testnet everywhere.

Universe: NVDA, TSLA, CRCL, SPY, MSFT (xStocks on Solana, selected by an automated data gate: contract-verified pools, reserve >= $50k, recent trades, clean hourly OHLCV).

Tests: `python3 -m unittest discover -s tests -q` (stdlib unittest, no pytest).

## How CoinGecko API is used

CoinGecko API data is the core of the product:

- `/rwas/list`, `/rwas/markets` - candidate tokenized stocks/ETFs.
- `/rwas/{id}/tickers` - resolve each RWA to its token (`coin_id`).
- `/coins/{id}` - `platforms` gives the verified Solana contract address.
- `/onchain/networks/solana/tokens/{contract}/pools` - pool discovery for the venue panel and pool selection.
- `/onchain/networks/solana/pools/{pool}/ohlcv/hour` and `/ohlcv/minute` - 24/7 token price history, the input to every gap measurement.
- `/onchain/networks/solana/pools/{pool}/trades` - recent trades (tx hashes) as pool-liveness proof.

## How Solana is used

- All 24/7 price, pool and trade data above is Solana onchain data (via CoinGecko's onchain API).
- Pool selection is contract-address verified against `/coins/{id}.platforms.solana` - prices from different pools or issuers are never mixed.
- Closing Bell writes one signed memo transaction per trading day to Solana **devnet** from a dedicated devnet wallet (faucet SOL only; the private key never leaves its owner's private storage).

## Reference data

Wall Street open/close prices come from Alpha Vantage (free tier, 100-day daily series, cached in-repo, refreshed in one batch per day; subject to the Alpha Vantage terms of use). It is used only as the session close/open reference; everything 24/7 is CoinGecko onchain data.

## Setup

```bash
cp .env.example .env   # add your CoinGecko API key (and Alpha Vantage key)
# optional: python3 pipeline/update_live.py PATH_TO_KEYFILE  (first arg = file holding the CoinGecko key, alternative to .env)
pip install -r requirements.txt  # pipeline is stdlib-only; solana/solders only for the bell sender
python pipeline/data_gate.py      # verify the universe end-to-end
python pipeline/fetch_prices.py
python pipeline/fetch_av.py
python pipeline/run_backtest.py
python pipeline/fetch_venues.py
python pipeline/update_live.py
# serve web/ + data/ with any static server, e.g.: python -m http.server -d .
```

`data/backtest_results.json` and `data/live.json` are committed snapshots with source + fetch date, so the demo works offline.

## Screenshots

![Hero + Gap Board](docs/screenshots/gap-board-asset-detail.png)
Live hero card (48h price vs NYSE last close) with the Gap Board ranked by corrected gap; alert log, venue forensics, closure heatmap and replay on the other tabs.

![Closing Bell](docs/screenshots/closing-bell.png)
Closing Bell: one notarized memo transaction per trading day on Solana devnet.

## Repo layout

- `pipeline/` - data gate, fetchers, backtest runner, venue snapshot
- `engine/` - session calendar (NYSE, DST-safe), backtest math (unit-tested closure categories)
- `web/` - static frontend (Gap Board, asset detail, venue panel, Closing Bell)
- `config/universe.json` - verified universe: contracts, pools, reserves, issuer multipliers (verified against the issuer's official API)
- `data/` - raw caches + computed results (snapshots)

## Honest limits

- n is small per asset (tens of weekend events since token launch); CIs are shown next to every rate, and overnight/weekend/holiday are never mixed.
- Hourly candles for the pre-open price in v0.1 (minute-precision pass planned).
- Reference daily series covers ~100 days on the free tier.
- Issuer multipliers (corporate actions) are applied per event from the issuer's official multiplier history.
- "Gap size after 30bp cost" (hero/Evidence tiles) is the size of the gap minus a cost haircut - an upper bound on opportunity, not a realized return. A simplified realized model (enter at the pre-open token price in the gap direction, exit at the next open, less 30bp) has a negative median for all five assets in the current window.
- Snapshots and the Closing Bell refresh daily from a scheduled workflow (`.github/workflows/daily-refresh.yml`, 00:20 UTC), which commits the updated `data/` files and anchors each day's bell as a Solana devnet memo transaction. The workflow stops after the 2026-12-14 UTC run (it no-ops from 2026-12-15 00:00 UTC onward), so what the site serves is a snapshot frozen at that date.
- The CSP is a meta tag: frame-ancestors and report-uri need HTTP headers, which GitHub Pages cannot set. On index.html scripts are self-only and connections are self + the devnet RPC; style-src keeps 'unsafe-inline' for inline SVG attributes, and fonts load from fonts.googleapis.com/fonts.gstatic.com. The share card (card.html) additionally allows 'unsafe-inline' scripts because its renderer is a single inline script block.
- This is measurement, not advice: no order execution, no signals, no price predictions.

Built from 1 Dec 2026 for the Superteam x CoinGecko Long Tail hackathon, Trading & Financial Markets track. [Data by CoinGecko API](https://www.coingecko.com/en/api).
