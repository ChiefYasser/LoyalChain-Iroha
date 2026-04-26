"""
LoyalChain - Flask Web Application
Provides a web UI and API for the loyalty point system.
"""

import os
import logging
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from dotenv import load_dotenv

import iroha_client

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret")

logger = logging.getLogger(__name__)

# In-memory store for user private keys (demo only — use a vault in production)
user_keys = {}


@app.route("/")
def index():
    """Dashboard home page."""
    return render_template("index.html", users=list(user_keys.keys()))


@app.route("/create_user", methods=["POST"])
def create_user():
    """Create a new user on the blockchain."""
    username = request.form.get("username", "").strip().lower()
    if not username:
        flash("Username is required.", "danger")
        return redirect(url_for("index"))

    account_id = f"{username}@test"
    if account_id in user_keys:
        flash(f"User '{account_id}' already exists locally.", "warning")
        return redirect(url_for("index"))

    try:
        account_id, private_key, public_key = iroha_client.create_user(username)
        user_keys[account_id] = private_key
        flash(f"User '{account_id}' created successfully.", "success")
    except Exception as e:
        logger.exception("Failed to create user")
        flash(f"Error creating user: {e}", "danger")

    return redirect(url_for("index"))


@app.route("/issue_points", methods=["POST"])
def issue_points():
    """Issue (mint) loyalty points to a user."""
    account_id = request.form.get("account_id", "").strip()
    amount = request.form.get("amount", "0").strip()

    if not account_id or not amount.isdigit() or int(amount) <= 0:
        flash("Valid account ID and positive amount required.", "danger")
        return redirect(url_for("index"))

    try:
        iroha_client.issue_points(account_id, int(amount))
        flash(f"Issued {amount} points to {account_id}.", "success")
    except Exception as e:
        logger.exception("Failed to issue points")
        flash(f"Error issuing points: {e}", "danger")

    return redirect(url_for("index"))


@app.route("/transfer_points", methods=["POST"])
def transfer_points():
    """Transfer points from one user to another."""
    src_account = request.form.get("src_account", "").strip()
    dest_account = request.form.get("dest_account", "").strip()
    amount = request.form.get("amount", "0").strip()

    if not src_account or not dest_account or not amount.isdigit() or int(amount) <= 0:
        flash("All fields are required with a valid positive amount.", "danger")
        return redirect(url_for("index"))

    if src_account not in user_keys:
        flash(f"Private key for '{src_account}' not found. User must be created from this app.", "danger")
        return redirect(url_for("index"))

    try:
        iroha_client.transfer_points(
            src_account, user_keys[src_account], dest_account, int(amount)
        )
        flash(f"Transferred {amount} points from {src_account} to {dest_account}.", "success")
    except Exception as e:
        logger.exception("Failed to transfer points")
        flash(f"Error transferring points: {e}", "danger")

    return redirect(url_for("index"))


@app.route("/balance/<account_id>")
def balance(account_id):
    """Get balance for an account (JSON API)."""
    try:
        bal = iroha_client.get_balance(account_id)
        return jsonify({"account_id": account_id, "balance": bal})
    except Exception as e:
        logger.exception("Failed to get balance")
        return jsonify({"error": str(e)}), 500


@app.route("/history/<account_id>")
def history(account_id):
    """Get transaction history for an account (JSON API)."""
    try:
        txs = iroha_client.get_transaction_history(account_id)
        return jsonify({"account_id": account_id, "transactions": txs})
    except Exception as e:
        logger.exception("Failed to get history")
        return jsonify({"error": str(e)}), 500


@app.route("/dashboard/<account_id>")
def dashboard(account_id):
    """User dashboard showing balance and transaction history."""
    try:
        bal = iroha_client.get_balance(account_id)
        txs = iroha_client.get_transaction_history(account_id)
    except Exception as e:
        logger.exception("Failed to load dashboard")
        flash(f"Error loading dashboard: {e}", "danger")
        bal = 0
        txs = []

    return render_template("dashboard.html",
                           account_id=account_id,
                           balance=bal,
                           transactions=txs,
                           users=list(user_keys.keys()))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
