from flask import Flask
from extensions import db
from models import Branch, User, Stock
from auth import auth_bp, login_required, admin_required
from stock_views import stock_bp

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///backoffice.db"
app.config["SECRET_KEY"] = "test-password-change-later123"
db.init_app(app)
app.register_blueprint(auth_bp)
app.register_blueprint(stock_bp)

# Webpage created when visiting localhost
@app.route("/")
@login_required # the guard that runs before the real page
def hello_world():
    return "<p>Hello, World!</p>"

@app.route("/admin-test")
@admin_required
def admin_test():
    return "Welcome, admin!"

with app.app_context():
    db.create_all()