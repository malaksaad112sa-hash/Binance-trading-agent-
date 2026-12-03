from dotenv import load_dotenv
from .config import Settings
from .testnet import BinanceTestnetClient

def main() -> None:
    load_dotenv()
    settings = Settings()
    settings.validate()
    if settings.mode != "testnet":
        raise SystemExit("Set TRADING_MODE=testnet in your local .env to run this check.")
    client = BinanceTestnetClient(settings.base_url, settings.api_key, settings.api_secret)
    info = client.exchange_info(settings.symbol)
    symbols = info.get("symbols", [])
    if not symbols:
        raise RuntimeError(f"Symbol {settings.symbol} was not returned by Testnet exchangeInfo")
    symbol_info = symbols[0]
    print(f"Testnet connection: OK | Symbol: {symbol_info['symbol']} | Status: {symbol_info.get('status')}")
    for item in symbol_info.get("filters", []):
        if item.get("filterType") in {"PRICE_FILTER", "LOT_SIZE", "MIN_NOTIONAL", "NOTIONAL"}:
            print(f"{item.get('filterType')}: {item}")
    account = client.account()
    print(f"Account permission: {account.get('canTrade', False)}")
    print("No orders were submitted. Live trading is locked.")

if __name__ == "__main__":
    main()
