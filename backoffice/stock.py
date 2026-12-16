from extensions import db
from models import Stock
from product_api import product_exists

def get_quantity(branch_id, product_id):
    """Qty of this product a branch has; 0 if no stock yet"""
    row = Stock.query.filter_by(branch_id=branch_id, product_sku=product_id).first()
    if row is None:
        return 0
    return row.quantity

def add_stock(branch_id, product_sku, quantity):
    """Add x amount in qty of a product to a branch; return new qty"""
    # amount must be a whole number > 0
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
        raise ValueError("Amount must be a positive whole number")
    # product must exist in the product api
    if not product_exists(product_sku):
        raise ValueError(f"Unknown product: {product_sku}")

    row = Stock.query.filter_by(branch_id=branch_id, product_sku=product_sku).with_for_update().first()
    if row is None:
        # if this is the first time a branch has this sku; create new row
        row = Stock(branch_id=branch_id, product_sku=product_sku, quantity = 0)
        db.session.add(row) # we want to create a new row for this product; staging area
    row.quantity += quantity # amend qty
    db.session.commit() # writes everything from staged to the database; finalisation
    return row.quantity

def remove_stock(branch_id, product_sku, quantity):
    # amount must be a whole number > 0
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
        raise ValueError("Amount must be a positive whole number")

    row = Stock.query.filter_by(branch_id=branch_id, product_sku=product_sku).with_for_update().first()

    # if there is no row for sku or trying to go into negative stock
    if row is None or row.quantity < quantity: 
        raise ValueError("Not enough stock")

    row.quantity -= quantity
    db.session.commit()
    return row.quantity

def list_branch_stock(branch_id):
    """All rows of stock for a branch; sorted with SKU"""
    return (
        Stock.query
        .filter_by(branch_id=branch_id) # filter through branch_id
        .order_by(Stock.product_sku) # show them SKU order
        .all() # return rows as list
    )
