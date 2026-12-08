
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename
from app.models.order import Admin
from app import db
import os

UPLOAD_FOLDER = "app/static/uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# Admin Login
@admin_bp.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        admin = Admin.query.filter_by(email=email).first()

        if admin and check_password_hash(admin.password, password):
            session.clear()
            session["admin_id"] = admin.admin_id
            session["admin_name"] = admin.full_name

            flash("Admin login successful!", "success")
            return redirect(url_for("admin.dashboard"))

        flash("Invalid admin email or password.", "danger")

    return render_template("admin/login.html")


# Admin Dashboard
@admin_bp.route("/dashboard")
def dashboard():

    if "admin_id" not in session:
        return redirect(url_for("admin.login"))

    from app.models.product import Product
    from app.models.user import User
    from app.models.order import Order
    from sqlalchemy import func

    total_products = Product.query.count()
    total_customers = User.query.count()
    total_orders = Order.query.count()

    total_revenue = db.session.query(
        func.coalesce(func.sum(Order.total_amount), 0)
    ).filter(Order.order_status != "Cancelled").scalar()

    recent_orders = Order.query.order_by(
        Order.order_date.desc()
    ).limit(5).all()

    low_stock_products = Product.query.filter(
        Product.stock <= 5
    ).order_by(Product.stock.asc()).all()

    return render_template(
        "admin/dashboard.html",
        total_products=total_products,
        total_customers=total_customers,
        total_orders=total_orders,
        total_revenue=total_revenue,
        recent_orders=recent_orders,
        low_stock_products=low_stock_products
    )


# Admin Logout
@admin_bp.route("/logout")
def logout():
    session.clear()
    flash("Admin logged out successfully.", "success")
    return redirect(url_for("admin.login"))


# Add Product
@admin_bp.route("/products/add", methods=["GET", "POST"])
def add_product():

    if "admin_id" not in session:
        return redirect(url_for("admin.login"))

    from app.models.product import Product, Category

    if request.method == "POST":

        product_name = request.form.get("product_name")
        category_id = request.form.get("category_id")
        description = request.form.get("description")
        price = request.form.get("price")
        stock = request.form.get("stock")

        image = request.files.get("image")
        image_filename = None

        if image and image.filename:

            if not allowed_file(image.filename):
                flash("Only PNG, JPG, JPEG and WEBP images are allowed!", "danger")
                return redirect(url_for("admin.add_product"))

            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            filename = secure_filename(image.filename)
            image.save(os.path.join(UPLOAD_FOLDER, filename))
            image_filename = filename

        product = Product(
            product_name=product_name,
            category_id=category_id,
            description=description,
            price=price,
            stock=stock,
            image=image_filename
        )

        db.session.add(product)
        db.session.commit()

        flash("Product Added Successfully!", "success")
        return redirect(url_for("admin.add_product"))

    categories = Category.query.all()

    return render_template(
        "admin/add_product.html",
        categories=categories
    )


# View All Products
@admin_bp.route("/products")
def products():

    if "admin_id" not in session:
        return redirect(url_for("admin.login"))

    from app.models.product import Product

    all_products = Product.query.all()

    return render_template(
        "admin/products.html",
        products=all_products
    )


# Edit Product
@admin_bp.route("/products/edit/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):

    if "admin_id" not in session:
        return redirect(url_for("admin.login"))

    from app.models.product import Product, Category

    product = db.session.get(Product, product_id)

    if product is None:
        flash("Product not found!", "danger")
        return redirect(url_for("admin.products"))

    categories = Category.query.all()

    if request.method == "POST":

        product.product_name = request.form.get("product_name")
        product.category_id = request.form.get("category_id")
        product.description = request.form.get("description")
        product.price = request.form.get("price")
        product.stock = request.form.get("stock")

        image = request.files.get("image")

        if image and image.filename:

            if not allowed_file(image.filename):
                flash("Only PNG, JPG, JPEG and WEBP images are allowed!", "danger")
                return redirect(
                    url_for("admin.edit_product", product_id=product_id)
                )

            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            filename = secure_filename(image.filename)
            image.save(os.path.join(UPLOAD_FOLDER, filename))
            product.image = filename

        db.session.commit()

        flash("Product Updated Successfully!", "success")
        return redirect(url_for("admin.products"))

    return render_template(
        "admin/edit_product.html",
        product=product,
        categories=categories
    )


# Delete Product
@admin_bp.route("/products/delete/<int:product_id>", methods=["POST"])
def delete_product(product_id):

    if "admin_id" not in session:
        return redirect(url_for("admin.login"))

    from app.models.product import Product

    product = db.session.get(Product, product_id)

    if product is None:
        flash("Product not found!", "danger")
        return redirect(url_for("admin.products"))

    db.session.delete(product)
    db.session.commit()

    flash("Product Deleted Successfully!", "success")
    return redirect(url_for("admin.products"))


# Manage Categories
@admin_bp.route("/categories")
def categories():

    if "admin_id" not in session:
        return redirect(url_for("admin.login"))

    from app.models.product import Category

    all_categories = Category.query.order_by(
        Category.category_id.asc()
    ).all()

    return render_template(
        "admin/categories.html",
        categories=all_categories
    )


# Add Category
@admin_bp.route("/categories/add", methods=["GET", "POST"])
def add_category():

    if "admin_id" not in session:
        return redirect(url_for("admin.login"))

    from app.models.product import Category

    if request.method == "POST":

        category_name = request.form.get("category_name", "").strip()
        description = request.form.get("description", "").strip()

        if not category_name:
            flash("Category name is required!", "danger")
            return redirect(url_for("admin.add_category"))

        existing_category = Category.query.filter(
            db.func.lower(Category.category_name) == category_name.lower()
        ).first()

        if existing_category:
            flash("This category already exists!", "warning")
            return redirect(url_for("admin.add_category"))

        category = Category(
            category_name=category_name,
            description=description
        )

        db.session.add(category)
        db.session.commit()

        flash("Category Added Successfully!", "success")
        return redirect(url_for("admin.categories"))

    return render_template("admin/add_category.html")


# Edit Category
@admin_bp.route("/categories/edit/<int:category_id>", methods=["GET", "POST"])
def edit_category(category_id):

    if "admin_id" not in session:
        return redirect(url_for("admin.login"))

    from app.models.product import Category

    category = db.session.get(Category, category_id)

    if category is None:
        flash("Category not found!", "danger")
        return redirect(url_for("admin.categories"))

    if request.method == "POST":

        category_name = request.form.get("category_name", "").strip()
        description = request.form.get("description", "").strip()

        if not category_name:
            flash("Category name is required!", "danger")
            return redirect(
                url_for("admin.edit_category", category_id=category_id)
            )

        existing_category = Category.query.filter(
            db.func.lower(Category.category_name) == category_name.lower(),
            Category.category_id != category_id
        ).first()

        if existing_category:
            flash("This category name already exists!", "warning")
            return redirect(
                url_for("admin.edit_category", category_id=category_id)
            )

        category.category_name = category_name
        category.description = description

        db.session.commit()

        flash("Category Updated Successfully!", "success")
        return redirect(url_for("admin.categories"))

    return render_template(
        "admin/edit_category.html",
        category=category
    )


# Delete Category
@admin_bp.route("/categories/delete/<int:category_id>", methods=["POST"])
def delete_category(category_id):

    if "admin_id" not in session:
        return redirect(url_for("admin.login"))

    from app.models.product import Category, Product

    category = db.session.get(Category, category_id)

    if category is None:
        flash("Category not found!", "danger")
        return redirect(url_for("admin.categories"))

    # Do not delete a category that contains products
    products_exist = Product.query.filter_by(
        category_id=category_id
    ).first()

    if products_exist:
        flash(
            "This category contains products. Move or delete those products first.",
            "warning"
        )
        return redirect(url_for("admin.categories"))

    db.session.delete(category)
    db.session.commit()

    flash("Category Deleted Successfully!", "success")
    return redirect(url_for("admin.categories"))


# View All Orders
@admin_bp.route("/orders")
def orders():

    if "admin_id" not in session:
        return redirect(url_for("admin.login"))

    from app.models.order import Order

    all_orders = Order.query.order_by(
        Order.order_date.desc()
    ).all()

    return render_template(
        "admin/orders.html",
        orders=all_orders
    )


# Update Order Status
@admin_bp.route("/orders/update/<int:order_id>", methods=["POST"])
def update_order_status(order_id):

    if "admin_id" not in session:
        return redirect(url_for("admin.login"))

    from app.models.order import Order

    order = Order.query.get_or_404(order_id)

    new_status = request.form.get("order_status")

    allowed_statuses = [
        "Pending",
        "Confirmed",
        "Shipped",
        "Delivered",
        "Cancelled"
    ]

    if new_status not in allowed_statuses:
        flash("Invalid order status!", "danger")
        return redirect(url_for("admin.orders"))

    order.order_status = new_status
    db.session.commit()

    flash("Order status updated successfully!", "success")
    return redirect(url_for("admin.orders"))
