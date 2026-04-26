"""
LoyalChain - Class-based Iroha Blockchain Client.
Integrates with Flask app factory pattern.
"""

import logging
from iroha import Iroha, IrohaCrypto, IrohaGrpc

logger = logging.getLogger(__name__)


class BlockchainError(Exception):
    """Raised when a blockchain transaction fails."""


class IrohaClient:
    def __init__(self, app=None):
        self.net = None
        self.admin_account_id = None
        self.admin_private_key = None
        self.domain_id = None
        self.asset_id = None
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        host = app.config["IROHA_HOST"]
        port = app.config["IROHA_PORT"]
        self.admin_account_id = app.config["ADMIN_ACCOUNT_ID"]
        self.admin_private_key = app.config["ADMIN_PRIVATE_KEY"]
        self.domain_id = app.config["DOMAIN_ID"]
        self.asset_id = app.config["ASSET_ID"]
        self.net = IrohaGrpc(f"{host}:{port}")
        logger.info("IrohaClient connected to %s:%s", host, port)

    @property
    def _admin(self):
        return Iroha(self.admin_account_id)

    # ------------------------------------------------------------------
    # Transaction helpers
    # ------------------------------------------------------------------

    def _send(self, tx, private_key=None):
        """Sign and send a transaction, block until terminal status."""
        key = private_key or self.admin_private_key
        IrohaCrypto.sign_transaction(tx, key)
        self.net.send_tx(tx)
        for status in self.net.tx_status_stream(tx):
            logger.info("Tx status: %s", status)
            if status[0] == "COMMITTED":
                return {"status": "COMMITTED"}
            if status[0] in ("REJECTED", "ENOUGH_SIGNATURES_COLLECTED"):
                if "REJECTED" in str(status):
                    raise BlockchainError(f"Transaction rejected: {status}")
        raise BlockchainError("Transaction did not reach terminal status")

    # ------------------------------------------------------------------
    # Key generation
    # ------------------------------------------------------------------

    @staticmethod
    def generate_keypair():
        """Generate a new ed25519 keypair."""
        private_key = IrohaCrypto.private_key()
        public_key = IrohaCrypto.derive_public_key(private_key)
        priv = private_key.decode() if isinstance(private_key, bytes) else private_key
        pub = public_key.decode() if isinstance(public_key, bytes) else public_key
        logger.info("Generated keypair (pub: %s...)", pub[:16])
        return priv, pub

    # ------------------------------------------------------------------
    # Account operations
    # ------------------------------------------------------------------

    def create_user(self, username):
        """
        Create a blockchain account in the configured domain.
        Returns (account_id, private_key, public_key).
        """
        private_key, public_key = self.generate_keypair()
        account_id = f"{username}@{self.domain_id}"
        admin = self._admin

        tx = admin.transaction([
            admin.command("CreateAccount",
                          account_name=username,
                          domain_id=self.domain_id,
                          public_key=public_key),
        ])
        self._send(tx)
        logger.info("Created blockchain account: %s", account_id)
        return account_id, private_key, public_key

    # ------------------------------------------------------------------
    # Asset operations
    # ------------------------------------------------------------------

    def issue_points(self, account_id, amount, description="Loyalty points issued"):
        """Mint points (admin) then transfer to target account."""
        amount_str = str(int(amount))
        admin = self._admin

        tx = admin.transaction([
            admin.command("AddAssetQuantity",
                          asset_id=self.asset_id,
                          amount=amount_str),
            admin.command("TransferAsset",
                          src_account_id=self.admin_account_id,
                          dest_account_id=account_id,
                          asset_id=self.asset_id,
                          description=description,
                          amount=amount_str),
        ])
        result = self._send(tx)
        logger.info("Issued %s points to %s", amount_str, account_id)
        return result

    def transfer_points(self, src_account_id, src_private_key,
                        dest_account_id, amount, description="Points transfer"):
        """Transfer points between two user accounts (signed by sender)."""
        amount_str = str(int(amount))
        iroha_src = Iroha(src_account_id)

        tx = iroha_src.transaction([
            iroha_src.command("TransferAsset",
                              src_account_id=src_account_id,
                              dest_account_id=dest_account_id,
                              asset_id=self.asset_id,
                              description=description,
                              amount=amount_str),
        ])
        result = self._send(tx, private_key=src_private_key)
        logger.info("Transferred %s points: %s -> %s",
                     amount_str, src_account_id, dest_account_id)
        return result

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def get_balance(self, account_id):
        """Query the loyalty points balance for an account."""
        query = self._admin.query("GetAccountAssets", account_id=account_id)
        IrohaCrypto.sign_query(query, self.admin_private_key)
        response = self.net.send_query(query)

        for asset in response.account_assets_response.account_assets:
            if asset.asset_id == self.asset_id:
                return int(asset.balance)
        return 0

    def get_transaction_history(self, account_id, page_size=100):
        """Retrieve transaction history for an account from the blockchain."""
        query = self._admin.query("GetAccountTransactions",
                                  account_id=account_id,
                                  page_size=page_size)
        IrohaCrypto.sign_query(query, self.admin_private_key)
        response = self.net.send_query(query)

        history = []
        for tx in response.transactions_response.transactions:
            for cmd in tx.payload.reduced_payload.commands:
                if cmd.HasField("transferAsset"):
                    t = cmd.transferAsset
                    history.append({
                        "from": t.src_account_id,
                        "to": t.dest_account_id,
                        "amount": t.amount,
                        "description": t.description,
                    })
                elif cmd.HasField("addAssetQuantity"):
                    a = cmd.addAssetQuantity
                    history.append({
                        "from": "system",
                        "to": account_id,
                        "amount": a.amount,
                        "description": "Points minted",
                    })
        return history
