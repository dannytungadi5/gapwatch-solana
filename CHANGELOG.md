# Changelog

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
