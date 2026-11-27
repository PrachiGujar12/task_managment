from flask import Blueprint

tasks_bp = Blueprint("tasks", __name__, url_prefix="/tasks")


@tasks_bp.route("/")
def task_list():
    return "All Tasks"


@tasks_bp.route("/create")
def create_task():
    return "Create Task"


@tasks_bp.route("/<int:task_id>")
def task_detail(task_id):
    return f"Task Details: {task_id}"
