"""
LoyalChain - Iroha Blockchain Client
Handles all interactions with the Hyperledger Iroha network.
"""

import os
import logging
from iroha import Iroha, IrohaCrypto, IrohaGrpc

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

IROHA_HOST = os.getenv("IROHA_HOST", "localhost")
IROHA_PORT = os.getenv("IROHA_PORT", "50051")
ADMIN_ACCOUNT_ID = os.getenv("ADMIN_ACCOUNT_ID", "admin@test")
ADMIN_PRIVATE_KEY = os.getenv("ADMIN_PRIVATE_KEY")

net = IrohaGrpc(f"{IROHA_HOST}:{IROHA_PORT}")
iroha_admin = Iroha(ADMIN_ACCOUNT_ID)

ASSET_ID = "points#test"
DOMAIN_ID = "test"


def send_transaction(tx):
    """Sign with admin key and send a transaction, then wait for commit."""
    IrohaCrypto.sign_transaction(tx, ADMIN_PRIVATE_KEY)
    net.send_tx(tx)
    status_stream = net.tx_status_stream(tx)
    for status in status_stream:
        logger.info("Tx status: %s", status)
        if status[0] in ("COMMITTED", "REJECTED"):
            return status
    return None


def send_transaction_with_key(tx, private_key):
    """Sign with a specific private key and send a transaction."""
    IrohaCrypto.sign_transaction(tx, private_key)
    net.send_tx(tx)
    status_stream = net.tx_status_stream(tx)
    for status in status_stream:
        logger.info("Tx status: %s", status)
        if status[0] in ("COMMITTED", "REJECTED"):
            return status
    return None


def generate_keypair():
    """Generate a new ed25519 keypair for a user."""
    private_key = IrohaCrypto.private_key()
    public_key = IrohaCrypto.derive_public_key(private_key)
    logger.info("Generated new keypair (public: %s...)", public_key[:16])
    return private_key.decode() if isinstance(private_key, bytes) else private_key, \
           public_key.decode() if isinstance(public_key, bytes) else public_key


def create_user(username):
    """
    Create a new user account in the 'test' domain.
    Returns (account_id, private_key, public_key).
    """
    private_key, public_key = generate_keypair()
    account_id = f"{username}@{DOMAIN_ID}"

    tx = iroha_admin.transaction([
        iroha_admin.command("CreateAccount", account_name=username,
                           domain_id=DOMAIN_ID, public_key=public_key)
    ])
    status = send_transaction(tx)
    logger.info("create_user(%s) -> %s", account_id, status)
    return account_id, private_key, public_key


def issue_points(account_id, amount):
    """
    Mint new loyalty points and assign them to an account.
    Two-step: add asset qty to admin, then transfer to target account.
    """
    amount_str = str(int(amount))

    tx = iroha_admin.transaction([
        iroha_admin.command("AddAssetQuantity", asset_id=ASSET_ID,
                           amount=amount_str),
        iroha_admin.command("TransferAsset",
                           src_account_id=ADMIN_ACCOUNT_ID,
                           dest_account_id=account_id,
                           asset_id=ASSET_ID,
                           description=f"Issue {amount_str} loyalty points",
                           amount=amount_str),
    ])
    status = send_transaction(tx)
    logger.info("issue_points(%s, %s) -> %s", account_id, amount_str, status)
    return status


def transfer_points(src_account_id, src_private_key, dest_account_id, amount):
    """
    Transfer loyalty points between two user accounts.
    Signed with the sender's private key.
    """
    amount_str = str(int(amount))
    iroha_src = Iroha(src_account_id)

    tx = iroha_src.transaction([
        iroha_src.command("TransferAsset",
                         src_account_id=src_account_id,
                         dest_account_id=dest_account_id,
                         asset_id=ASSET_ID,
                         description=f"Transfer {amount_str} points",
                         amount=amount_str),
    ])
    status = send_transaction_with_key(tx, src_private_key)
    logger.info("transfer_points(%s -> %s, %s) -> %s",
                src_account_id, dest_account_id, amount_str, status)
    return status


def get_balance(account_id):
    """Query the loyalty points balance for an account."""
    query = iroha_admin.query("GetAccountAssets",
                             account_id=account_id)
    IrohaCrypto.sign_query(query, ADMIN_PRIVATE_KEY)

    response = net.send_query(query)
    assets = response.account_assets_response.account_assets

    for asset in assets:
        if asset.asset_id == ASSET_ID:
            logger.info("get_balance(%s) = %s", account_id, asset.balance)
            return int(asset.balance)

    logger.info("get_balance(%s) = 0 (no asset found)", account_id)
    return 0


def get_transaction_history(account_id):
    """Retrieve the transaction history for an account."""
    query = iroha_admin.query("GetAccountTransactions",
                             account_id=account_id,
                             page_size=100)
    IrohaCrypto.sign_query(query, ADMIN_PRIVATE_KEY)

    response = net.send_query(query)
    transactions = response.transactions_response.transactions

    history = []
    for tx in transactions:
        commands = tx.payload.reduced_payload.commands
        for cmd in commands:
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

    logger.info("get_transaction_history(%s) -> %d entries",
                account_id, len(history))
    return history
