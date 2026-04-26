import logging
from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user

from app.auth import auth_bp
from app.auth.forms import LoginForm, RegisterForm
from app.extensions import db
from app.models import User, UserRole
from app.blockchain import BlockchainError

logger = logging.getLogger(__name__)


def _get_iroha():
    """Late import to get the current iroha client (may have been swapped to demo)."""
    from app.blockchain import iroha
    return iroha


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(_default_route()))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.lower()).first()
        if user and user.check_password(form.password.data):
            if not user.is_active:
                flash("Your account has been deactivated. Contact an administrator.", "danger")
                return redirect(url_for("auth.login"))
            login_user(user, remember=form.remember_me.data)
            logger.info("User %s logged in", user.username)
            next_page = request.args.get("next")
            return redirect(next_page or url_for(_default_route(user)))
        flash("Invalid username or password.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for(_default_route()))

    form = RegisterForm()
    if form.validate_on_submit():
        username = form.username.data.strip().lower()
        role = UserRole(form.role.data)

        try:
            account_id, private_key, public_key = _get_iroha().create_user(username)
        except Exception as e:
            logger.error("Blockchain account creation failed: %s", e)
            flash("Failed to create blockchain account. Please try again.", "danger")
            return render_template("auth/register.html", form=form)

        user = User(
            username=username,
            email=form.email.data.strip().lower(),
            role=role,
            iroha_account_id=account_id,
            iroha_private_key=private_key,
            iroha_public_key=public_key,
            merchant_name=form.merchant_name.data.strip() if role == UserRole.MERCHANT else None,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        logger.info("Registered new user: %s (%s)", username, role.value)
        flash("Account created successfully! Please sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logger.info("User %s logged out", current_user.username)
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


def _default_route(user=None):
    """Return the default landing route for a user's role."""
    u = user or current_user
    if u.role == UserRole.ADMIN:
        return "admin.dashboard"
    if u.role == UserRole.MERCHANT:
        return "merchant.dashboard"
    return "customer.dashboard"
