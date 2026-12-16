from flask import Blueprint, session, render_template
from auth import login_required
from stock import list_branch_stock
from product_api import list_products

stock_bp = Blueprint("stock", __name__)

@stock_bp.route("/stock")
@login_required
def stock_page():
    branch_id = session["branch_id"]
    rows = list_branch_stock(branch_id)
    result = []
    for stock in rows:
        pair = (stock.product_sku, stock.quantity)
        result.append(pair)

    names = {}
    # build a look up dictionary
    for product in list_products():
        names[product["sku"]] = product["name"] # shows the name also instead of just the product SKU
    return render_template("stock.html", rows=rows, branch_id=branch_id, names=names)