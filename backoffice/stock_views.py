from flask import Blueprint, g, render_template
from auth import common_required
from stock import list_branch_stock
from product_api import list_products
from extensions import db
from models import Branch

stock_pages_bp = Blueprint("stock_pages", __name__)

@stock_pages_bp.route("/stock")
@common_required
def stock_page():
    branch_id = g.user.branch_id
    rows = list_branch_stock(branch_id)
    branch = db.session.get(Branch, branch_id)

    names = {}
    # build a look up dictionary
    for product in list_products():
        names[product["sku"]] = product["name"] # shows the name also instead of just the product SKU
    return render_template("stock.html", rows=rows, branch_id=branch_id, names=names, branch_name=branch.name)