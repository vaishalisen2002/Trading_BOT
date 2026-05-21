# Binance Futures Testnet Trading Bot

A clean, production-grade Python CLI for placing orders on the [Binance Futures Testnet](https://testnet.binancefuture.com). Supports **MARKET**, **LIMIT**, and **STOP_MARKET** orders with full input validation, structured logging, and layered error handling.

---

## Project Structure

```
trading-bot/
├── bot/
│   ├── __init__.py          # Package marker
│   ├── client.py            # Binance REST API client (auth, signing, HTTP)
│   ├── orders.py            # Order placement logic + result normalisation
│   ├── validators.py        # Input validation (raises ValueError on bad input)
│   └── logging_config.py   # File + console logging setup
├── cli.py                   # CLI entry point (argparse)
├── logs/
│   ├── sample_market_order.log
│   └── sample_limit_order.log
├── .env.example             # Credential template
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Register a Binance Futures Testnet Account

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Sign in with your GitHub account (no KYC required)
3. Navigate to **API Management** → generate a new key pair
4. Copy your **API Key** and **Secret Key**

### 2. Clone & Install

```bash
git clone https://github.com/your-username/trading-bot.git
cd trading-bot

python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
cp .env.example .env
```

Edit `.env`:

```env
BINANCE_TESTNET_API_KEY=your_api_key_here
BINANCE_TESTNET_API_SECRET=your_api_secret_here
```

> ⚠️ Never commit your `.env` file. It is listed in `.gitignore`.

---

## How to Run

All commands run from the project root with the virtualenv active.

### Test Connectivity

```bash
python cli.py ping
```

```
────────────────────────────────────────────────────────────
  ✅  Testnet reachable | server_time=1716286200000
────────────────────────────────────────────────────────────
```

### Check Account Balance

```bash
python cli.py balance
```

### Place a MARKET Order

```bash
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

```
────────────────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
────────────────────────────────────────────────────────────
────────────────────────────────────────────────────────────
  ✅  ORDER PLACED SUCCESSFULLY
────────────────────────────────────────────────────────────
  Order ID      : 4615606746
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 67342.50000
────────────────────────────────────────────────────────────
```

### Place a LIMIT Order

```bash
python cli.py order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 90000
```

### Place a STOP_MARKET Order (bonus)

```bash
python cli.py order --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 85000
```

### Optional Flags

| Flag | Description |
|---|---|
| `--confirm` | Prompt for y/N before submitting |
| `--json` | Also print the raw JSON API response |
| `--time-in-force GTC\|IOC\|FOK` | Time-in-force for LIMIT orders (default: GTC) |
| `--log-level DEBUG\|INFO\|WARNING\|ERROR` | Console verbosity (default: INFO) |

### Verbose Debug Output

```bash
python cli.py --log-level DEBUG order --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log` (created automatically).

- **File handler**: always captures `DEBUG` level and above — full request/response detail
- **Console handler**: defaults to `INFO`; override with `--log-level`

Log format:
```
2025-05-21 10:12:04 | INFO     | bot.orders | place_market_order:96 | MARKET order placed | orderId=4615606746 status=FILLED executedQty=0.001 avgPrice=67342.50000
```

Sample log files from real testnet runs are in the `logs/` folder.

---

## Input Validation

The bot validates all inputs before touching the API:

| Input | Validation |
|---|---|
| `symbol` | Letters only, 5–12 chars, uppercased |
| `side` | Must be BUY or SELL |
| `order_type` | MARKET, LIMIT, or STOP_MARKET |
| `quantity` | Positive decimal, within bounds |
| `price` | Required for LIMIT, forbidden for MARKET |
| `stop_price` | Required for STOP_MARKET |

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Invalid CLI input | Validation error printed; exits with code 1 |
| Missing `.env` credentials | Clear config error; exits with code 1 |
| Binance API error (e.g. -2010) | Error code + message printed and logged |
| Network timeout / connection failure | Logged and reported; exits with code 1 |
| Unexpected exceptions | Full traceback in log file; clean message on console |

---

## Assumptions

1. **Testnet only** — the base URL is hardcoded to `https://testnet.binancefuture.com`. Swapping to production requires changing one constant in `client.py`.
2. **USDT-M Futures** — all orders target the USDT-margined futures market.
3. **No position tracking** — the bot is stateless; it places orders and reports results but does not track open positions.
4. **Quantity precision** — the bot sends the quantity as provided. Binance will reject if it violates the symbol's step size; check exchange info for exact precision rules.
5. **Credentials via `.env`** — the `python-dotenv` library loads credentials from a `.env` file in the project root.

---

## Dependencies

```
requests>=2.31.0       # HTTP client
python-dotenv>=1.0.0   # .env file loading
```

No `python-binance` library — all API communication is handled via direct REST calls with HMAC-SHA256 signing, giving full transparency and no third-party API abstraction overhead.
