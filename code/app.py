from flask import Flask, render_template,request , redirect , url_for,session
from models import init_db
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'SecretKey1'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///Database.sqlite3'
db, Customer, Category, Cart, CartItem, Product = init_db(app)

# manager usernmae and password
managers={'manager1':'123','james':'aac','manager2':'asd'}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/manager_login", methods=["GET", "POST"])
def manager_login():
    if request.method == "POST":
        name1 = request.form.get('m_name')
        pwd = request.form.get('m_pass')
        print("Username:", name1)
        print("Password:", pwd)
        error_message = "Invalid username or password. Please try again."
        if name1 not in managers:
            error_message = "Invalid username . Please try again."
            return render_template('manager_login.html',error=error_message)
        else:
            if managers[name1] != pwd:
                error_message = "Invalid Password . Please try again."
                return render_template('manager_login.html',error=error_message)
            else:
                return redirect(url_for('manager_home')) 
    return render_template("manager_login.html")

@app.route("/customer_login", methods=["GET", "POST"])
def customer_login():
    if request.method == "POST":
        username = request.form["user_email"]
        password = request.form["user_pass"]
        customer = Customer.query.filter_by(password=password, username=username).first()
        if customer is None:
            error_message = "Invalid username or password. Please try again."
            return render_template("customer_login.html", error=error_message)
        else:
            session['customer_id'] = customer.id
            return redirect(url_for("home"))
    return render_template("customer_login.html")        

@app.route("/customer_register", methods=['GET', 'POST'])
def customer_register():
    if request.method == 'POST':
        username = request.form["username"]
        password = request.form["password"]
        customer = Customer(username=username, password=password)
        db.session.add(customer)
        db.session.commit()
        return redirect("/")
    return render_template("customer_register.html")
 # manager home
@app.route("/manager_home")
def manager_home():
    categories = Category.query.all()
    for category in categories:
        category.products = Product.query.filter_by(category_id=category.id).all()
        category.edit_url = url_for("edit_category", category_id=category.id)
        category.remove_url = url_for("remove_category", category_id=category.id)
    return render_template("manager_home.html", categories=categories)

@app.route("/create_category", methods=["GET", "POST"])
def create_category():
    if request.method == "POST":
        category_name = request.form["category_name"]
        new_category = Category(name=category_name)
        db.session.add(new_category)
        db.session.commit()
        return redirect(url_for("manager_home"))
    return render_template("create_category.html")

@app.route("/add_product", methods=["GET", "POST"])
def add_product():
    if request.method == "GET":
        categories = Category.query.all()
        return render_template("add_product.html", categories=categories)
    else:
        product_name = request.form["product_name"]
        product_price = request.form["product_price"]
        category_id = request.form["product_category"]
        manufacture_date_str = request.form["manufacture_date"]
        manufacture_date = datetime.strptime(manufacture_date_str, "%Y-%m-%d").date()
        new_product = Product(name=product_name, price=product_price, category_id=category_id, manufacture_date=manufacture_date)
        db.session.add(new_product)
        db.session.commit()
        return redirect(url_for("manager_home"))
    
@app.route("/edit_category/<int:category_id>", methods=["GET", "POST"])
def edit_category(category_id):
    category = Category.query.get(category_id)
    if request.method == "POST":
        new_name = request.form.get("new_name")
        category.name = new_name
        db.session.commit()
        return redirect(url_for("manager_home"))
    return render_template("edit_category.html", category=category)

@app.route("/edit_product/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):
    product = Product.query.get(product_id)
    if request.method == "POST":
        new_name = request.form.get("new_name")
        new_price = float(request.form.get("new_price"))  
        new_manufacture_date = datetime.strptime(request.form.get("new_manufacture_date"), "%Y-%m-%d").date()
        product.name = new_name
        product.price = new_price
        product.manufacture_date = new_manufacture_date
        db.session.commit()
        return redirect(url_for("manager_home"))
    return render_template("edit_product.html", product=product)

@app.route("/remove_category/<int:category_id>", methods=["GET", "POST"])
def remove_category(category_id):
    category = Category.query.get(category_id)
    if request.method == "POST":
        products = Product.query.filter_by(category_id=category.id).all()
        for product in products:
            db.session.delete(product)
        db.session.delete(category)
        db.session.commit()
        return redirect(url_for("manager_home"))
    return render_template("remove_category.html", category=category)

@app.route("/delete_product/<int:product_id>", methods=["POST"])
def delete_product(product_id):
    product = Product.query.get(product_id)
    if product:
        db.session.delete(product)
        db.session.commit()
    return redirect(url_for("manager_home"))

#customer home
@app.route("/home", methods=["GET", "POST"])
def home():
        categories = Category.query.all()
        for category in categories:
            category.products = Product.query.filter_by(category_id=category.id).all()
        return render_template("home.html", categories=categories)
    
@app.route("/search", methods=["GET", "POST"])
def search():
    if request.method == "POST":
        query = request.form.get("query")
        if query:
            products = Product.query.filter(
                (Product.name.ilike(f"%{query}%")) | (Product.category.has(Category.name.ilike(f"%{query}%")))
            ).all()
            return render_template("search_result.html", products=products, query=query)
        return render_template("search_result.html", products=[], query="")
    return render_template("search_result.html", products=[], query="")    

def get_current_customer_id():
    return session.get('customer_id')

@app.route("/add_to_cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    customer_id = get_current_customer_id()
    customer = Customer.query.get_or_404(customer_id)
    cart = Cart.query.filter_by(customer=customer).first()

    if cart:
        cart_item = CartItem.query.filter_by(cart=cart, product=product).first()
        if not cart_item:
            cart_item = CartItem(cart=cart, product=product)
            db.session.add(cart_item)
        db.session.commit()
    else:
        new_cart = Cart(customer=customer)
        db.session.add(new_cart)
        db.session.commit()

        new_cart_item = CartItem(cart=new_cart, product=product)  # Set the cart_id here
        db.session.add(new_cart_item)
        db.session.commit()

    return redirect("/cart")

@app.route("/cart")
def cart():
    customer_id = get_current_customer_id()
    customer = Customer.query.get_or_404(customer_id)
    cart = Cart.query.filter_by(customer=customer).first()

    if cart:
        cart_items = cart.items
        total_amount = sum(item.product.price for item in cart_items)
    else:
        cart_items = []
        total_amount = 0

    return render_template("cart.html", cart_items=cart_items, total_amount=total_amount)

@app.route("/remove_from_cart/<int:cart_item_id>", methods=["POST"])
def remove_from_cart(cart_item_id):
    cart_item = CartItem.query.get_or_404(cart_item_id)
    db.session.delete(cart_item)
    db.session.commit()
    return redirect("/cart")

@app.route("/buy", methods=["POST"])
def buy():
    customer_id = get_current_customer_id()
    customer = Customer.query.get_or_404(customer_id)
    cart = Cart.query.filter_by(customer=customer).first()

    if cart:
        cart_items = cart.items
        for cart_item in cart_items:
            db.session.delete(cart_item)

        db.session.delete(cart)
        db.session.commit()
        return redirect(url_for('order_successful'))
    else:
        return "Error: Cart is empty"

@app.route("/order_successful")
def order_successful():
    return render_template("order_successful.html")
 
if  __name__ == "__main__":
    app.run(debug=True)