"""
LoyalChain - Test Scenario
Automatically creates users, issues points, transfers, and verifies balances.

Usage:
    python test_scenario.py
"""

import sys
import logging
import iroha_client

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def run_test():
    print("=" * 60)
    print("  LoyalChain - Test Scenario")
    print("=" * 60)

    # Step 1: Create Alice and Bob
    print("\n[1/4] Creating user: alice@test")
    alice_id, alice_key, _ = iroha_client.create_user("alice")
    print(f"       -> Account: {alice_id}")

    print("\n[2/4] Creating user: bob@test")
    bob_id, bob_key, _ = iroha_client.create_user("bob")
    print(f"       -> Account: {bob_id}")

    # Step 2: Issue 100 points to Alice
    print("\n[3/4] Issuing 100 points to alice@test")
    iroha_client.issue_points(alice_id, 100)

    # Step 3: Transfer 30 points from Alice to Bob
    print("\n[4/4] Transferring 30 points: alice -> bob")
    iroha_client.transfer_points(alice_id, alice_key, bob_id, 30)

    # Step 4: Verify balances
    print("\n" + "-" * 60)
    print("  Verifying final balances...")
    print("-" * 60)

    alice_balance = iroha_client.get_balance(alice_id)
    bob_balance = iroha_client.get_balance(bob_id)

    print(f"  Alice balance: {alice_balance} (expected: 70)")
    print(f"  Bob balance:   {bob_balance} (expected: 30)")

    # Assertions
    success = True
    if alice_balance != 70:
        print(f"  FAIL: Alice balance is {alice_balance}, expected 70")
        success = False
    if bob_balance != 30:
        print(f"  FAIL: Bob balance is {bob_balance}, expected 30")
        success = False

    print("\n" + "=" * 60)
    if success:
        print("  ALL TESTS PASSED")
    else:
        print("  SOME TESTS FAILED")
    print("=" * 60)

    # Show transaction history
    print("\n  Alice's transaction history:")
    for tx in iroha_client.get_transaction_history(alice_id):
        print(f"    {tx['from']} -> {tx['to']}: {tx['amount']} ({tx['description']})")

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(run_test())
