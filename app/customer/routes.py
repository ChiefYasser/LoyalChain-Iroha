import io
import base64
import logging
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from app.customer import customer_bp
from app.extensions import db
from app.models import User, UserRole, Transaction
from app.blockchain import BlockchainError

logger = logging.getLogger(__name__)


def _get_iroha():
    from app.blockchain import iroha
    return iroha


@customer_bp.route("/dashboard")
@login_required
def dashboard():
    balance = 0
    try:
        balance = _get_iroha().get_balance(current_user.iroha_account_id)
    except Exception:
        # In demo mode, compute balance from local transactions
        earned = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.to_account == current_user.iroha_account_id
        ).scalar() or 0
        spent = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.from_account == current_user.iroha_account_id
        ).scalar() or 0
        balance = earned - spent

    tx_count = Transaction.query.filter(
        db.or_(
            Transaction.from_account == current_user.iroha_account_id,
            Transaction.to_account == current_user.iroha_account_id,
        )
    ).count()

    recent_txs = Transaction.query.filter(
        db.or_(
            Transaction.from_account == current_user.iroha_account_id,
            Transaction.to_account == current_user.iroha_account_id,
        )
    ).order_by(Transaction.timestamp.desc()).limit(10).all()

    qr_data = _generate_qr(current_user.iroha_account_id)

    return render_template("customer/dashboard.html",
                           balance=balance,
                           total_earned=current_user.total_earned,
                           total_spent=current_user.total_spent,
                           tx_count=tx_count,
                           recent_txs=recent_txs,
                           qr_data=qr_data)


@customer_bp.route("/transfer", methods=["GET", "POST"])
@login_required
def transfer():
    users_list = User.query.filter(
        User.id != current_user.id,
        User.is_active == True,  # noqa: E712
        User.role != UserRole.ADMIN,
    ).order_by(User.username).all()

    if request.method == "POST":
        dest_account = request.form.get("dest_account", "").strip()
        amount = request.form.get("amount", "0").strip()
        description = request.form.get("description", "").strip() or "Points transfer"
        category = request.form.get("category", "transfer")

        if not dest_account or not amount.isdigit() or int(amount) <= 0:
            flash("Valid recipient and positive amount required.", "danger")
            return redirect(url_for("customer.transfer"))

        try:
            _get_iroha().transfer_points(
                current_user.iroha_account_id,
                current_user.iroha_private_key,
                dest_account,
                int(amount),
                description=f"[{category}] {description}",
            )

            dest_user = User.query.filter_by(iroha_account_id=dest_account).first()
            tx = Transaction(
                from_account=current_user.iroha_account_id,
                to_account=dest_account,
                from_user_id=current_user.id,
                to_user_id=dest_user.id if dest_user else None,
                amount=int(amount),
                category=category,
                description=description,
            )
            db.session.add(tx)
            current_user.total_spent += int(amount)
            if dest_user:
                dest_user.total_earned += int(amount)
            db.session.commit()

            flash(f"Sent {amount} points to {dest_account}.", "success")
        except Exception as e:
            logger.error("Transfer failed: %s", e)
            flash(f"Transfer failed: {e}", "danger")

        return redirect(url_for("customer.dashboard"))

    return render_template("customer/transfer.html", users=users_list)


@customer_bp.route("/history")
@login_required
def history():
    page = request.args.get("page", 1, type=int)
    category = request.args.get("category", "all")

    query = Transaction.query.filter(
        db.or_(
            Transaction.from_account == current_user.iroha_account_id,
            Transaction.to_account == current_user.iroha_account_id,
        )
    )
    if category != "all":
        query = query.filter_by(category=category)

    txs = query.order_by(Transaction.timestamp.desc()).paginate(page=page, per_page=20)
    return render_template("customer/history.html", txs=txs, category=category)


def _generate_qr(data):
    """Generate a QR code as base64-encoded PNG."""
    try:
        import qrcode
        img = qrcode.make(data)
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode()
    except Exception:
        logger.warning("QR code generation failed (qrcode package may not be installed)")
        return None
