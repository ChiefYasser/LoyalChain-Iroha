import logging
from flask import Flask, redirect, url_for
from config import DevelopmentConfig

from app.extensions import db, login_manager, csrf


def create_app(config_class=None):
    app = Flask(__name__,
                template_folder="templates",
                static_folder="static")

    # Load config
    if config_class is None:
        config_class = DevelopmentConfig
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Initialize blockchain client (auto-fallback to demo mode)
    from app.blockchain import init_blockchain
    with app.app_context():
        init_blockchain(app)

    # Register blueprints
    from app.auth import auth_bp
    from app.admin import admin_bp
    from app.merchant import merchant_bp
    from app.customer import customer_bp
    from app.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(merchant_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(api_bp)

    # User loader for Flask-Login
    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Root redirect
    @app.route("/")
    def index():
        return redirect(url_for("auth.login"))

    # Create database tables
    with app.app_context():
        db.create_all()
        _seed_admin(app)

    # Setup logging
    _setup_logging(app)

    return app


def _seed_admin(app):
    """Create default admin account if it doesn't exist."""
    from app.models import User, UserRole

    if User.query.filter_by(role=UserRole.ADMIN).first():
        return

    admin = User(
        username="admin",
        email="admin@loyalchain.local",
        role=UserRole.ADMIN,
        iroha_account_id=app.config["ADMIN_ACCOUNT_ID"],
        iroha_private_key=app.config.get("ADMIN_PRIVATE_KEY", "demo_key"),
        iroha_public_key="313a07e6384776ed95447710d15e59148473ccfc052a681317a72a69f2a49910",
    )
    admin.set_password("admin123")
    db.session.add(admin)
    db.session.commit()
    logging.getLogger(__name__).info("Seeded default admin account (admin / admin123)")


def _setup_logging(app):
    handler = logging.StreamHandler()
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s")
    handler.setFormatter(formatter)
    logging.getLogger().addHandler(handler)
    logging.getLogger().setLevel(logging.INFO)
