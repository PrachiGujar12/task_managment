import re
from flask import (
    Blueprint,
    render_template,
    abort,
    request,
    flash,
    redirect,
    url_for,
    current_app,
)
from flask_login import login_user, login_required, logout_user, current_user
from sqlalchemy import or_
from datetime import datetime, timezone
from app.extensions import db
from app.models.user import User
from app.models.tasks import Task, TaskActivity, TaskComment
from app.models.category import Category
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy import func

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@login_required
def dashboard():

    if current_user.role != "admin":
        abort(403)

    # Totals
    total_users = User.query.count()
    total_tasks = Task.query.count()

    # One query each for status and priority counts, instead of one query per value
    status_counts = dict(
        db.session.query(Task.status, func.count(Task.id)).group_by(Task.status).all()
    )
    priority_counts = dict(
        db.session.query(Task.priority, func.count(Task.id))
        .group_by(Task.priority)
        .all()
    )

    def percentage(count):
        """Share of all tasks, as a whole number from 0 to 100."""
        return round(count * 100 / total_tasks) if total_tasks else 0

    # Status overview
    todo_tasks = status_counts.get("TODO", 0)
    in_progress_tasks = status_counts.get("IN_PROGRESS", 0)
    in_review_tasks = status_counts.get("IN_REVIEW", 0)
    blocked_tasks = status_counts.get("BLOCKED", 0)
    completed_tasks = status_counts.get("COMPLETED", 0)

    # Priority breakdown
    urgent_tasks = priority_counts.get("URGENT", 0)
    high_tasks = priority_counts.get("HIGH", 0)
    medium_tasks = priority_counts.get("MEDIUM", 0)
    low_tasks = priority_counts.get("LOW", 0)

    # Five most recently created tasks
    recent_tasks = Task.query.order_by(Task.created_at.desc()).limit(5).all()
    # Eight most recent activities
    recent_activities = (
        TaskActivity.query.order_by(TaskActivity.created_at.desc()).limit(8).all()
    )

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_tasks=total_tasks,
        # statuses
        todo_tasks=todo_tasks,
        in_progress_tasks=in_progress_tasks,
        in_review_tasks=in_review_tasks,
        blocked_tasks=blocked_tasks,
        completed_tasks=completed_tasks,
        todo_percentage=percentage(todo_tasks),
        in_progress_percentage=percentage(in_progress_tasks),
        in_review_percentage=percentage(in_review_tasks),
        blocked_percentage=percentage(blocked_tasks),
        completed_percentage=percentage(completed_tasks),
        # priorities
        urgent_tasks=urgent_tasks,
        high_tasks=high_tasks,
        medium_tasks=medium_tasks,
        low_tasks=low_tasks,
        # recent
        recent_tasks=recent_tasks,
        recent_activities=recent_activities,
    )


@admin_bp.route("/users")
@login_required
def users():

    if current_user.role != "admin":
        abort(403)

    # Search and filter values
    search_query = request.args.get("q", "").strip()
    selected_role = request.args.get("role", "").strip()

    # Base query
    query = User.query

    # Search by name or email
    if search_query:
        query = query.filter(
            or_(
                User.name.ilike(f"%{search_query}%"),
                User.email.ilike(f"%{search_query}%"),
            )
        )

    # Filter by role
    if selected_role in ["admin", "user"]:
        query = query.filter_by(role=selected_role)

    # Get filtered users
    users = query.order_by(User.id.desc()).all()

    # Dashboard statistics (independent of filters)
    total_users = User.query.count()
    admin_count = User.query.filter_by(role="admin").count()
    member_count = User.query.filter_by(role="user").count()

    return render_template(
        "admin/users.html",
        users=users,
        total_users=total_users,
        admin_count=admin_count,
        member_count=member_count,
        search_query=search_query,
        selected_role=selected_role,
    )


@admin_bp.route("/users/add", methods=["GET", "POST"])
@login_required
def add_user():

    if current_user.role != "admin":
        abort(403)

    if request.method == "POST":

        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", "user")
        status = request.form.get("status", "1")

        # Validate required fields
        if not all([first_name, last_name, email, password, confirm_password]):
            flash("Please fill in all required fields.", "danger")
            return render_template("admin/add_user.html")

        # Validate email
        if User.query.filter_by(email=email).first():
            flash("Email address is already registered.", "danger")
            return render_template("admin/add_user.html")

        # Validate password
        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return render_template("admin/add_user.html")

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("admin/add_user.html")

        # Validate role and status on the server
        if role not in ["admin", "user"]:
            abort(400)

        if status not in ["0", "1"]:
            abort(400)

        new_user = User(
            name=f"{first_name} {last_name}",
            email=email,
            role=role,
            status=(status == "1"),
        )

        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        flash("User created successfully!", "success")
        return redirect(url_for("admin.users"))

    return render_template("admin/add_user.html")


@admin_bp.route("/edit_user/<int:user_id>", methods=["GET", "POST"])
@login_required
def edit_user(user_id):

    user = User.query.get_or_404(user_id)

    if request.method == "POST":

        firstName = request.form.get("firstName", "").strip()
        lastName = request.form.get("lastName", "").strip()
        role = request.form.get("role", "user")
        status = request.form.get("status", "active")

        if not firstName or not lastName:
            flash("First name and last name are required.", "danger")
            return render_template("admin/edit_user.html", user=user)

        if role not in ["user", "admin"]:
            flash("Invalid user role.", "danger")
            return render_template("admin/edit_user.html", user=user)

        # Save both names in the single name column
        user.name = f"{firstName} {lastName}"

        user.role = role
        user.status = status

        try:
            db.session.commit()
            flash("User updated successfully!", "success")
            return redirect(url_for("admin.users"))

        except Exception as e:
            db.session.rollback()
            print("Update user error:", e)
            flash("Unable to update user.", "danger")

    return render_template("admin/edit_user.html", user=user)


@admin_bp.route("/view_user", methods=["GET"])
@login_required
def view_user():
    user_id = request.args.get("user_id", type=int)

    if not user_id:
        flash("User ID is missing.", "danger")
        return redirect(url_for("admin.users"))

    user = User.query.get_or_404(user_id)

    return render_template("admin/view_user.html", user=user)


@admin_bp.route("/delete_user/<int:user_id>", methods=["POST"])
@login_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)

    try:
        db.session.delete(user)
        db.session.commit()
        flash("User deleted successfully!", "success")

    except Exception as e:
        db.session.rollback()
        flash("Unable to delete user.", "danger")
        print("Delete error:", e)

    return redirect(url_for("admin.users"))


@admin_bp.route("/tasks")
@login_required
def tasks():
    # Get search input from URL
    search_query = request.args.get("q", "").strip()

    # Base query
    query = Task.query

    # Search by task title or description
    if search_query:
        search = f"%{search_query}%"
        query = query.filter(
            or_(Task.title.ilike(search), Task.description.ilike(search))
        )

    # Get filtered tasks, newest first
    tasks = query.order_by(Task.created_at.desc()).all()

    # Statistics (based on all tasks, not search results)
    total_tasks = Task.query.count()

    in_progress_tasks = Task.query.filter_by(status="IN_PROGRESS").count()

    completed_tasks = Task.query.filter_by(status="COMPLETED").count()

    # Overdue tasks: due date has passed and task is not completed
    now = datetime.now(timezone.utc)

    overdue_count = Task.query.filter(
        Task.due_date.isnot(None), Task.due_date < now, Task.status != "COMPLETED"
    ).count()

    return render_template(
        "admin/task_list.html",
        tasks=tasks,
        total_tasks=total_tasks,
        in_progress_tasks=in_progress_tasks,
        completed_tasks=completed_tasks,
        overdue_count=overdue_count,
        search_query=search_query,
    )


@admin_bp.route("/add_task", methods=["GET", "POST"])
@login_required
def add_task():

    if current_user.role != "admin":
        abort(403)

    categories = (
        Category.query.filter_by(is_active=True).order_by(Category.name.asc()).all()
    )

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        assigned_to = request.form.get("assigned_to")
        priority = request.form.get("priority", "MEDIUM")
        status = request.form.get("status", "TODO")
        due_date = request.form.get("due_date", "").strip()
        category_id = request.form.get("category_id", "").strip()

        if not title:
            flash("Task title is required.", "danger")
            return redirect(url_for("admin.add_task"))

        if priority not in Task.PRIORITIES:
            flash("Invalid task priority.", "danger")
            return redirect(url_for("admin.add_task"))

        if status not in Task.STATUSES:
            flash("Invalid task status.", "danger")
            return redirect(url_for("admin.add_task"))

        # Validate assigned user
        assignee_id = None

        if assigned_to:
            assignee = db.session.get(User, int(assigned_to))

            if not assignee:
                flash("Selected user does not exist.", "danger")
                return redirect(url_for("admin.add_task"))

            assignee_id = assignee.id

        # Parse due date
        parsed_due_date = None

        if due_date:
            try:
                parsed_due_date = datetime.strptime(due_date, "%Y-%m-%dT%H:%M").replace(
                    tzinfo=timezone.utc
                )

            except ValueError:
                flash("Invalid due date.", "danger")
                return redirect(url_for("admin.add_task"))

        task = Task(
            title=title,
            description=description,
            created_by=current_user.id,
            assigned_to=assignee_id,
            priority=priority,
            status=status,
            due_date=parsed_due_date,
            category_id=category_id or None,
        )

        if status == "COMPLETED":
            task.completed_at = datetime.now(timezone.utc)

        try:
            db.session.add(task)
            db.session.flush()

            # Record task creation activity
            activity = TaskActivity(
                task_id=task.id,
                performed_by=current_user.id,
                action="TASK_CREATED",
                new_value=f"Created task: {title}",
            )

            db.session.add(activity)
            db.session.commit()

            flash("Task created successfully!", "success")
            return redirect(url_for("admin.tasks"))

        except Exception:
            db.session.rollback()
            current_app.logger.exception("Task creation failed")
            flash("Something went wrong while creating the task.", "danger")

    users = User.query.all()

    return render_template("admin/add_task.html", users=users, categories=categories)


@admin_bp.route("/edit_task", methods=["GET", "POST"])
@login_required
def edit_task():
    task_id = request.args.get("task_id", type=int)

    if not task_id:
        flash("Task ID is missing.", "danger")
        return redirect(url_for("admin.tasks"))

    task = Task.query.get_or_404(task_id)
    users = User.query.all()
    categories = (
        Category.query.filter_by(is_active=True).order_by(Category.name.asc()).all()
    )

    if request.method == "POST":
        task.title = request.form.get("title", "").strip()
        task.description = request.form.get("description", "").strip()
        task.priority = request.form.get("priority", "MEDIUM")
        task.status = request.form.get("status", "TODO")
        task.category_id = request.form.get("category_id")
        assigned_to = request.form.get("assigned_to")
        task.assigned_to = int(assigned_to) if assigned_to else None

        db.session.commit()

        flash("Task updated successfully!", "success")
        return redirect(url_for("admin.tasks", task_id=task.id))

    return render_template(
        "admin/edit_task.html", task=task, users=users, categories=categories
    )


@admin_bp.route("/view_task", methods=["GET"])
@login_required
def view_task():
    task_id = request.args.get("task_id", type=int)

    if not task_id:
        flash("Task ID is missing.", "danger")
        return redirect(url_for("admin.tasks"))

    task = Task.query.get_or_404(task_id)

    return render_template("admin/view_task.html", task=task)


@admin_bp.route("/delete_task/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)

    try:
        db.session.delete(task)
        db.session.commit()
        flash("Task deleted successfully!", "success")

    except Exception as e:
        db.session.rollback()
        flash("Unable to delete task.", "danger")
        print("Delete error:", e)

    return redirect(url_for("admin.tasks"))


@admin_bp.route("/categories")
@login_required
def categories():

    if current_user.role != "admin":
        abort(403)

    # Search value
    search_query = request.args.get("q", "").strip()

    query = Category.query

    # Search by name or description
    if search_query:
        query = query.filter(
            or_(
                Category.name.ilike(f"%{search_query}%"),
                Category.description.ilike(f"%{search_query}%"),
            )
        )

    categories = query.order_by(Category.name.asc()).all()

    return render_template(
        "categories/categories.html",
        categories=categories,
        search_query=search_query,
    )


@admin_bp.route("/add/category", methods=["GET", "POST"])
@login_required
def add_category():

    if current_user.role != "admin":
        abort(403)

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        color = request.form.get("color", "").strip().upper()
        status = request.form.get("status", "1")

        # Validate required fields (description is optional in the model)
        if not all([name, color]):
            flash("Please fill in all required fields.", "danger")
            return render_template("admin/add_category.html", form_data=request.form)

        if len(name) > 100:
            flash("Category name must be 100 characters or fewer.", "danger")
            return render_template("admin/add_category.html", form_data=request.form)

        # Validate color
        if not HEX_COLOR_RE.match(color):
            flash("Color must be a hex value like #3498DB.", "danger")
            return render_template("admin/add_category.html", form_data=request.form)

        # Validate status on the server
        if status not in ["0", "1"]:
            abort(400)

        # Name must be unique (case-insensitive)
        if Category.query.filter(func.lower(Category.name) == name.lower()).first():
            flash("A category with this name already exists.", "danger")
            return render_template("admin/add_category.html", form_data=request.form)

        new_category = Category(
            name=name,
            description=description or None,
            color=color,
            is_active=(status == "1"),
            created_by_id=current_user.id,
        )

        try:
            db.session.add(new_category)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("A category with this name already exists.", "danger")
            return render_template(
                "categories/add_category.html", form_data=request.form
            )

        flash("Category created successfully!", "success")
        return redirect(url_for("admin.categories"))

    return render_template("categories/add_category.html", form_data={})


@admin_bp.route("/edit/category/<int:category_id>", methods=["GET", "POST"])
@login_required
def edit_category(category_id):

    if current_user.role != "admin":
        abort(403)

    category = db.get_or_404(Category, category_id)

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        color = request.form.get("color", "").strip().upper()
        status = request.form.get("status", "1")

        # Validate required fields (description is optional in the model)
        if not all([name, color]):
            flash("Please fill in all required fields.", "danger")
            return render_template(
                "admin/edit_category.html", category=category, form_data=request.form
            )

        if len(name) > 100:
            flash("Category name must be 100 characters or fewer.", "danger")
            return render_template(
                "admin/edit_category.html", category=category, form_data=request.form
            )

        # Validate color
        if not HEX_COLOR_RE.match(color):
            flash("Color must be a hex value like #3498DB.", "danger")
            return render_template(
                "categories/edit_category.html",
                category=category,
                form_data=request.form,
            )

        # Validate status on the server
        if status not in ["0", "1"]:
            abort(400)

        # Name must be unique (case-insensitive), ignoring this category itself
        duplicate = Category.query.filter(
            func.lower(Category.name) == name.lower(),
            Category.id != category.id,
        ).first()
        if duplicate:
            flash("A category with this name already exists.", "danger")
            return render_template(
                "admin/edit_category.html", category=category, form_data=request.form
            )

        # created_by_id and created_at are never changed on edit;
        # updated_at is set automatically by the model's onupdate.
        category.name = name
        category.description = description or None
        category.color = color
        category.is_active = status == "1"

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("A category with this name already exists.", "danger")
            return render_template(
                "admin/edit_category.html", category=category, form_data=request.form
            )

        flash("Category updated successfully!", "success")
        return redirect(url_for("admin.categories"))

    return render_template(
        "categories/edit_category.html", category=category, form_data={}
    )


@admin_bp.route("/delete/category/<int:category_id>", methods=["POST"])
@login_required
def delete_category(category_id):

    if current_user.role != "admin":
        abort(403)

    category = db.get_or_404(Category, category_id)

    # Categories in use can only be deactivated, never deleted
    if category.tasks:
        flash(
            "This category has tasks. Deactivate it instead of deleting it.",
            "danger",
        )
        return redirect(url_for("admin.categories"))

    try:
        db.session.delete(category)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash("Could not delete the category. Please try again.", "danger")
        return redirect(url_for("admin.categories"))

    flash("Category deleted successfully!", "success")
    return redirect(url_for("admin.categories"))


@admin_bp.route("/tasks/<int:task_id>/comments", methods=["POST"])
@login_required
def add_comment(task_id):

    if current_user.role != "admin":
        abort(403)

    task = Task.query.get_or_404(task_id)

    message = request.form.get("message", "").strip()

    if not message:
        flash("Comment cannot be empty.", "warning")
        return redirect(url_for("admin.view_task", task_id=task.id))

    comment = TaskComment(task_id=task.id, user_id=current_user.id, message=message)

    db.session.add(comment)
    db.session.commit()

    flash("Comment added successfully.", "success")

    return redirect(url_for("admin.view_task", task_id=task.id))
