from extensions import db

ROLE_ADMIN = "admin"
ROLE_COMMON = "user"  # the spec's "common user"


class Branch(db.Model):
    __tablename__ = "branches"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint("role IN ('admin', 'user')", name="ck_users_role"),
        # only the admin may have no branch
        db.CheckConstraint(
            "role = 'admin' OR branch_id IS NOT NULL",
            name="ck_users_common_has_branch",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default=ROLE_COMMON, nullable=False)
    branch_id = db.Column(db.Integer, db.ForeignKey("branches.id"), nullable=True)
    # Soft delete: False = deleted/disabled (cannot log in)
    is_active = db.Column(db.Boolean, default=True, nullable=False)


class Stock(db.Model):
    __tablename__ = "stock"
    __table_args__ = (
        db.UniqueConstraint("branch_id", "product_sku", name="uq_stock_branch_product"),
        db.CheckConstraint("quantity >= 0", name="ck_stock_quantity_non_negative"),
    )

    id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("branches.id"), nullable=False)
    # SKU from the external Product API (e.g. HB-LAP-1001). Nothing else about the product.
    product_sku = db.Column(db.String(64), nullable=False)
    quantity = db.Column(db.Integer, default=0, nullable=False)
