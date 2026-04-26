import logging
from datetime import datetime, timedelta, timezone
from flask import jsonify, request
from flask_login import login_required, current_user

from app.api import api_bp
from app.extensions import db
from app.models import User, UserRole, Transaction

logger = logging.getLogger(__name__)


def _get_iroha():
    from app.blockchain import iroha
    return iroha


@api_bp.route("/balance/<account_id>")
@login_required
def balance(account_id):
    try:
        bal = _get_iroha().get_balance(account_id)
        return jsonify({"account_id": account_id, "balance": bal})
    except Exception as e:
        logger.warning("Balance query failed: %s", e)
        # Fallback: compute from local transaction log
        earned = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.to_account == account_id
        ).scalar() or 0
        spent = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.from_account == account_id
        ).scalar() or 0
        return jsonify({"account_id": account_id, "balance": earned - spent})


@api_bp.route("/chart/volume")
@login_required
def chart_volume():
    """Transaction volume over the last N days."""
    days = request.args.get("days", 30, type=int)
    since = datetime.now(timezone.utc) - timedelta(days=days)

    rows = db.session.query(
        db.func.date(Transaction.timestamp).label("day"),
        db.func.count(Transaction.id).label("count"),
        db.func.sum(Transaction.amount).label("total"),
    ).filter(Transaction.timestamp >= since)\
     .group_by(db.func.date(Transaction.timestamp))\
     .order_by(db.func.date(Transaction.timestamp)).all()

    labels = [str(r.day) for r in rows]
    counts = [r.count for r in rows]
    totals = [int(r.total or 0) for r in rows]

    return jsonify({"labels": labels, "counts": counts, "totals": totals})


@api_bp.route("/chart/categories")
@login_required
def chart_categories():
    """Category breakdown for the current user or all (admin)."""
    if current_user.role == UserRole.ADMIN:
        query = Transaction.query
    else:
        query = Transaction.query.filter(
            db.or_(
                Transaction.from_account == current_user.iroha_account_id,
                Transaction.to_account == current_user.iroha_account_id,
            )
        )

    rows = query.with_entities(
        Transaction.category, db.func.count(Transaction.id)
    ).group_by(Transaction.category).all()

    return jsonify({
        "labels": [r[0] for r in rows],
        "data": [r[1] for r in rows],
    })


@api_bp.route("/chart/top-users")
@login_required
def chart_top_users():
    """Top users by total earned points."""
    users = User.query.filter(User.role != UserRole.ADMIN)\
        .order_by(User.total_earned.desc()).limit(10).all()

    return jsonify({
        "labels": [u.username for u in users],
        "data": [u.total_earned for u in users],
    })


@api_bp.route("/chart/balance-history/<account_id>")
@login_required
def chart_balance_history(account_id):
    """Approximate daily balance history from transaction log."""
    days = request.args.get("days", 30, type=int)
    since = datetime.now(timezone.utc) - timedelta(days=days)

    txs = Transaction.query.filter(
        Transaction.timestamp >= since,
        db.or_(
            Transaction.from_account == account_id,
            Transaction.to_account == account_id,
        )
    ).order_by(Transaction.timestamp).all()

    # Build cumulative balance from transactions
    balance = 0
    labels = []
    balances = []

    for tx in txs:
        day = tx.timestamp.strftime("%Y-%m-%d")
        if tx.to_account == account_id:
            balance += tx.amount
        else:
            balance -= tx.amount
        # Only keep latest balance per day
        if labels and labels[-1] == day:
            balances[-1] = balance
        else:
            labels.append(day)
            balances.append(balance)

    # Add today if not present
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if not labels or labels[-1] != today:
        labels.append(today)
        balances.append(balance)

    return jsonify({"labels": labels, "data": balances})


@api_bp.route("/stats/system")
@login_required
def system_stats():
    """System-wide stats for admin dashboard."""
    total_users = User.query.count()
    total_txs = Transaction.query.count()

    today = datetime.now(timezone.utc).date()
    txs_today = Transaction.query.filter(
        db.func.date(Transaction.timestamp) == today
    ).count()

    return jsonify({
        "total_users": total_users,
        "total_transactions": total_txs,
        "transactions_today": txs_today,
    })
