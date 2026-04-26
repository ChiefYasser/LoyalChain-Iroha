import os
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"

"""
LoyalChain - Integration Test Scenario
Tests the full flow: create users, issue points, transfer, verify balances.

Usage:
    python test_scenario.py

Requires Iroha to be running (docker-compose up -d).
"""

import sys
import logging
from app import create_app
from app.blockchain import iroha
from config import DevelopmentConfig

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def run_test():
    app = create_app(DevelopmentConfig)

    with app.app_context():
        print("=" * 60)
        print("  LoyalChain — Integration Test Scenario")
        print("=" * 60)

        # Step 1: Create Alice and Bob
        print("\n[1/4] Creating user: alice@test")
        alice_id, alice_key, _ = iroha.create_user("alice")
        print(f"       -> Account: {alice_id}")

        print("\n[2/4] Creating user: bob@test")
        bob_id, bob_key, _ = iroha.create_user("bob")
        print(f"       -> Account: {bob_id}")

        # Step 2: Issue 100 points to Alice
        print("\n[3/4] Issuing 100 points to alice@test")
        iroha.issue_points(alice_id, 100, description="[reward] Welcome bonus")

        # Step 3: Transfer 30 points from Alice to Bob
        print("\n[4/4] Transferring 30 points: alice -> bob")
        iroha.transfer_points(alice_id, alice_key, bob_id, 30,
                              description="[transfer] Thanks for lunch!")

        # Step 4: Verify balances
        print("\n" + "-" * 60)
        print("  Verifying final balances...")
        print("-" * 60)

        alice_balance = iroha.get_balance(alice_id)
        bob_balance = iroha.get_balance(bob_id)

        print(f"  Alice balance: {alice_balance} (expected: 70)")
        print(f"  Bob balance:   {bob_balance} (expected: 30)")

        success = True
        if alice_balance != 70:
            print(f"  FAIL: Alice balance is {alice_balance}, expected 70")
            success = False
        if bob_balance != 30:
            print(f"  FAIL: Bob balance is {bob_balance}, expected 30")
            success = False

        # Show transaction history
        print("\n  Alice's transaction history:")
        for tx in iroha.get_transaction_history(alice_id):
            print(f"    {tx['from']} -> {tx['to']}: {tx['amount']} ({tx['description']})")

        print("\n" + "=" * 60)
        if success:
            print("  ALL TESTS PASSED")
        else:
            print("  SOME TESTS FAILED")
        print("=" * 60)

        return 0 if success else 1


if __name__ == "__main__":
    sys.exit(run_test())
