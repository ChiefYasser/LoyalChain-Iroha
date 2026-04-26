"""
LoyalChain - Demo/Offline Blockchain Client.
Simulates Iroha operations in-memory when Docker is not running.
Provides identical interface to IrohaClient.
"""

import hashlib
import logging
import secrets

logger = logging.getLogger(__name__)


class BlockchainError(Exception):
    """Raised when a blockchain transaction fails."""


class DemoClient:
    """In-memory blockchain simulator — same API as IrohaClient."""

    def __init__(self, app=None):
        self.domain_id = "test"
        self.asset_id = "points#test"
        self.admin_account_id = "admin@test"
        # In-memory ledger
        self._balances = {}
        self._accounts = {}
        self._history = {}  # account_id -> list of tx dicts
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self.domain_id = app.config.get("DOMAIN_ID", "test")
        self.asset_id = app.config.get("ASSET_ID", "points#test")
        self.admin_account_id = app.config.get("ADMIN_ACCOUNT_ID", "admin@test")
        logger.info("DemoClient initialized (offline mode — no Iroha connection)")

    @staticmethod
    def generate_keypair():
        """Generate a fake ed25519 keypair (hex strings)."""
        priv = secrets.token_hex(32)
        pub = hashlib.sha256(priv.encode()).hexdigest()
        logger.info("Generated demo keypair (pub: %s...)", pub[:16])
        return priv, pub

    def create_user(self, username):
        """Simulate creating a blockchain account."""
        private_key, public_key = self.generate_keypair()
        account_id = f"{username}@{self.domain_id}"
        self._accounts[account_id] = {"public_key": public_key}
        self._balances[account_id] = 0
        self._history.setdefault(account_id, [])
        logger.info("[DEMO] Created account: %s", account_id)
        return account_id, private_key, public_key

    def issue_points(self, account_id, amount, description="Loyalty points issued"):
        """Simulate minting and transferring points."""
        amount = int(amount)
        self._balances.setdefault(account_id, 0)
        self._balances[account_id] += amount

        tx = {
            "from": self.admin_account_id,
            "to": account_id,
            "amount": str(amount),
            "description": description,
        }
        self._history.setdefault(account_id, []).append(tx)
        self._history.setdefault(self.admin_account_id, []).append(tx)

        logger.info("[DEMO] Issued %d points to %s", amount, account_id)
        return {"status": "COMMITTED"}

    def transfer_points(self, src_account_id, src_private_key,
                        dest_account_id, amount, description="Points transfer"):
        """Simulate transferring points between users."""
        amount = int(amount)
        src_bal = self._balances.get(src_account_id, 0)

        if src_bal < amount:
            raise BlockchainError(
                f"Insufficient balance: {src_account_id} has {src_bal}, needs {amount}"
            )

        self._balances[src_account_id] -= amount
        self._balances.setdefault(dest_account_id, 0)
        self._balances[dest_account_id] += amount

        tx = {
            "from": src_account_id,
            "to": dest_account_id,
            "amount": str(amount),
            "description": description,
        }
        self._history.setdefault(src_account_id, []).append(tx)
        self._history.setdefault(dest_account_id, []).append(tx)

        logger.info("[DEMO] Transferred %d: %s -> %s", amount, src_account_id, dest_account_id)
        return {"status": "COMMITTED"}

    def get_balance(self, account_id):
        """Return simulated balance."""
        return self._balances.get(account_id, 0)

    def get_transaction_history(self, account_id, page_size=100):
        """Return simulated transaction history."""
        return self._history.get(account_id, [])[:page_size]
