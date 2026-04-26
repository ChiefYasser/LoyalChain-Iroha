import csv
import io
import logging
from datetime import datetime, timezone
from flask import render_template, request, redirect, url_for, flash, Response
from flask_login import login_required

from app.admin import admin_bp
from app.decorators import admin_required
from app.extensions import db
from app.models import User, UserRole, Transaction
from app.blockchain import BlockchainError

logger = logging.getLogger(__name__)


def _get_iroha():
    from app.blockchain import iroha
    return iroha


@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    total_users = User.query.count()
    total_merchants = User.query.filter_by(role=UserRole.MERCHANT).count()
    total_customers = User.query.filter_by(role=UserRole.CUSTOMER).count()
    total_txs = Transaction.query.count()
    total_circulation = db.session.query(db.func.sum(Transaction.amount)).filter(
        Transaction.category.in_(["reward", "purchase"])
    ).scalar() or 0

    recent_txs = Transaction.query.order_by(Transaction.timestamp.desc()).limit(20).all()
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()

    return render_template("admin/dashboard.html",
                           total_users=total_users,
                           total_merchants=total_merchants,
                           total_customers=total_customers,
                           total_txs=total_txs,
                           total_circulation=total_circulation,
                           recent_txs=recent_txs,
                           recent_users=recent_users)


@admin_bp.route("/users")
@login_required
@admin_required
def users():
    role_filter = request.args.get("role", "all")
    search = request.args.get("q", "").strip()

    query = User.query
    if role_filter != "all":
        try:
            query = query.filter_by(role=UserRole(role_filter))
        except ValueError:
            pass
    if search:
        query = query.filter(
            db.or_(User.username.ilike(f"%{search}%"), User.email.ilike(f"%{search}%"))
        )

    all_users = query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=all_users,
                           role_filter=role_filter, search=search)


@admin_bp.route("/users/<int:user_id>/role", methods=["POST"])
@login_required
@admin_required
def change_role(user_id):
    user = User.query.get_or_404(user_id)
    new_role = request.form.get("role")
    try:
        user.role = UserRole(new_role)
        db.session.commit()
        flash(f"Role for {user.username} changed to {new_role}.", "success")
    except ValueError:
        flash("Invalid role.", "danger")
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required
@admin_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    status = "activated" if user.is_active else "deactivated"
    flash(f"User {user.username} has been {status}.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/issue", methods=["GET", "POST"])
@login_required
@admin_required
def issue_points():
    users_list = User.query.filter(User.role != UserRole.ADMIN).order_by(User.username).all()

    if request.method == "POST":
        account_id = request.form.get("account_id", "").strip()
        amount = request.form.get("amount", "0").strip()
        category = request.form.get("category", "reward")
        description = request.form.get("description", "Admin issued points").strip()

        if not account_id or not amount.isdigit() or int(amount) <= 0:
            flash("Valid account and positive amount required.", "danger")
            return redirect(url_for("admin.issue_points"))

        try:
            _get_iroha().issue_points(account_id, int(amount),
                                      description=f"[{category}] {description}")

            user = User.query.filter_by(iroha_account_id=account_id).first()
            tx = Transaction(
                from_account="admin@test",
                to_account=account_id,
                from_user_id=None,
                to_user_id=user.id if user else None,
                amount=int(amount),
                category=category,
                description=description,
            )
            db.session.add(tx)
            if user:
                user.total_earned += int(amount)
            db.session.commit()

            flash(f"Issued {amount} points to {account_id}.", "success")
        except Exception as e:
            logger.error("Issue points failed: %s", e)
            flash(f"Error issuing points: {e}", "danger")

        return redirect(url_for("admin.issue_points"))

    return render_template("admin/issue.html", users=users_list)


@admin_bp.route("/transactions")
@login_required
@admin_required
def transactions():
    page = request.args.get("page", 1, type=int)
    category = request.args.get("category", "all")
    search = request.args.get("q", "").strip()

    query = Transaction.query
    if category != "all":
        query = query.filter_by(category=category)
    if search:
        query = query.filter(
            db.or_(
                Transaction.from_account.ilike(f"%{search}%"),
                Transaction.to_account.ilike(f"%{search}%"),
                Transaction.description.ilike(f"%{search}%"),
            )
        )

    txs = query.order_by(Transaction.timestamp.desc()).paginate(page=page, per_page=25)
    return render_template("admin/transactions.html", txs=txs,
                           category=category, search=search)


@admin_bp.route("/export/transactions")
@login_required
@admin_required
def export_transactions():
    txs = Transaction.query.order_by(Transaction.timestamp.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "From", "To", "Amount", "Category", "Description", "Timestamp"])
    for tx in txs:
        writer.writerow([tx.id, tx.from_account, tx.to_account, tx.amount,
                         tx.category, tx.description, tx.timestamp.isoformat()])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment;filename=transactions_{datetime.now(timezone.utc).strftime('%Y%m%d')}.csv"}
    )
