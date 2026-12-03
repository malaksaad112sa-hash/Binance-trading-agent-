from dotenv import load_dotenv
from .config import Settings

def main() -> None:
    load_dotenv()
    settings = Settings()
    settings.validate()
    print("TradeNuro AI foundation ready")
    print(f"Mode: {settings.mode} | Symbol: {settings.symbol} | Interval: {settings.interval}")
    print("Execution: LOCKED — no live-order endpoint exists in this build.")

if __name__ == "__main__":
    main()
