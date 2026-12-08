import os
from werkzeug.security import generate_password_hash
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

from app.config import Config

db = SQLAlchemy()
login_manager = LoginManager()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please login first."
    login_manager.login_message_category = "warning"

    # Import all models
    from app.models import User, Category, Product, Cart, Admin, Order, OrderItem

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register Authentication Blueprint
    from app.routes.auth import auth
    app.register_blueprint(auth)

    # Register Admin Blueprint
    from app.routes.admin import admin_bp
    app.register_blueprint(admin_bp)

    # Register Customer Blueprint
    from app.routes.customer import customer
    app.register_blueprint(customer)
    with app.app_context():
        db.create_all()

        admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        admin_password = os.getenv("ADMIN_PASSWORD", "")
        admin_name = os.getenv("ADMIN_NAME", "Administrator")

        if admin_email and admin_password:
            existing_admin = Admin.query.filter_by(
                email=admin_email
            ).first()

            if not existing_admin:
                new_admin = Admin(
                    full_name=admin_name,
                    email=admin_email,
                    password=generate_password_hash(admin_password)
                )
                db.session.add(new_admin)
                db.session.commit()

    return app
