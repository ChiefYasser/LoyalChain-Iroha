import enum
from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


class UserRole(enum.Enum):
    CUSTOMER = "customer"
    MERCHANT = "merchant"
    ADMIN = "admin"


class TierLevel(enum.Enum):
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"


TIER_THRESHOLDS = {
    TierLevel.BRONZE: 0,
    TierLevel.SILVER: 1000,
    TierLevel.GOLD: 5000,
    TierLevel.PLATINUM: 10000,
}

TIER_COLORS = {
    TierLevel.BRONZE: "#cd7f32",
    TierLevel.SILVER: "#c0c0c0",
    TierLevel.GOLD: "#ffd700",
    TierLevel.PLATINUM: "#b9f2ff",
}


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.Enum(UserRole), default=UserRole.CUSTOMER, nullable=False)

    # Iroha blockchain identity
    iroha_account_id = db.Column(db.String(120), unique=True, nullable=False)
    iroha_private_key = db.Column(db.String(256), nullable=False)
    iroha_public_key = db.Column(db.String(256), nullable=False)

    # Loyalty tracking
    total_earned = db.Column(db.Integer, default=0)
    total_spent = db.Column(db.Integer, default=0)

    # Account metadata
    merchant_name = db.Column(db.String(120), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    transactions_sent = db.relationship(
        "Transaction", foreign_keys="Transaction.from_user_id", backref="sender", lazy="dynamic"
    )
    transactions_received = db.relationship(
        "Transaction", foreign_keys="Transaction.to_user_id", backref="receiver", lazy="dynamic"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def tier(self):
        if self.total_earned >= TIER_THRESHOLDS[TierLevel.PLATINUM]:
            return TierLevel.PLATINUM
        if self.total_earned >= TIER_THRESHOLDS[TierLevel.GOLD]:
            return TierLevel.GOLD
        if self.total_earned >= TIER_THRESHOLDS[TierLevel.SILVER]:
            return TierLevel.SILVER
        return TierLevel.BRONZE

    @property
    def tier_color(self):
        return TIER_COLORS[self.tier]

    @property
    def tier_progress(self):
        """Percentage progress toward the next tier."""
        current = self.total_earned
        levels = [
            (TierLevel.PLATINUM, TIER_THRESHOLDS[TierLevel.PLATINUM]),
            (TierLevel.GOLD, TIER_THRESHOLDS[TierLevel.GOLD]),
            (TierLevel.SILVER, TIER_THRESHOLDS[TierLevel.SILVER]),
            (TierLevel.BRONZE, TIER_THRESHOLDS[TierLevel.BRONZE]),
        ]
        for i, (tier, threshold) in enumerate(levels):
            if current >= threshold:
                if i == 0:
                    return 100  # max tier
                next_threshold = levels[i - 1][1]
                return int((current - threshold) / (next_threshold - threshold) * 100)
        return 0

    @property
    def next_tier(self):
        order = [TierLevel.BRONZE, TierLevel.SILVER, TierLevel.GOLD, TierLevel.PLATINUM]
        idx = order.index(self.tier)
        if idx < len(order) - 1:
            return order[idx + 1]
        return None

    @property
    def points_to_next_tier(self):
        nxt = self.next_tier
        if nxt is None:
            return 0
        return TIER_THRESHOLDS[nxt] - self.total_earned


class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    from_account = db.Column(db.String(120), nullable=False)
    to_account = db.Column(db.String(120), nullable=False)
    from_user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    to_user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    amount = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(50), default="transfer")
    description = db.Column(db.String(256), default="")
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    merchant_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)

    CATEGORIES = {
        "purchase": {"label": "Purchase", "color": "success", "icon": "cart"},
        "reward": {"label": "Reward", "color": "primary", "icon": "gift"},
        "transfer": {"label": "Transfer", "color": "warning", "icon": "arrow-left-right"},
        "redemption": {"label": "Redemption", "color": "danger", "icon": "bag-check"},
    }

    @property
    def category_info(self):
        return self.CATEGORIES.get(self.category, self.CATEGORIES["transfer"])
