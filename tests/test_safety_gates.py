import pytest

from src.tradenuro.config import Settings
from src.tradenuro.testnet import BinanceTestnetClient


def set_safe_defaults(monkeypatch):
    monkeypatch.setenv("TRADING_MODE", "paper")
    monkeypatch.setenv("BINANCE_BASE_URL", "https://testnet.binance.vision")
    monkeypatch.setenv("STARTING_CAPITAL_USDT", "100")
    monkeypatch.setenv("RISK_PER_TRADE_PCT", "0.5")
    monkeypatch.setenv("MAX_DAILY_LOSS_PCT", "2")
    monkeypatch.setenv("BINANCE_API_KEY", "")
    monkeypatch.setenv("BINANCE_API_SECRET", "")
    monkeypatch.setenv("ENABLE_TESTNET_ORDER_TEST", "false")


def test_paper_configuration_is_valid_without_credentials(monkeypatch):
    set_safe_defaults(monkeypatch)
    settings = Settings()
    settings.validate()
    assert settings.mode == "paper"


@pytest.mark.parametrize("mode", ["live", "production", "LIVE"])
def test_live_modes_are_rejected(monkeypatch, mode):
    set_safe_defaults(monkeypatch)
    monkeypatch.setenv("TRADING_MODE", mode)
    with pytest.raises(ValueError, match="live trading is locked"):
        Settings().validate()


@pytest.mark.parametrize(
    "url",
    [
        "https://api.binance.com",
        "http://testnet.binance.vision",
        "https://testnet.binance.vision.attacker.example",
        "https://attacker.example/testnet.binance.vision",
    ],
)
def test_non_testnet_endpoints_are_rejected(monkeypatch, url):
    set_safe_defaults(monkeypatch)
    monkeypatch.setenv("BINANCE_BASE_URL", url)
    with pytest.raises(ValueError, match="Only https://testnet.binance.vision"):
        Settings().validate()


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("RISK_PER_TRADE_PCT", "1.01"),
        ("RISK_PER_TRADE_PCT", "0"),
        ("MAX_DAILY_LOSS_PCT", "2.01"),
        ("MAX_DAILY_LOSS_PCT", "0"),
    ],
)
def test_risk_limits_fail_closed(monkeypatch, name, value):
    set_safe_defaults(monkeypatch)
    monkeypatch.setenv(name, value)
    with pytest.raises(ValueError):
        Settings().validate()


def test_testnet_mode_requires_both_credentials(monkeypatch):
    set_safe_defaults(monkeypatch)
    monkeypatch.setenv("TRADING_MODE", "testnet")
    monkeypatch.setenv("BINANCE_API_KEY", "test-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "")
    with pytest.raises(ValueError, match="requires Testnet API credentials"):
        Settings().validate()


def test_order_validation_flag_is_testnet_only(monkeypatch):
    set_safe_defaults(monkeypatch)
    monkeypatch.setenv("ENABLE_TESTNET_ORDER_TEST", "true")
    with pytest.raises(ValueError, match="only in testnet mode"):
        Settings().validate()


def test_testnet_client_rejects_production_endpoint():
    with pytest.raises(ValueError, match="Refusing non-Testnet Binance endpoint"):
        BinanceTestnetClient(
            "https://api.binance.com", "dummy-key", "dummy-secret"
        )


def test_testnet_client_has_no_live_order_method():
    client = BinanceTestnetClient(
        "https://testnet.binance.vision", "dummy-key", "dummy-secret"
    )
    assert hasattr(client, "test_order")
    assert not hasattr(client, "place_order")
    assert not hasattr(client, "create_order")
