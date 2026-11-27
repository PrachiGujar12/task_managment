from urllib.parse import urlsplit

from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, login_required, logout_user, current_user

from app.extensions import db
from app.models.user import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def redirect_by_role(user):
    if user.role == "admin":
        return redirect(url_for("admin.dashboard"))

    elif user.role == "user":
        return redirect(url_for("user.dashboard"))

    logout_user()
    flash("Invalid user role.", "danger")
    return redirect(url_for("auth.login"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect_by_role(current_user)

    if request.method == "POST":
        first_name = request.form.get("firstName", "").strip()
        last_name = request.form.get("lastName", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirmPassword", "")

        if User.query.filter_by(email=email).first():
            flash("Email already exists.", category="danger")

        elif len(email) < 4:
            flash("Email must be at least 4 characters.", category="danger")

        elif len(first_name) < 2:
            flash("First name must be at least 2 characters.", category="danger")

        elif password != confirm_password:
            flash("Passwords don't match.", category="danger")

        elif len(password) < 8:
            flash("Password must be at least 8 characters.", category="danger")

        else:
            # Assign role based on user count
            user_count = User.query.count()

            if user_count == 0:
                role = "admin"
            else:
                role = "user"

            new_user = User(
                name=f"{first_name} {last_name}".strip(), email=email, role=role
            )

            new_user.set_password(password)

            db.session.add(new_user)
            db.session.commit()

            login_user(new_user, remember=True)

            flash("Account created!", category="success")

            return redirect_by_role(new_user)

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect_by_role(current_user)

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(email=email).first()

        if user is None or not user.check_password(password):
            flash("Invalid email or password.", category="danger")

        elif user.status != "active":
            flash(
                "Your account is not active. Contact an administrator.",
                category="danger",
            )

        else:
            login_user(user, remember=remember)

            # Redirect to the originally requested page
            next_page = request.args.get("next")

            if (
                next_page
                and next_page.startswith("/")
                and urlsplit(next_page).netloc == ""
            ):
                return redirect(next_page)

            # Redirect based on user role
            if user.role == "admin":
                return redirect(url_for("admin.dashboard"))

            elif user.role == "user":
                return redirect(url_for("user.dashboard"))

            else:
                logout_user()
                flash("Invalid user role. Contact an administrator.", category="danger")
                return redirect(url_for("auth.login"))

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", category="success")
    return redirect(url_for("auth.login"))
