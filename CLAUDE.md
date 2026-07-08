# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

PindaBotV2 is a Telegram-controlled crypto trading bot that scans the OKX exchange for trade signals and tracks positions in a local SQLite database. The bot is written in Python and communicates entirely via Telegram messages.

Coin-pair symbols use OKX `instId` format (e.g. `BTC-USDT`). Only public OKX market-data endpoints are used — no API signing/credentials are required for data.

## Running the bot

```bash
python main.py
```

No build step or test suite exists. The bot requires a configured `config/keys.py` (copy from `config/keys.py_sample` and fill in credentials).

## Key dependencies

- `python-telegram-bot` — Telegram bot framework with `JobQueue` for scheduled scanning
- `ta-lib` (TA-Lib) — Technical analysis indicators (Stochastic, RSI, Bollinger Bands)
- `numpy` — Required by TA-Lib
- `requests` — Direct OKX v5 public REST API calls (tickers, candles)

## Architecture

### Entry point & Telegram wiring (`main.py`)
Registers all Telegram message handlers and `ConversationHandler`s, then calls `run_polling()`. State constants (`SETVOLUME`, `SETCOIN`, etc.) are defined here and imported by `telegramCommands.py`.

### Trading strategies (`functions/signals.py`)
Two strategies run on a repeating `JobQueue` schedule:
- **WGHM** (`startWGHMstrategy`): Scans all high-volume coin pairs for oversold/overbought Stochastic + RSI conditions.
- **FVG** (`startFVGstrategy`): Scans for Fair Value Gap patterns in recent candles. After finding gaps, starts a 10-second `checkAllPrices` job that monitors entry/exit triggers.

In-memory state uses two module-level lists (`pending_trades`, `open_trades`) protected by `_trades_lock`. When a trade is entered or exited, `database/connection.py` is called to persist it.

### Exchange data (`exchange/okxData.py`)
Uses OKX v5 public endpoints (`/api/v5/market/tickers`, `/ticker`, `/candles`). OKX returns candles newest-first, so they are reversed to chronological order to match the negative-index logic in `signals.py`.
- `getCoinPairsOnVolume()` — filters all SPOT tickers to `-{config.baseCoin}` pairs with `volCcy24h` above `config.baseVolume`
- `getPrice(coinpair)` — latest price (`last`) from the ticker endpoint
- `getCoinPairsPrices(coinpair)` — fetches 200 OHLC candles (`bar` derived from `config.interval`)
- `getMarketTrend(coinpair)` — 5-minute candle analysis for swing highs/lows and trend classification

### Indicators (`functions/indicators.py`)
Thin wrappers over TA-Lib: `calculateStochastic`, `calculateRSI`, `calculateBollingerBands`, `calculateHighsLows`.

### Database (`database/connection.py`)
SQLite at `database/PindaDatabase.db`. Three functions: `openTrade`, `closeTrade`, `getTrades`. Each call opens and closes its own connection. Tables: `open_trades`, `closed_trades`.

### Config
- `config/config.py` — mutable runtime settings (`baseCoin`, `baseVolume`, `interval`). Telegram commands mutate these directly at runtime.
- `config/keys.py` — API credentials (gitignored). Copy from `keys.py_sample`.

## Threading model

Blocking I/O (OKX API calls) runs in a `ThreadPoolExecutor` (10 workers) via `asyncio.get_event_loop().run_in_executor()`. The Telegram `JobQueue` drives the async event loop. All writes to `pending_trades` and `open_trades` are guarded by `_trades_lock`.

## Telegram commands

| Message text | Action |
|---|---|
| `startFVG` | Start Fair Value Gap strategy |
| `startWGHM` | Start Stochastic/RSI strategy |
| `stop` | Cancel all running jobs |
| `settings` | Show current config |
| `updateVolume` | Multi-step conversation to change `baseVolume` |
| `updateCoin` | Multi-step conversation to change `baseCoin` |
| `updateInterval` | Multi-step conversation to change `interval` |
| `markettrend` | Show swing-based trend for a given coin pair |
| `riskreward` | Show best long risk/reward ratio for a coin pair from last 24h swing structure |
| `opentrades` | Show open trades from DB |
| `closedtrades` | Show closed trades summary from DB |
| `annuleren` | Cancel an in-progress conversation |
