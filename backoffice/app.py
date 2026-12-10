from flask import Flask, render_template, request, session
from extensions import db
from werkzeug.security import check_password_hash
from models import Branch, User, Stock

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///backoffice.db"
app.config["SECRET_KEY"] = "test-password-change-later123"
db.init_app(app)

# Webpage created when visiting localhost
@app.route("/")
def hello_world():
    return "<p>Hello, World!</p>"

# Webpage created when visiting localhost/ping
@app.route("/ping")
def pong():
    return "<p>Pong!</p>"

# Webpage for backoffice login
@app.route("/login", methods=["GET", "POST"])
def login():
    # Read the form that was sent
    if request.method == 'POST':
        username = request.form["username"]
        password = request.form["password"]

        # Find user with respective username, if there isn't one it is None
        user = User.query.filter_by(username=username).first()

        # If user exists, not soft-deleted and password matches
        if user and user.is_active and check_password_hash(user.password_hash, password):
            return "Logged in!"

        # Any other scenario
        return render_template("login.html", error = "Wrong username or password.")

    # Show empty form
    return render_template("login.html")

with app.app_context():
    db.create_all()