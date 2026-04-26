from app.models import User, UserRole, TierLevel, Transaction


def test_password_hashing():
    user = User(username="test", email="t@t.com",
                iroha_account_id="test@test",
                iroha_private_key="k", iroha_public_key="p")
    user.set_password("secret")
    assert user.check_password("secret")
    assert not user.check_password("wrong")


def test_tier_bronze():
    user = User(username="t", email="t@t.com",
                iroha_account_id="t@test",
                iroha_private_key="k", iroha_public_key="p",
                total_earned=0)
    assert user.tier == TierLevel.BRONZE


def test_tier_silver():
    user = User(username="t", email="t@t.com",
                iroha_account_id="t@test",
                iroha_private_key="k", iroha_public_key="p",
                total_earned=1000)
    assert user.tier == TierLevel.SILVER


def test_tier_gold():
    user = User(username="t", email="t@t.com",
                iroha_account_id="t@test",
                iroha_private_key="k", iroha_public_key="p",
                total_earned=5000)
    assert user.tier == TierLevel.GOLD


def test_tier_platinum():
    user = User(username="t", email="t@t.com",
                iroha_account_id="t@test",
                iroha_private_key="k", iroha_public_key="p",
                total_earned=10000)
    assert user.tier == TierLevel.PLATINUM


def test_tier_progress():
    user = User(username="t", email="t@t.com",
                iroha_account_id="t@test",
                iroha_private_key="k", iroha_public_key="p",
                total_earned=500)
    assert user.tier == TierLevel.BRONZE
    assert user.next_tier == TierLevel.SILVER
    assert user.points_to_next_tier == 500
    assert user.tier_progress == 50


def test_default_role():
    user = User(username="t", email="t@t.com",
                iroha_account_id="t@test",
                iroha_private_key="k", iroha_public_key="p")
    assert user.role == UserRole.CUSTOMER


def test_transaction_category_info():
    tx = Transaction(from_account="a@test", to_account="b@test",
                     amount=100, category="purchase")
    info = tx.category_info
    assert info["label"] == "Purchase"
    assert info["color"] == "success"
