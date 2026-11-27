from datetime import datetime, timezone

from app.extensions import db
from app.models.label import task_labels


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)

    # Basic task information
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)

    # Task ownership
    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
    )

    assigned_to = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True,
    )

    # Category
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Task status and priority
    status = db.Column(
        db.String(20),
        nullable=False,
        default="TODO",
    )

    priority = db.Column(
        db.String(10),
        nullable=False,
        default="MEDIUM",
    )

    # Deadline
    due_date = db.Column(
        db.DateTime(timezone=True),
        nullable=True,
    )

    # Timestamps
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    completed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    creator = db.relationship(
        "User",
        foreign_keys=[created_by],
        backref="created_tasks",
    )

    assignee = db.relationship(
        "User",
        foreign_keys=[assigned_to],
        backref="assigned_tasks",
    )

    category = db.relationship(
        "Category",
        back_populates="tasks",
    )

    labels = db.relationship(
        "Label",
        secondary=task_labels,
        back_populates="tasks",
    )

    comments = db.relationship(
        "TaskComment",
        backref="task",
        cascade="all, delete-orphan",
        lazy=True,
        order_by="TaskComment.created_at",
    )

    activities = db.relationship(
        "TaskActivity",
        backref="task",
        cascade="all, delete-orphan",
        lazy=True,
        order_by="TaskActivity.created_at",
    )

    # Database indexes
    __table_args__ = (
        db.Index("idx_task_status", "status"),
        db.Index("idx_task_assignee_status", "assigned_to", "status"),
        db.Index("idx_task_due_date", "due_date"),
        db.Index("idx_task_creator", "created_by"),
        db.Index("idx_task_category", "category_id"),
    )

    # Available statuses
    STATUSES = [
        "TODO",
        "IN_PROGRESS",
        "IN_REVIEW",
        "COMPLETED",
        "BLOCKED",
    ]

    # Available priorities
    PRIORITIES = [
        "LOW",
        "MEDIUM",
        "HIGH",
        "URGENT",
    ]

    @property
    def is_overdue(self):
        """Check whether the task deadline has passed."""

        if not self.due_date or self.status == "COMPLETED":
            return False

        due = self.due_date

        # Treat naive datetime values as UTC
        if due.tzinfo is None:
            due = due.replace(tzinfo=timezone.utc)

        return due < datetime.now(timezone.utc)

    @property
    def is_completed(self):
        """Check whether the task is completed."""
        return self.status == "COMPLETED"

    def mark_completed(self):
        """Mark task as completed."""
        self.status = "COMPLETED"
        self.completed_at = datetime.now(timezone.utc)

    def mark_incomplete(self):
        """Reopen a completed task."""
        self.status = "TODO"
        self.completed_at = None

    def __repr__(self):
        return f"<Task {self.id}: {self.title}>"


class TaskComment(db.Model):
    __tablename__ = "task_comments"

    id = db.Column(db.Integer, primary_key=True)

    task_id = db.Column(
        db.Integer,
        db.ForeignKey("tasks.id"),
        nullable=False,
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
    )

    message = db.Column(
        db.Text,
        nullable=False,
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship
    user = db.relationship(
        "User",
        backref="task_comments",
    )

    def __repr__(self):
        return f"<TaskComment {self.id}>"


class TaskActivity(db.Model):

    __tablename__ = "task_activities"

    id = db.Column(db.Integer, primary_key=True)

    task_id = db.Column(
        db.Integer,
        db.ForeignKey("tasks.id"),
        nullable=False,
    )

    performed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
    )

    action = db.Column(
        db.String(100),
        nullable=False,
    )

    old_value = db.Column(
        db.Text,
        nullable=True,
    )

    new_value = db.Column(
        db.Text,
        nullable=True,
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship
    user = db.relationship(
        "User",
        backref="task_activities",
    )

    def __repr__(self):
        return f"<TaskActivity {self.id}: {self.action}>"
