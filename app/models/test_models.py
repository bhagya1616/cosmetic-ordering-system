from app import create_app, db
from app.models import User, Category, Product, Cart, Admin, Order, OrderItem

app = create_app()

with app.app_context():
    try:
        print("Database:", db.engine.url.database)
        print("Models imported successfully!")

        tables = db.inspect(db.engine).get_table_names()
        print("Available Tables:", tables)

    except Exception as e:
        print("Error:", e)