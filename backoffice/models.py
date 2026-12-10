from extensions import db

# Create a table 'Branch' with these attributes
class Branch(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique = True, nullable = False)

# Create a table 'User' with these attributes
class User(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    username = db.Column(db.String(80), unique = True, nullable = False)
    password_hash = db.Column(db.String(255), nullable = False)
    role = db.Column(db.String(20), default = "user", nullable = False)
    branch_id = db.Column(db.Integer, db.ForeignKey("branch.id"), nullable = True)
    is_active = db.Column(db.Boolean, default = True) # Related to soft deleting a user; toggled on or off

# Create a table 'Stock' with these attributes
class Stock(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("branch.id"), nullable=False)
    product_sku = db.Column(db.String(50), nullable=False)
    quantity = db.Column(db.Integer, default=0, nullable=False)

# Rules created for the whole table
# No two rows can have the same branch and product
# Quantity in any cell can never go below 0
    __table_args__ = (
        db.UniqueConstraint("branch_id", "product_sku"),
        db.CheckConstraint("quantity >= 0"),
    )
