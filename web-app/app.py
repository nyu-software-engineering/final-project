import os
from flask import Flask, abort, redirect, render_template, request
from db import create_household, get_db, get_household

def create_app(db=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")
    # tests pass in a fake db, otherwise use the real one
    if db is None:
        db = get_db()
    app.config["DB"] = db

    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/households", methods=["POST"])
    def make_household():
        name = request.form.get("name", "").strip()
        # no name, send them back to the home page
        if name == "":
            return redirect("/")
        household = create_household(app.config["DB"], name)
        return redirect("/h/" + household["slug"])
    
    @app.route("/h/<slug>")
    def household_page(slug):
        household = get_household(app.config["DB"], slug)
        # no household with that code
        if household is None:
            abort(404)
        return render_template("household.html", household=household)

    @app.route("/join")
    def join():
        # codes are lowercase, and pasting can add extra spaces
        code = request.args.get("code", "").strip().lower()
        household = get_household(app.config["DB"], code)
        # no household with that code, show the home page with a message
        if household is None:
            return render_template("index.html", error="No household found with that code."), 404

        return redirect("/h/" + code)

    return app

if __name__ == "__main__":
    create_app().run(debug=True, port=5000)