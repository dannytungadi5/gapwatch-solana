# Changelog

## [0.1.0] - 2026-12-08
### Added
- Data gate pipeline: RWA discovery, contract-verified pool selection, liquidity/trades/OHLCV checks. Universe: NVDA, TSLA, CRCL, SPY, MSFT (xStocks on Solana).
- NYSE session calendar (holidays, early closes, overnight/weekend/holiday classification).
- Gap-closure backtest engine: premium baseline, corrected gaps, signed closure ratio + categories, bootstrap CIs, cost haircut, event buckets. Unit tests.
- Fetchers: pool hourly OHLCV (paged), reference daily closes (compact), venue panel snapshot.
- Web UI: Gap Board, asset detail (verdict, stats, timeline, categories, venue panel), Closing Bell tab.
- First full backtest results (Jul-Dec 2026 window).
