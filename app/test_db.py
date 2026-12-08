
from sqlalchemy import text
from app import create_app, db

app = create_app()

with app.app_context():
    try:
        db.session.execute(text("SELECT 1"))
        print("MySQL Database Connected Successfully!")
    except Exception as e:
        print("Database Connection Failed!")
        print(e)
