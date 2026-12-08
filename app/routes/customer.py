
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from app import db
from app.models.product import Product, Cart

customer = Blueprint("customer", __name__)


# Customer Home
@customer.route("/")
@login_required
def home():

    from sqlalchemy import func
    from app.models.order import OrderItem

    best_sellers = (
        db.session.query(
            Product,
            func.sum(OrderItem.quantity).label("total_sold")
        )
        .join(
            OrderItem,
            Product.product_id == OrderItem.product_id
        )
        .group_by(Product.product_id)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(4)
        .all()
    )

    if not best_sellers:
        best_sellers = [
            (product, 0)
            for product in Product.query
            .order_by(Product.created_at.desc())
            .limit(4)
            .all()
        ]

    return render_template(
        "customer/home.html",
        best_sellers=best_sellers
    )


# Products with Search, Category, Sorting and Price Filter
@customer.route("/products")
@login_required
def products():

    from app.models.product import Category

    search = request.args.get("search", "").strip()
    category_id = request.args.get("category", "").strip()
    sort_by = request.args.get("sort", "").strip()

    min_price_input = request.args.get("min_price", "").strip()
    max_price_input = request.args.get("max_price", "").strip()

    query = Product.query

    if search:
        query = query.filter(
            Product.product_name.ilike(f"%{search}%")
        )

    if category_id:
        query = query.filter(
            Product.category_id == category_id
        )

    try:
        min_price = float(min_price_input) if min_price_input else None

        if min_price is not None:
            if min_price < 0:
                raise ValueError

            query = query.filter(Product.price >= min_price)

    except ValueError:
        min_price_input = ""
        flash("Please enter a valid minimum price!", "warning")

    try:
        max_price = float(max_price_input) if max_price_input else None

        if max_price is not None:
            if max_price < 0:
                raise ValueError

            query = query.filter(Product.price <= max_price)

    except ValueError:
        max_price_input = ""
        flash("Please enter a valid maximum price!", "warning")

    if sort_by == "low_to_high":
        query = query.order_by(Product.price.asc())

    elif sort_by == "high_to_low":
        query = query.order_by(Product.price.desc())

    elif sort_by == "name":
        query = query.order_by(Product.product_name.asc())

    else:
        query = query.order_by(Product.created_at.desc())

    all_products = query.all()
    categories = Category.query.all()

    return render_template(
        "customer/products.html",
        products=all_products,
        categories=categories,
        search=search,
        selected_category=category_id,
        sort_by=sort_by,
        min_price=min_price_input,
        max_price=max_price_input
    )


# Add to Cart
@customer.route("/add-to-cart/<int:product_id>", methods=["POST"])
@login_required
def add_to_cart(product_id):

    product = Product.query.get_or_404(product_id)

    if product.stock <= 0:
        flash("Product is out of stock!", "danger")
        return redirect(url_for("customer.products"))

    cart_item = Cart.query.filter_by(
        user_id=current_user.user_id,
        product_id=product_id
    ).first()

    if cart_item:

        if cart_item.quantity < product.stock:
            cart_item.quantity += 1
            flash("Cart quantity updated!", "success")
        else:
            flash("Maximum available stock reached!", "warning")

    else:

        cart_item = Cart(
            user_id=current_user.user_id,
            product_id=product_id,
            quantity=1
        )

        db.session.add(cart_item)
        flash("Product added to cart!", "success")

    db.session.commit()

    return redirect(url_for("customer.products"))


# Product Details
@customer.route("/product/<int:product_id>")
@login_required
def product_details(product_id):

    product = Product.query.get_or_404(product_id)

    return render_template(
        "customer/product_details.html",
        product=product
    )


# My Cart
@customer.route("/cart")
@login_required
def cart():

    cart_items = Cart.query.filter_by(
        user_id=current_user.user_id
    ).all()

    total_amount = sum(
        item.product.price * item.quantity
        for item in cart_items
    )

    return render_template(
        "customer/cart.html",
        cart_items=cart_items,
        total_amount=total_amount
    )


# Remove from Cart
@customer.route("/remove-from-cart/<int:cart_id>", methods=["POST"])
@login_required
def remove_from_cart(cart_id):

    cart_item = Cart.query.filter_by(
        cart_id=cart_id,
        user_id=current_user.user_id
    ).first_or_404()

    db.session.delete(cart_item)
    db.session.commit()

    flash("Product removed from cart successfully!", "success")

    return redirect(url_for("customer.cart"))


# Checkout
@customer.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():

    from app.models.order import Order, OrderItem

    cart_items = Cart.query.filter_by(
        user_id=current_user.user_id
    ).all()

    if not cart_items:
        flash("Your cart is empty!", "warning")
        return redirect(url_for("customer.cart"))

    total_amount = sum(
        item.product.price * item.quantity
        for item in cart_items
    )

    if request.method == "POST":

        shipping_address = request.form.get(
            "shipping_address", ""
        ).strip()

        payment_method = request.form.get(
            "payment_method", "COD"
        )

        if not shipping_address:
            flash("Please enter delivery address!", "danger")
            return redirect(url_for("customer.checkout"))

        if payment_method != "COD":
            flash("Invalid payment method!", "danger")
            return redirect(url_for("customer.checkout"))

        # Check Product Stock
        for item in cart_items:

            if item.quantity > item.product.stock:
                flash(
                    f"Insufficient stock for {item.product.product_name}",
                    "danger"
                )
                return redirect(url_for("customer.cart"))

        # Create Order
        new_order = Order(
            user_id=current_user.user_id,
            total_amount=total_amount,
            payment_method="COD",
            order_status="Pending",
            shipping_address=shipping_address
        )

        db.session.add(new_order)
        db.session.flush()

        # Save Order Items and Update Stock
        for item in cart_items:

            order_item = OrderItem(
                order_id=new_order.order_id,
                product_id=item.product_id,
                quantity=item.quantity,
                price=item.product.price
            )

            db.session.add(order_item)

            item.product.stock -= item.quantity

            db.session.delete(item)

        db.session.commit()

        flash("Order placed successfully!", "success")

        return redirect(
            url_for(
                "customer.order_success",
                order_id=new_order.order_id
            )
        )

    return render_template(
        "customer/checkout.html",
        cart_items=cart_items,
        total_amount=total_amount
    )


# Order Success
@customer.route("/order-success/<int:order_id>")
@login_required
def order_success(order_id):

    from app.models.order import Order

    order = Order.query.filter_by(
        order_id=order_id,
        user_id=current_user.user_id
    ).first_or_404()

    return render_template(
        "customer/order_success.html",
        order=order
    )


# My Orders
@customer.route("/my-orders")
@login_required
def my_orders():

    from app.models.order import Order

    orders = Order.query.filter_by(
        user_id=current_user.user_id
    ).order_by(Order.order_date.desc()).all()

    return render_template(
        "customer/my_orders.html",
        orders=orders
    )


# Customer Profile
@customer.route("/profile", methods=["GET", "POST"])
@login_required
def profile():

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not full_name or not phone:
            flash("Name and Phone Number are required!", "danger")
            return redirect(url_for("customer.profile"))

        current_user.full_name = full_name
        current_user.phone = phone
        current_user.address = address

        db.session.commit()

        flash("Profile updated successfully!", "success")

        return redirect(url_for("customer.profile"))

    return render_template("customer/profile.html")
