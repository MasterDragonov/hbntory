import os

from dotenv import load_dotenv
from flask import Flask, g, redirect
from extensions import db
from models import Branch, User, Stock, ROLE_ADMIN
from auth import auth_bp, login_required, admin_required

load_dotenv()  # finds the repo-root .env

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
app.config["SECRET_KEY"] = os.environ["SESSION_SECRET"]
db.init_app(app)
app.register_blueprint(auth_bp)
from stock_routes import stock_bp
app.register_blueprint(stock_bp)
from stock_views import stock_pages_bp
app.register_blueprint(stock_pages_bp)
from admin import admin_bp
app.register_blueprint(admin_bp)

# Webpage created when visiting localhost
@app.route("/")
@login_required # the guard that runs before the real page
def homepage():
    # if user is admin
    if g.user.role == ROLE_ADMIN:
        return redirect("/admin/users")
    return redirect("/stock")

with app.app_context():
    db.create_all()
