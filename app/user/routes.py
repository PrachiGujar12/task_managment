from datetime import datetime, timezone

from flask import render_template, abort, request, flash, redirect, url_for
from flask_login import login_required, current_user
from sqlalchemy import func

from app.user import user_bp
from app.models.tasks import Task, TaskActivity, TaskComment
from app.models.category import Category
from app.extensions import db
from sqlalchemy import or_


@user_bp.route("/dashboard")
@login_required
def dashboard():

    if current_user.role != "user":
        abort(403)

    user_id = current_user.id

    # Base query: only tasks assigned to logged-in user
    user_tasks = Task.query.filter_by(assigned_to=user_id)

    # Total tasks
    total_tasks = user_tasks.count()

    # Count tasks grouped by status
    status_results = (
        db.session.query(Task.status, func.count(Task.id))
        .filter(Task.assigned_to == user_id)
        .group_by(Task.status)
        .all()
    )

    status_counts = dict(status_results)

    todo_tasks = status_counts.get("TODO", 0)
    in_progress_tasks = status_counts.get("IN_PROGRESS", 0)
    in_review_tasks = status_counts.get("IN_REVIEW", 0)
    blocked_tasks = status_counts.get("BLOCKED", 0)
    completed_tasks = status_counts.get("COMPLETED", 0)

    # Calculate progress percentages
    def percentage(count):
        return round((count / total_tasks) * 100) if total_tasks else 0

    todo_percent = percentage(todo_tasks)
    in_progress_percent = percentage(in_progress_tasks)
    in_review_percent = percentage(in_review_tasks)
    blocked_percent = percentage(blocked_tasks)
    completed_percent = percentage(completed_tasks)

    # Count tasks grouped by priority
    priority_results = (
        db.session.query(Task.priority, func.count(Task.id))
        .filter(Task.assigned_to == user_id)
        .group_by(Task.priority)
        .all()
    )

    priority_counts = dict(priority_results)

    urgent_tasks = priority_counts.get("URGENT", 0)
    high_tasks = priority_counts.get("HIGH", 0)
    medium_tasks = priority_counts.get("MEDIUM", 0)
    low_tasks = priority_counts.get("LOW", 0)

    # Recent 5 tasks
    recent_tasks = user_tasks.order_by(Task.created_at.desc()).limit(5).all()

    # Overdue tasks
    overdue_tasks = (task for task in [])
    overdue_count = sum(1 for task in user_tasks.all() if task.is_overdue)

    # Upcoming deadlines (next 5 tasks)
    upcoming_tasks = (
        user_tasks.filter(
            Task.due_date.isnot(None),
            Task.due_date >= datetime.now(timezone.utc),
            Task.status != "COMPLETED",
        )
        .order_by(Task.due_date.asc())
        .limit(5)
        .all()
    )

    # Recent activity on tasks assigned to this user
    recent_activities = (
        TaskActivity.query.join(Task, TaskActivity.task_id == Task.id)
        .filter(Task.assigned_to == user_id)
        .order_by(TaskActivity.created_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "user/dashboard.html",
        total_tasks=total_tasks,
        todo_tasks=todo_tasks,
        in_progress_tasks=in_progress_tasks,
        in_review_tasks=in_review_tasks,
        blocked_tasks=blocked_tasks,
        completed_tasks=completed_tasks,
        todo_percent=todo_percent,
        in_progress_percent=in_progress_percent,
        in_review_percent=in_review_percent,
        blocked_percent=blocked_percent,
        completed_percent=completed_percent,
        urgent_tasks=urgent_tasks,
        high_tasks=high_tasks,
        medium_tasks=medium_tasks,
        low_tasks=low_tasks,
        recent_tasks=recent_tasks,
        recent_activities=recent_activities,
        upcoming_tasks=upcoming_tasks,
        overdue_tasks=overdue_count,
    )


@user_bp.route("/tasks")
@login_required
def tasks():

    if current_user.role != "user":
        abort(403)

    # Search input
    search_query = request.args.get("q", "").strip()

    # Filter inputs
    status_filter = request.args.get("status", "").strip()
    priority_filter = request.args.get("priority", "").strip()

    # Base query: only logged-in user's assigned tasks
    query = Task.query.filter_by(assigned_to=current_user.id)

    # Search by title or description
    if search_query:
        search = f"%{search_query}%"

        query = query.filter(
            or_(Task.title.ilike(search), Task.description.ilike(search))
        )

    # Filter by status
    if status_filter in Task.STATUSES:
        query = query.filter(Task.status == status_filter)

    # Filter by priority
    if priority_filter in Task.PRIORITIES:
        query = query.filter(Task.priority == priority_filter)

    # Get filtered tasks
    task_list = query.order_by(Task.created_at.desc()).all()

    # Base statistics: all tasks assigned to current user
    user_tasks = Task.query.filter_by(assigned_to=current_user.id)

    total_tasks = user_tasks.count()

    todo_tasks = user_tasks.filter_by(status="TODO").count()

    in_progress_tasks = user_tasks.filter_by(status="IN_PROGRESS").count()

    completed_tasks = user_tasks.filter_by(status="COMPLETED").count()

    now = datetime.now(timezone.utc)

    # Overdue tasks
    overdue_count = user_tasks.filter(
        Task.due_date.isnot(None), Task.due_date < now, Task.status != "COMPLETED"
    ).count()

    return render_template(
        "user/task_list.html",
        tasks=task_list,
        total_tasks=total_tasks,
        todo_tasks=todo_tasks,
        in_progress_tasks=in_progress_tasks,
        completed_tasks=completed_tasks,
        overdue_count=overdue_count,
        search_query=search_query,
        status_filter=status_filter,
        priority_filter=priority_filter,
        statuses=Task.STATUSES,
        priorities=Task.PRIORITIES,
    )


from datetime import datetime, timezone

from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort,
    current_app,
)
from flask_login import login_required, current_user

from app.extensions import db
from app.user import user_bp
from app.models.tasks import Task, TaskActivity
from app.models.category import Category


@user_bp.route("/add-task", methods=["GET", "POST"])
@login_required
def add_task():

    if current_user.role != "user":
        abort(403)

    categories = (
        Category.query.filter_by(is_active=True).order_by(Category.name.asc()).all()
    )

    if request.method == "POST":

        # Get form data
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        assigned_to = current_user.id
        priority = request.form.get("priority", "MEDIUM").strip()
        status = request.form.get("status", "TODO").strip()

        due_date = request.form.get("due_date", "").strip()
        category_id = request.form.get("category_id", "").strip()

        # Validate title
        if not title:
            flash("Task title is required.", "danger")
            return render_template("user/add_task.html", categories=categories)

        # Validate priority
        if priority not in Task.PRIORITIES:
            flash("Invalid task priority.", "danger")
            return render_template("user/add_task.html", categories=categories)

        # Validate status
        if status not in Task.STATUSES:
            flash("Invalid task status.", "danger")
            return render_template("user/add_task.html", categories=categories)

        # Validate category
        parsed_category_id = None

        if category_id:
            try:
                parsed_category_id = int(category_id)
            except ValueError:
                flash("Invalid category selected.", "danger")
                return render_template("user/add_task.html", categories=categories)

            category = Category.query.filter_by(
                id=parsed_category_id, is_active=True
            ).first()

            if not category:
                flash("Selected category is not available.", "danger")
                return render_template("user/add_task.html", categories=categories)

        # Parse due date
        parsed_due_date = None

        if due_date:
            try:
                parsed_due_date = datetime.strptime(due_date, "%Y-%m-%dT%H:%M").replace(
                    tzinfo=timezone.utc
                )

            except ValueError:
                flash("Invalid due date.", "danger")
                return render_template("user/add_task.html", categories=categories)

        # Create task
        task = Task(
            title=title,
            description=description or None,
            created_by=current_user.id,
            assigned_to=assigned_to,
            priority=priority,
            status=status,
            due_date=parsed_due_date,
            category_id=parsed_category_id,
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

            return redirect(url_for("user.tasks"))

        except Exception:
            db.session.rollback()

            current_app.logger.exception("Task creation failed")

            flash("Something went wrong while creating the task.", "danger")

            return render_template("user/add_task.html", categories=categories)

    return render_template("user/add_task.html", categories=categories)


@user_bp.route("/edit-task", methods=["GET", "POST"])
@login_required
def edit_task():

    if current_user.role != "user":
        abort(403)

    task_id = request.args.get("task_id", type=int)

    if not task_id:
        flash("Task ID is missing", "danger")
        return redirect(url_for("user.tasks"))

    task = Task.query.get_or_404(task_id)

    # Ensure the logged-in user is allowed to edit this task
    if task.assigned_to != current_user.id and task.created_by != current_user.id:
        abort(403)

    categories = (
        Category.query.filter_by(is_active=True).order_by(Category.name.asc()).all()
    )

    if request.method == "POST":

        # Store existing values before updating
        old_values = {
            "TITLE": task.title,
            "DESCRIPTION": task.description or "",
            "PRIORITY": task.priority,
            "STATUS": task.status,
            "CATEGORY": task.category.name if task.category else "None",
        }

        # Get submitted values
        new_title = request.form.get("title", "").strip()
        new_description = request.form.get("description", "").strip()
        new_priority = request.form.get("priority", "MEDIUM")
        new_status = request.form.get("status", "TODO")
        category_id = request.form.get("category_id", type=int)

        # Validate category
        category = None

        if category_id:
            category = Category.query.filter_by(id=category_id, is_active=True).first()

            if not category:
                flash("Please select a valid category.", "danger")
                return render_template(
                    "user/edit_task.html", task=task, categories=categories
                )

        # Validate required fields and allowed values
        if not new_title:
            flash("Task title is required.", "danger")
            return render_template(
                "user/edit_task.html", task=task, categories=categories
            )

        if new_priority not in Task.PRIORITIES:
            flash("Invalid task priority.", "danger")
            return redirect(url_for("user.edit_task", task_id=task.id))

        if new_status not in Task.STATUSES:
            flash("Invalid task status.", "danger")
            return redirect(url_for("user.edit_task", task_id=task.id))

        # Update task fields
        task.title = new_title
        task.description = new_description
        task.priority = new_priority
        task.status = new_status
        task.category_id = category.id if category else None

        # Update completion timestamp
        if new_status == "COMPLETED" and old_values["STATUS"] != "COMPLETED":
            task.completed_at = datetime.now(timezone.utc)

        elif new_status != "COMPLETED":
            task.completed_at = None

        # New values for activity comparison
        new_values = {
            "TITLE": new_title,
            "DESCRIPTION": new_description,
            "PRIORITY": new_priority,
            "STATUS": new_status,
            "CATEGORY": category.name if category else "None",
        }

        # Record activity only for changed fields
        for field, old_value in old_values.items():

            new_value = new_values[field]

            if old_value != new_value:

                activity = TaskActivity(
                    task_id=task.id,
                    performed_by=current_user.id,
                    action="TASK_UPDATED",
                    old_value=f"{field}: {old_value}",
                    new_value=f"{field}: {new_value}",
                )

                db.session.add(activity)

        try:
            db.session.commit()
            flash("Task updated successfully!", "success")

        except Exception:
            db.session.rollback()
            flash("Something went wrong while updating the task.", "danger")

        return redirect(url_for("user.tasks", task_id=task.id))

    return render_template("user/edit_task.html", task=task, categories=categories)


@user_bp.route("/view-task/<int:task_id>", methods=["GET"])
@login_required
def view_task(task_id):

    if current_user.role != "user":
        abort(403)

    task = Task.query.get_or_404(task_id)

    if task.assigned_to != current_user.id and task.created_by != current_user.id:
        abort(403)

    return render_template("user/view_task.html", task=task)


@user_bp.route("/delete_task/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id):
    if current_user.role != "user":
        abort(403)
    task = Task.query.get_or_404(task_id)

    try:
        db.session.delete(task)
        db.session.commit()
        flash("Task deleted successfully!", "success")

    except Exception as e:
        db.session.rollback()
        flash("Unable to delete task.", "danger")
        print("Delete error:", e)

    return redirect(url_for("user.tasks"))


@user_bp.route("/calendar", methods=["GET"])
@login_required
def calendar():
    if current_user.role != "user":
        abort(403)

    user_tasks = (
        Task.query.filter(
            Task.assigned_to == current_user.id, Task.due_date.isnot(None)
        )
        .order_by(Task.due_date.asc())
        .all()
    )

    calendar_tasks = [
        {
            "id": task.id,
            "title": task.title,
            "due_date": task.due_date.strftime("%Y-%m-%d"),
            "status": task.status,
            "priority": task.priority,
            "view_url": url_for("user.view_task", task_id=task.id),
        }
        for task in user_tasks
    ]

    return render_template("user/calendar.html", calendar_tasks=calendar_tasks)


@user_bp.route("/activities", methods=["GET"])
@login_required
def activities():

    if current_user.role != "user":
        abort(403)

    activities = (
        TaskActivity.query.filter_by(performed_by=current_user.id)
        .order_by(TaskActivity.created_at.desc())
        .all()
    )

    total_activities = len(activities)

    update_count = sum(
        1
        for activity in activities
        if any(
            word in activity.action.lower()
            for word in ["update", "edit", "status", "complet"]
        )
    )

    comment_count = sum(
        1 for activity in activities if "comment" in activity.action.lower()
    )

    return render_template(
        "user/activity.html",
        activities=activities,
        total_activities=total_activities,
        update_count=update_count,
        comment_count=comment_count,
    )


@user_bp.route("/add-comment/<int:task_id>", methods=["POST"])
@login_required
def add_comment(task_id):

    if current_user.role != "user":
        abort(403)

    task = Task.query.get_or_404(task_id)

    # Check whether the user has permission to comment
    if task.assigned_to != current_user.id and task.created_by != current_user.id:
        abort(403)

    message = request.form.get("message", "").strip()

    if not message:
        flash("Comment cannot be empty.", "warning")
        return redirect(url_for("user.view_task", task_id=task.id))

    # Create comment
    comment = TaskComment(task_id=task.id, user_id=current_user.id, message=message)

    # Record comment activity
    activity = TaskActivity(
        task_id=task.id,
        performed_by=current_user.id,
        action="COMMENT_ADDED",
        new_value="Added a comment",
    )

    try:
        db.session.add(comment)
        db.session.add(activity)
        db.session.commit()

        flash("Comment added successfully!", "success")

    except Exception:
        db.session.rollback()
        flash("Unable to add comment. Please try again.", "danger")

    return redirect(url_for("user.view_task", task_id=task.id))


@user_bp.route("/profile", methods=["GET"])
@login_required
def profile():

    if current_user.role != "user":
        abort(403)

    return render_template("user/profile.html", user=current_user)
