"""Login, sign up and logout for Popcorn."""

import os
import secrets

import requests
from flask import Blueprint, current_app, redirect, render_template, request, session

auth = Blueprint("auth", __name__, template_folder="templates")


@auth.route("/login", methods=["GET", "POST"])
@auth.route("/register", methods=["GET", "POST"])
@auth.route("/account")
@auth.route("/logout", methods=["POST"])
def account():
    """Show the form or send it to the backend."""
    page = request.path.strip("/")
    backend = current_app.config.get("BACKEND_URL") or os.getenv(
        "BACKEND_URL", "http://localhost:5001"
    )
    csrf = session.setdefault("csrf", secrets.token_urlsafe(32))
    error = ""
    username = ""

    if request.method == "POST" and request.form.get("csrf") != csrf:
        return "Please refresh the page and try again.", 400

    try:
        if page in ("account", "logout"):
            if "token" not in session:
                return redirect("/login")

            headers = {"Authorization": "Bearer " + session["token"]}
            if page == "logout":
                response = requests.post(
                    backend + "/auth/logout", headers=headers, timeout=5
                )
            else:
                response = requests.get(
                    backend + "/auth/me", headers=headers, timeout=5
                )

            if response.status_code == 401 or (page == "logout" and response.ok):
                session.pop("token", None)
                session.pop("csrf", None)
                return redirect("/login")

            response.raise_for_status()
            username = response.json()["username"]

        elif request.method == "POST":
            data = {
                "username": request.form["username"],
                "password": request.form["password"],
            }
            response = requests.post(backend + "/auth/" + page, json=data, timeout=5)
            if response.ok:
                session["token"] = response.json()["token"]
                return redirect("/account")
            error = response.json().get("error", "Please try again.")

    except requests.RequestException:
        error = "Could not reach Popcorn. Please try again."

    return render_template(
        "auth.html", page=page, csrf=csrf, error=error, username=username
    )
