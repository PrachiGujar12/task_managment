from flask import Flask

from config import Config
from app.extensions import db, login_manager, migrate, csrf


def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    # Where to send users who are not logged in
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "danger"

    from app.models.tasks import Task, TaskComment, TaskActivity
    from app.models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register blueprints
    from app.auth.routes import auth_bp
    from app.tasks.routes import tasks_bp
    from app.admin.routes import admin_bp
    from app.main.routes import main_bp
    from app.user.routes import user_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(user_bp, url_prefix="/user")

    return app
