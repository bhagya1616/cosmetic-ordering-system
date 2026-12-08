
from app import create_app, db
from app.models.order import Admin
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():

    email = "admin@gmail.com"

    existing_admin = Admin.query.filter_by(email=email).first()

    if existing_admin:
        print("Admin account already exists!")

    else:
        admin = Admin(
            full_name="System Admin",
            email=email,
            password=generate_password_hash("Admin@123")
        )

        db.session.add(admin)
        db.session.commit()

        print("Admin Account Created Successfully!")
        print("Email:", email)
        print("Password: Admin@123")
