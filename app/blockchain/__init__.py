import logging

logger = logging.getLogger(__name__)


class BlockchainError(Exception):
    """Raised when a blockchain transaction fails."""


# Try to import the real Iroha client; fall back to demo if SDK missing
_has_iroha_sdk = False
try:
    from iroha import Iroha, IrohaCrypto, IrohaGrpc  # noqa: F401
    _has_iroha_sdk = True
except ImportError:
    logger.warning("Iroha SDK not installed — demo mode only")

# Always start with None; actual client created in init_blockchain()
iroha = None


def init_blockchain(app):
    """Initialize the blockchain client. Auto-falls back to demo mode."""
    global iroha

    if _has_iroha_sdk and not app.config.get("FORCE_DEMO_MODE"):
        from app.blockchain.client import IrohaClient
        client = IrohaClient()
        try:
            client.init_app(app)
            # Test the connection with a quick gRPC probe
            client.get_balance(app.config["ADMIN_ACCOUNT_ID"])
            iroha = client
            app.config["DEMO_MODE"] = False
            logger.info("Blockchain client connected to Iroha")
            return
        except Exception as e:
            logger.warning("Iroha connection failed (%s), falling back to demo mode", e)

    # Fallback: demo mode
    from app.blockchain.demo import DemoClient
    iroha = DemoClient()
    iroha.init_app(app)
    app.config["DEMO_MODE"] = True
    logger.info("Running in DEMO MODE — blockchain calls are simulated")
