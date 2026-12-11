"""Blueprints da aplicação."""
from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp
from routes.public_routes import public_bp
from routes.user_routes import user_bp

ALL_BLUEPRINTS = (public_bp, auth_bp, user_bp, admin_bp)
