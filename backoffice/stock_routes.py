"""Stock endpoints. The branch ALWAYS comes from the logged-in user, never from
the request, so a common user cannot even name another branch."""
from flask import Blueprint, g, jsonify, request
import requests
from sqlalchemy.exc import IntegrityError
from stock import get_quantity
from auth import common_required

import stock
from auth import common_required
from extensions import db
from product_api import ProductAPIError

stock_bp = Blueprint("stock", __name__)


def _form_quantity():
    try:
        return int(request.form["quantity"])
    except (KeyError, ValueError):
        return None


@stock_bp.route("/branch-stock")
@common_required
def branch_stock():
    rows = stock.list_branch_stock(g.user.branch_id)
    return jsonify([{"sku": r.product_sku, "quantity": r.quantity} for r in rows])


def _change(fn):
    sku = request.form.get("sku", "").strip()
    qty = _form_quantity()
    if not sku or qty is None:
        return jsonify(error="sku and integer quantity are required"), 400
    try:
        new_qty = fn(g.user.branch_id, sku, qty)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except (ProductAPIError, requests.exceptions.RequestException):
        db.session.rollback()
        return jsonify(error="Product service unavailable, try again later"), 503
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="Conflicting update, please retry"), 409
    return jsonify(branch_id=g.user.branch_id, sku=sku, quantity=new_qty)


@stock_bp.route("/add-stock", methods=["POST"])
@common_required
def add_stock_route():
    return _change(stock.add_stock)


@stock_bp.route("/remove-stock", methods=["POST"])
@common_required
def remove_stock_route():
    return _change(stock.remove_stock)

@stock_bp.route("/check-stock")
@common_required
def check_stock():
    # read ?sku=... from the URL, e.g. /check-stock?sku=HB-LAP-1001
    sku = request.args.get("sku")
    if not sku:
        return jsonify({"error": "sku is required"}), 400

    quantity = get_quantity(g.user.branch_id, sku)
    return jsonify({"sku": sku, "quantity": quantity})

