import csv
import os
from datetime import datetime

PRICE_FILE = "sp500.csv"                 # the downloaded S&P 500 dataset
OUTPUT_FILE = "portfolio_summary.csv"    # the file this program creates

# Possible column names in the downloaded CSV (we check them in lowercase)
TICKER_COLUMNS = ("symbol", "ticker")
PRICE_COLUMNS = ("price", "current price", "current_price", "close",
                 "last", "last price", "adj close")


# ---------- 1. Load current prices from the CSV ----------
def load_prices(filename):
    """Return a dictionary like {'AAPL': 189.5, 'MSFT': 410.2}."""
    prices = {}

    if not os.path.exists(filename):
        print(f"Note: '{filename}' not found. You will type current prices yourself.")
        return prices

    with open(filename, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return prices

        # Map lowercase column name -> real column name
        cols = {name.strip().lower(): name for name in reader.fieldnames}
        ticker_col = next((cols[n] for n in TICKER_COLUMNS if n in cols), None)
        price_col = next((cols[n] for n in PRICE_COLUMNS if n in cols), None)

        if ticker_col is None or price_col is None:
            print("Note: could not find ticker/price columns in the CSV.")
            print("Columns found:", ", ".join(reader.fieldnames))
            print("You will type current prices yourself.")
            return prices

        for row in reader:
            try:
                ticker = row[ticker_col].strip().upper()
                price = float(str(row[price_col]).replace("$", "").replace(",", ""))
                prices[ticker] = price
            except (ValueError, AttributeError, TypeError):
                continue  # skip rows with bad data

    print(f"Loaded {len(prices)} prices from '{filename}'.")
    return prices


# ---------- 2. Input helpers ----------
def read_number(prompt):
    """Keep asking until the user types a number greater than 0."""
    while True:
        text = input(prompt).strip().replace(",", "")
        try:
            value = float(text)
            if value > 0:
                return value
            print("Please enter a number greater than 0.")
        except ValueError:
            print("That is not a number. Try again.")


def get_portfolio():
    """Ask the user for stocks. Returns a dictionary of positions."""
    portfolio = {}
    print("\nEnter your stocks. Type DONE when you have finished.")

    while True:
        ticker = input("\nTicker symbol (or DONE): ").strip().upper()

        if ticker == "DONE":
            if portfolio:
                break
            print("Please add at least one stock first.")
            continue

        if not ticker.replace(".", "").replace("-", "").isalnum():
            print("Please enter a valid ticker, for example AAPL.")
            continue

        buy_price = read_number("Buy price per share: ")
        shares = read_number("Number of shares: ")

        if ticker in portfolio:
            # Same stock entered again: combine into one position
            old = portfolio[ticker]
            total_cost = old["buy_price"] * old["shares"] + buy_price * shares
            total_shares = old["shares"] + shares
            portfolio[ticker] = {"buy_price": total_cost / total_shares,
                                 "shares": total_shares}
        else:
            portfolio[ticker] = {"buy_price": buy_price, "shares": shares}

        print(f"Added {ticker}.")

    return portfolio


# ---------- 3. Calculations ----------
def calculate(portfolio, prices):
    """Return a list of result rows, one for each holding."""
    results = []
    for ticker, pos in portfolio.items():
        current = prices.get(ticker)
        if current is None:
            print(f"\nNo price found for {ticker} in the dataset.")
            current = read_number(f"Type the current price of {ticker}: ")

        invested = pos["buy_price"] * pos["shares"]
        value = current * pos["shares"]
        gain = value - invested
        percent = gain / invested * 100

        results.append({
            "ticker": ticker,
            "shares": pos["shares"],
            "buy_price": pos["buy_price"],
            "current_price": current,
            "invested": invested,
            "value": value,
            "gain": gain,
            "percent": percent,
        })
    return results


# ---------- 4. Show the results ----------
def print_report(results):
    line = "=" * 88
    print("\n" + line)
    print(f"{'PORTFOLIO SUMMARY':^88}")
    print(line)
    print(f"{'Ticker':<8}{'Shares':>9}{'Buy':>11}{'Now':>11}"
          f"{'Invested':>13}{'Value':>13}{'Gain/Loss':>13}{'%':>9}")
    print("-" * 88)

    for r in results:
        print(f"{r['ticker']:<8}{r['shares']:>9.2f}{r['buy_price']:>11.2f}"
              f"{r['current_price']:>11.2f}{r['invested']:>13.2f}"
              f"{r['value']:>13.2f}{r['gain']:>+13.2f}{r['percent']:>+8.2f}%")

    total_invested = sum(r["invested"] for r in results)
    total_value = sum(r["value"] for r in results)
    total_gain = total_value - total_invested
    total_percent = total_gain / total_invested * 100

    print("-" * 88)
    print(f"{'TOTAL':<8}{'':>9}{'':>11}{'':>11}{total_invested:>13.2f}"
          f"{total_value:>13.2f}{total_gain:>+13.2f}{total_percent:>+8.2f}%")
    print(line)

    status = "PROFIT" if total_gain >= 0 else "LOSS"
    print(f"Overall result: {status} of {abs(total_gain):.2f} ({total_percent:+.2f}%)")
    return total_invested, total_value, total_gain, total_percent


# ---------- 5. Save to CSV ----------
def save_summary(results, totals, filename):
    total_invested, total_value, total_gain, total_percent = totals
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Date", "Ticker", "Shares", "Buy Price", "Current Price",
                         "Invested", "Current Value", "Gain/Loss", "Gain/Loss %"])
        for r in results:
            writer.writerow([timestamp, r["ticker"], f"{r['shares']:.2f}",
                             f"{r['buy_price']:.2f}", f"{r['current_price']:.2f}",
                             f"{r['invested']:.2f}", f"{r['value']:.2f}",
                             f"{r['gain']:.2f}", f"{r['percent']:.2f}"])
        writer.writerow([timestamp, "TOTAL", "", "", "",
                         f"{total_invested:.2f}", f"{total_value:.2f}",
                         f"{total_gain:.2f}", f"{total_percent:.2f}"])

    print(f"\nSaved to '{filename}'.")


# ---------- 6. Main ----------
def main():
    print("=== STOCK PORTFOLIO PERFORMANCE TRACKER ===")
    prices = load_prices(PRICE_FILE)
    portfolio = get_portfolio()
    results = calculate(portfolio, prices)
    totals = print_report(results)
    save_summary(results, totals, OUTPUT_FILE)


if __name__ == "__main__":
    main()