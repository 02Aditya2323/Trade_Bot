# Binance Futures Testnet Trading Bot

A clean, structured Python CLI application for placing orders on [Binance Futures Testnet (USDT-M)](https://testnet.binancefuture.com). Built as part of an internship application task.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client wrapper (API layer)
│   ├── orders.py          # Order placement logic + response formatting
│   ├── validators.py      # CLI input validation
│   └── logging_config.py  # Structured rotating-file logger
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log    # Auto-created on first run
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Sign in with your GitHub account
3. Navigate to **API Key** section → Generate a new key pair
4. Copy your **API Key** and **Secret Key**

### 2. Install Dependencies

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Set Credentials (Recommended)

Set environment variables so you are not prompted each run:

```bash
# Linux / macOS
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"

# Windows (PowerShell)
$env:BINANCE_API_KEY="your_api_key_here"
$env:BINANCE_API_SECRET="your_api_secret_here"
```

If env vars are not set, the CLI will prompt for them interactively.

---

## How to Run

### Place a MARKET order (BUY)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Place a LIMIT order (SELL)

```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 2000
```

### Place a STOP_MARKET order (Bonus feature)

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --price 58000
```

### Increase log verbosity (DEBUG)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --log-level DEBUG
```

---

## Example Session

```
──────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
──────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.01
──────────────────────────────────────────────────
Proceed with this order? [y/N]: y

──────────────────────────────────────────────────
  ORDER RESPONSE
──────────────────────────────────────────────────
  Order ID   : 3912540198
  Status     : FILLED
  Exec Qty   : 0.01
  Avg Price  : 83241.50
  Client OID : x-Cb7ytekJa8fbd7c9b8a
  Update Time: 1744624324120
──────────────────────────────────────────────────

✅  Order placed successfully!
```

---

## Logging

All activity is logged to `logs/trading_bot.log` using a rotating handler (max 5 MB × 3 backups).

- **Console**: INFO and above
- **File**: DEBUG and above (full request/response payloads)

Sample log entries are included in `logs/trading_bot.log`.

---

## Assumptions

- All orders are placed on **USDT-M Futures Testnet** only. No mainnet support.
- `STOP_MARKET` is implemented as the bonus third order type.
- The `--price` flag doubles as `stopPrice` for `STOP_MARKET` orders (clearly documented in CLI help).
- Quantity precision must match the symbol's step size on Binance; the bot passes the value as-is and lets the exchange validate it.
- No dependency on `python-binance`; all API calls are made with the `requests` library for transparency.

---

## Requirements

- Python 3.8+
- `requests` >= 2.31.0 (see `requirements.txt`)
