import pytest
from src.tradenuro.config import Settings
from src.tradenuro.testnet import BinanceTestnetClient

def make_settings(**overrides):
    values = dict(mode="testnet", base_url="https://testnet.binance.vision",
                  api_key="test-key", api_secret="test-secret",
                  starting_capital=100.0, risk_pct=0.5, max_daily_loss_pct=2.0,
                  symbol="BTCUSDT", interval="15m", enable_testnet_order_test=False)
    values.update(overrides)
    return Settings(**values)

def test_testnet_settings_accept_only_testnet_endpoint():
    make_settings().validate()

def test_production_endpoint_is_rejected():
    with pytest.raises(ValueError, match="Only https"):
        make_settings(base_url="https://api.binance.com").validate()

def test_live_mode_is_rejected():
    with pytest.raises(ValueError, match="Only paper/testnet"):
        make_settings(mode="live").validate()

def test_testnet_requires_credentials():
    with pytest.raises(ValueError, match="credentials"):
        make_settings(api_key="", api_secret="").validate()

def test_client_rejects_production_endpoint():
    with pytest.raises(ValueError, match="non-Testnet"):
        BinanceTestnetClient("https://api.binance.com", "key", "secret")

def test_order_test_validates_inputs_without_live_endpoint():
    client = BinanceTestnetClient("https://testnet.binance.vision", "key", "secret")
    with pytest.raises(ValueError, match="side"):
        client.test_order("BTCUSDT", "LONG", "MARKET", "0.001")
    with pytest.raises(ValueError, match="positive"):
        client.test_order("BTCUSDT", "BUY", "MARKET", "0")
