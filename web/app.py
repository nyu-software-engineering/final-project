import os
from pymongo import MongoClient
from flask import Flask, render_template, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from results import bp
from results.presets import PRESETS
from tournaments import bp as tournaments_bp
from builder import bp as builder_bp


def seed_presets(db):
    for p in PRESETS:
        db.bots.update_one(
            {"name": p["name"], "owner": None},
            {
                "$set": {
                    "description": p["description"],
                    "sliders": p["sliders"],
                    "sprite": p["sprite"],
                }
            },
            upsert=True,
        )


def create_app(db=None):
    """Create the Flask app, connecting to MongoDB unless a db is given."""

    app = Flask(__name__)
    app.secret_key = os.getenv("SECRET_KEY", "dev")

    if db is None:
        client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
        db = client[os.getenv("MONGO_DBNAME", "poker_arena")]

    db.bots.create_index([("owner", 1), ("name", 1)], unique=True)
    seed_presets(db)

    app.config.update(TESTING=False, DB=db)
    app.register_blueprint(bp)
    app.register_blueprint(builder_bp)
    app.register_blueprint(tournaments_bp)

    @app.route("/")
    def home():
        return render_template("results/index.html")

    @app.route("/health")
    def health():
        return {"status": "ok"}

    def find_user(db, username):
        """Return the user document with this username, or None."""
        return db.users.find_one({"username": username})

    def create_user(db, username, password):
        """Create a user with a hashed password and return the new user's id."""
        if not username or not password:
            raise ValueError("Username and password are required.")
        if find_user(db, username):
            raise ValueError("That username is taken.")
        result = db.users.insert_one(
            {"username": username, "password_hash": generate_password_hash(password)}
        )
        return result.inserted_id

    def verify_user(db, username, password):
        """Return the user if the username and password match, otherwise None."""
        user = find_user(db, username)
        if user and check_password_hash(user["password_hash"], password):
            return user
        return None

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            try:
                create_user(db, username, password)
            except ValueError as error:
                return render_template("results/register.html", error=str(error))
            session["user"] = username
            return redirect(url_for("home"))
        return render_template("results/register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            user = verify_user(db, username, request.form.get("password", ""))
            if user is None:
                return render_template("results/login.html", error="Wrong username or password.")
            session["user"] = username
            return redirect(url_for("home"))
        return render_template("results/login.html")

    @app.route("/logout")
    def logout():
        session.pop("user", None)
        return redirect(url_for("home"))

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
