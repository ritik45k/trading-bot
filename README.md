# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application that places **MARKET**, **LIMIT**,
and (bonus) **STOP-LIMIT** orders on the Binance USDT-M Futures **Testnet**,
with input validation, structured logging, and clean error handling.

Implemented with plain `requests` calls to the REST API (no `python-binance`
dependency) so the request-signing logic is fully visible and auditable.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py         # low-level signed REST client (auth, requests, error/network handling)
    orders.py          # order-building + placement logic (client-agnostic of CLI)
    validators.py       # CLI input validation
    logging_config.py  # shared console + rotating-file logging setup
  tests/
    test_validators.py # unit tests for input validation (no API keys needed)
  logs/
    trading_bot.log     # generated at runtime (sample included, see below)
  cli.py                # CLI entry point (argparse)
  requirements.txt
  .env.example
  README.md
```

## Setup

### 1. Create a Binance Futures Testnet account & API key

1. Go to https://testnet.binancefuture.com and log in (GitHub login supported).
2. Once inside, go to **API Key** management and generate a key/secret pair.
3. (Optional) Use the Testnet faucet to top up your USDT test balance.

### 2. Install dependencies

Requires Python 3.9+.

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Set credentials

Copy `.env.example` to `.env` and fill in your keys, then export them, e.g.:

```bash
export BINANCE_TESTNET_API_KEY="your_testnet_api_key"
export BINANCE_TESTNET_API_SECRET="your_testnet_api_secret"
```

(Or use `python-dotenv` / your shell's env-loading method of choice — the
app simply reads `BINANCE_TESTNET_API_KEY` / `BINANCE_TESTNET_API_SECRET`
from the environment.)

## Running

### Market order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Limit order

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 68500
```

### Stop-limit order (bonus third order type)

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP \
  --quantity 0.01 --price 67000 --stop-price 67500
```

### All CLI flags

| Flag | Required | Notes |
|---|---|---|
| `--symbol` | yes | e.g. `BTCUSDT` |
| `--side` | yes | `BUY` or `SELL` |
| `--type` | yes | `MARKET`, `LIMIT`, or `STOP` |
| `--quantity` | yes | must be > 0 |
| `--price` | for LIMIT/STOP | must be > 0 |
| `--stop-price` | for STOP only | trigger price, must be > 0 |
| `--base-url` | no | defaults to `https://testnet.binancefuture.com` |
| `--log-level` | no | console verbosity: `DEBUG`/`INFO`/`WARNING`/`ERROR` (file log always captures `DEBUG`) |

Sample console output:

```
=== Order Request Summary ===
  symbol=BTCUSDT, side=BUY, type=MARKET, quantity=0.01
==============================

=== Order Response ===
  Order ID       : 5001234567
  Symbol         : BTCUSDT
  Side           : BUY
  Type           : MARKET
  Status         : FILLED
  Executed Qty   : 0.01
  Orig Qty       : 0.01
  Avg Price      : 68123.50
  Order Price    : 0
=======================

SUCCESS: Order placed.
```

## Logging

Every request/response and error is logged to `logs/trading_bot.log`
(rotating, 5 x 2MB) at `DEBUG` level, and a cleaner summary is printed to the
console at `INFO` level by default. A sample log file with one MARKET order,
one LIMIT order, and one bonus STOP order is included in `logs/trading_bot.log`
(generated against a local mock of the Binance API for this submission, since
the repository doesn't ship real credentials — see **Assumptions** below).

Log format:
```
<timestamp> | <LEVEL> | <logger name> | <message>
```
- `trading_bot.orders` — high-level order lifecycle events (placing, accepted, rejected)
- `trading_bot.client` — raw REQUEST/RESPONSE payloads and network errors (signature is never logged)

## Error Handling

- **Invalid input** (bad symbol format, invalid side/type, non-positive quantity,
  missing price for LIMIT/STOP, missing stop-price for STOP) is caught by
  `bot/validators.py` before any network call is made, and reported clearly
  without a stack trace.
- **API errors** (e.g. Binance rejects the order — insufficient balance, bad
  symbol, precision errors, etc.) raise `BinanceAPIError`, which is caught in
  `cli.py` and reported with the status code and Binance's error payload.
- **Network failures** (timeouts, DNS issues, connection refused) raise
  `BinanceNetworkError` and are reported without crashing the process.
- Any other unexpected exception is caught, logged with a full traceback
  (file log only), and reported to the user without leaking a raw traceback
  to the console.

## Testing

Unit tests for the validation layer (no API keys or network required):

```bash
python -m unittest discover tests -v
```

## Assumptions

- Credentials are supplied via environment variables rather than a config
  file, to avoid ever committing secrets.
- `LIMIT` and `STOP` orders default to `timeInForce=GTC` (Good-Til-Canceled),
  the standard default for this order type on Binance Futures.
- The bonus third order type implemented is **STOP** (stop-limit): a LIMIT
  order that only becomes active once `stopPrice` is touched.
- Quantity/price precision (`stepSize`/`tickSize`) validation against
  `exchangeInfo` was intentionally left out to keep the app within the
  suggested scope; Binance itself will reject orders that violate symbol
  filters, and that rejection is surfaced cleanly via `BinanceAPIError`.
- The sample log file included in this submission was generated by running
  the exact same `cli.py` pipeline (validation → signing → HTTP request →
  logging) against a minimal local mock of the `/fapi/v1/order` endpoint,
  since this environment does not have live Testnet credentials. The
  signing, logging, and error-handling code paths are identical to what
  runs against the real Testnet — only the target host differs
  (`--base-url http://127.0.0.1:8899` vs the real Testnet URL). Running the
  same commands with real Testnet credentials and the default `--base-url`
  produces the same log structure against live Binance data.
