from datetime import datetime, timezone

from app.extensions import db

# Association table for Task and Label
task_labels = db.Table(
    "task_labels",
    db.Column(
        "task_id",
        db.Integer,
        db.ForeignKey("tasks.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "label_id",
        db.Integer,
        db.ForeignKey("labels.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Label(db.Model):

    __tablename__ = "labels"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(50), unique=True, nullable=False)

    description = db.Column(db.Text, nullable=True)

    color = db.Column(db.String(7), default="#808080", nullable=False)

    is_active = db.Column(db.Boolean, default=True, nullable=False)

    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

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

    # Relationships
    creator = db.relationship(
        "User", foreign_keys=[created_by_id], backref="created_labels"
    )

    tasks = db.relationship("Task", secondary=task_labels, back_populates="labels")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "color": self.color,
            "is_active": self.is_active,
            "created_by_id": self.created_by_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    def __repr__(self):
        return f"<Label {self.name}>"
