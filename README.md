# Binance Futures Testnet – Trading Bot

A clean, production-style Python CLI application for placing orders on the
Binance USDT-M Futures **Testnet**.  
Supports **MARKET**, **LIMIT**, and **STOP\_MARKET** orders with full logging,
input validation, and structured error handling.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py          # Order placement logic + OrderResult model
│   ├── validators.py      # Input validation helpers
│   └── logging_config.py  # Rotating file + console logger
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log    # Auto-created at runtime
├── .env.example           # Template for credentials
├── requirements.txt
└── README.md
```

---

## Setup

### 1 – Get Testnet Credentials

1. Go to <https://testnet.binancefuture.com>
2. Log in (GitHub OAuth or email).
3. Navigate to **API Management** and generate a key pair.
4. Copy **API Key** and **Secret Key**.

### 2 – Clone / Download the Project

```bash
git clone <repo-url>
cd trading_bot
```

### 3 – Create a Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

### 4 – Install Dependencies

```bash
pip install -r requirements.txt
```

### 5 – Configure Credentials

```bash
cp .env.example .env
```

Edit `.env`:

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

> **Never commit `.env` to version control.**

Alternatively, export the variables directly in your shell:

```bash
export BINANCE_API_KEY="your_key"
export BINANCE_API_SECRET="your_secret"
```

---

## How to Run

### General syntax

```
python cli.py --symbol SYMBOL --side SIDE --type TYPE --quantity QTY [--price PRICE] [--stop-price STOP_PRICE] [--tif TIF]
```

### Help

```bash
python cli.py --help
```

### Examples

#### Market Buy

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

#### Limit Sell

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 100000
```

#### Stop-Market Buy *(bonus order type)*

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type STOP_MARKET \
  --quantity 0.001 \
  --stop-price 95000
```

#### Limit order with custom Time-in-Force

```bash
python cli.py \
  --symbol ETHUSDT \
  --side BUY \
  --type LIMIT \
  --quantity 0.01 \
  --price 3200 \
  --tif IOC
```

---

## Sample Output

```
============================================================
  ORDER REQUEST SUMMARY
============================================================
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
============================================================

============================================================
  ORDER RESPONSE
============================================================
  Order ID   : 4751823901
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Status     : FILLED
  Qty (orig) : 0.001
  Qty (exec) : 0.001
  Avg Price  : 96412.50000
============================================================

✅  Order FILLED successfully!
```

---

## Logging

All activity is logged to **`logs/trading_bot.log`** (auto-created):

| Level | Destination | Content |
|-------|-------------|---------|
| INFO  | Console + file | Order placements, status updates |
| DEBUG | File only | Full request params, raw HTTP responses |
| ERROR | Console + file | API errors, network failures, validation errors |

The log file rotates automatically at 5 MB (3 backups kept).

---

## Error Handling

| Scenario | Behaviour |
|----------|-----------|
| Missing credentials | Prints clear message, exits with code 1 |
| Invalid input (symbol, side, type, qty, price) | `ValueError` caught, printed, logged, exit 1 |
| Binance API error (e.g. -1121 Invalid Symbol) | `BinanceAPIError` caught, code + msg displayed |
| Network failure / timeout | Caught, friendly message printed |
| Unexpected exception | Full traceback logged to file, short message to console |

---

## Assumptions

- Uses **Binance USDT-M Futures Testnet** (`https://testnet.binancefuture.com`).
- No position mode configuration is performed; assumes **One-Way** (default) position mode.
- Quantity precision must match what Binance requires for the symbol (e.g. 0.001 BTC). The bot passes the value as-is; Binance will reject invalid precision.
- For **STOP\_MARKET** orders, `closePosition` is not set (partial quantities are supported).
- The `--tif` flag only applies to LIMIT orders and is ignored otherwise.
- Credentials are loaded from environment variables or a `.env` file in the project root.

---

## Bonus Features Implemented

- **STOP\_MARKET** order type (third order type beyond MARKET and LIMIT).
- **Time-in-Force** flag (`--tif`) for LIMIT orders: GTC / IOC / FOK / GTX.
- Rotating log file with separate DEBUG (file) and INFO (console) levels.
