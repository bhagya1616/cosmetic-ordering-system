
from datetime import datetime
from flask_login import UserMixin
from app import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    password = db.Column(db.String(255), nullable=False)
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    cart_items = db.relationship(
        "Cart", backref="user", lazy=True,
        cascade="all, delete-orphan"
    )

    orders = db.relationship("Order", backref="user", lazy=True)

    def get_id(self):
        return str(self.user_id)

    def __repr__(self):
        return f"<User {self.email}>"
