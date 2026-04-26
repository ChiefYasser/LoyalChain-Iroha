import logging
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from app.merchant import merchant_bp
from app.decorators import merchant_required
from app.extensions import db
from app.models import User, UserRole, Transaction
from app.blockchain import BlockchainError

logger = logging.getLogger(__name__)


def _get_iroha():
    from app.blockchain import iroha
    return iroha


@merchant_bp.route("/")
@login_required
@merchant_required
def dashboard():
    issued_txs = Transaction.query.filter_by(merchant_id=current_user.id).all()
    total_issued = sum(tx.amount for tx in issued_txs)
    customer_ids = {tx.to_user_id for tx in issued_txs if tx.to_user_id}
    customers = User.query.filter(User.id.in_(customer_ids)).all() if customer_ids else []
    recent_txs = Transaction.query.filter_by(merchant_id=current_user.id)\
        .order_by(Transaction.timestamp.desc()).limit(20).all()

    return render_template("merchant/dashboard.html",
                           total_issued=total_issued,
                           num_customers=len(customers),
                           tx_count=len(issued_txs),
                           recent_txs=recent_txs,
                           customers=customers)


@merchant_bp.route("/issue", methods=["GET", "POST"])
@login_required
@merchant_required
def issue_points():
    customers = User.query.filter_by(role=UserRole.CUSTOMER, is_active=True)\
        .order_by(User.username).all()

    if request.method == "POST":
        account_id = request.form.get("account_id", "").strip()
        amount = request.form.get("amount", "0").strip()
        category = request.form.get("category", "purchase")
        description = request.form.get("description", "").strip()

        if not account_id or not amount.isdigit() or int(amount) <= 0:
            flash("Valid customer and positive amount required.", "danger")
            return redirect(url_for("merchant.issue_points"))

        merchant_label = current_user.merchant_name or current_user.username
        desc = f"[{category}] {description}" if description else f"[{category}] {merchant_label}"

        try:
            _get_iroha().issue_points(account_id, int(amount), description=desc)

            customer = User.query.filter_by(iroha_account_id=account_id).first()
            tx = Transaction(
                from_account=current_user.iroha_account_id,
                to_account=account_id,
                from_user_id=current_user.id,
                to_user_id=customer.id if customer else None,
                amount=int(amount),
                category=category,
                description=description or f"Points from {merchant_label}",
                merchant_id=current_user.id,
            )
            db.session.add(tx)
            if customer:
                customer.total_earned += int(amount)
            db.session.commit()

            flash(f"Issued {amount} points to {account_id}.", "success")
        except Exception as e:
            logger.error("Merchant issue failed: %s", e)
            flash(f"Error issuing points: {e}", "danger")

        return redirect(url_for("merchant.issue_points"))

    return render_template("merchant/issue.html", customers=customers)


@merchant_bp.route("/customers")
@login_required
@merchant_required
def customers():
    issued_txs = Transaction.query.filter_by(merchant_id=current_user.id).all()
    customer_ids = {tx.to_user_id for tx in issued_txs if tx.to_user_id}
    customer_list = User.query.filter(User.id.in_(customer_ids)).all() if customer_ids else []

    customer_stats = {}
    for c in customer_list:
        txs = [tx for tx in issued_txs if tx.to_user_id == c.id]
        customer_stats[c.id] = {
            "total_points": sum(tx.amount for tx in txs),
            "tx_count": len(txs),
        }

    return render_template("merchant/customers.html",
                           customers=customer_list,
                           stats=customer_stats)
