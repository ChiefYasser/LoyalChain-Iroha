import pytest
from app import create_app
from app.extensions import db as _db
from app.models import User, UserRole
from config import TestingConfig


class DemoTestConfig(TestingConfig):
    FORCE_DEMO_MODE = True


@pytest.fixture(scope="session")
def app():
    """Create the Flask application for testing."""
    application = create_app(DemoTestConfig)
    yield application


@pytest.fixture(autouse=True)
def db(app):
    """Provide a clean database for each test."""
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.rollback()
        _db.drop_all()


@pytest.fixture
def client(app):
    """Flask test client."""
    return app.test_client()


@pytest.fixture
def admin_user(db):
    """Create an admin user."""
    user = User.query.filter_by(username="admin").first()
    if not user:
        user = User(
            username="admin",
            email="admin@test.local",
            role=UserRole.ADMIN,
            iroha_account_id="admin@test",
            iroha_private_key="testkey",
            iroha_public_key="testpub",
        )
        user.set_password("admin123")
        db.session.add(user)
        db.session.commit()
    return user


@pytest.fixture
def customer_user(db):
    """Create a customer user."""
    user = User(
        username="alice",
        email="alice@test.local",
        role=UserRole.CUSTOMER,
        iroha_account_id="alice@test",
        iroha_private_key="alicekey",
        iroha_public_key="alicepub",
    )
    user.set_password("password123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def merchant_user(db):
    """Create a merchant user."""
    user = User(
        username="shopowner",
        email="shop@test.local",
        role=UserRole.MERCHANT,
        iroha_account_id="shopowner@test",
        iroha_private_key="shopkey",
        iroha_public_key="shoppub",
        merchant_name="Coffee Shop",
    )
    user.set_password("password123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def auth_client(client, customer_user):
    """Logged-in customer test client."""
    client.post("/auth/login", data={
        "username": "alice",
        "password": "password123",
    }, follow_redirects=True)
    return client


@pytest.fixture
def admin_client(client, admin_user):
    """Logged-in admin test client."""
    client.post("/auth/login", data={
        "username": "admin",
        "password": "admin123",
    }, follow_redirects=True)
    return client
