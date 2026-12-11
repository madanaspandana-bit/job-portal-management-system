"""Flask application factory, error handlers, CSRF hook, and template helpers."""

from flask import Flask, render_template, session
from config import Config
from backend.auth import generate_csrf_token, require_csrf
from database.db import DatabaseError


def _safe_next_url(next_url: str | None) -> str | None:
    """Allow only relative internal redirect targets to prevent open redirects."""
    if next_url and next_url.startswith("/") and not next_url.startswith("//"):
        return next_url
    return None


def create_app(config_class=Config) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config.from_object(config_class)

    from backend.routes.main_routes import main_bp
    from backend.routes.auth_routes import auth_bp
    from backend.routes.user_routes import user_bp
    from backend.routes.admin_routes import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(admin_bp)

    @app.before_request
    def enforce_csrf():
        if app.config.get("WTF_CSRF_ENABLED", True):
            require_csrf()

    @app.context_processor
    def inject_globals():
        return {
            "csrf_token": generate_csrf_token,
            "current_role": session.get("role"),
            "current_user_name": session.get("user_name") or session.get("admin_name"),
            "current_user_email": session.get("user_email") or session.get("admin_email"),
            "safe_next_url": _safe_next_url,
        }

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        return render_template("errors/500.html"), 500

    @app.errorhandler(DatabaseError)
    def database_error(error):
        app.logger.error("Database error: %s", error)
        return (
            render_template(
                "errors/500.html",
                error_message="Database connection error. Please check MySQL configuration and try again.",
            ),
            500,
        )

    return app
