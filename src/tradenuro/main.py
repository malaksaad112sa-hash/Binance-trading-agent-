from dotenv import load_dotenv
from .config import Settings


def main() -> None:
    load_dotenv()
    settings = Settings()
    settings.validate()
    print("TradeNuro AI foundation ready")
    print(f"Mode: {settings.mode} | Symbol: {settings.symbol} | Interval: {settings.interval}")
    print("Execution: DISABLED — no order placement is implemented in this foundation.")

if __name__ == "__main__":
    main()
