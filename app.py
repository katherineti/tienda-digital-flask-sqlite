from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from decimal import Decimal, InvalidOperation
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user
from werkzeug.security import check_password_hash

app = Flask(__name__)

# Application configuration
app.config['SECRET_KEY'] = 'my-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///products.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database
db = SQLAlchemy(app)

# Login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to manage the store.'
login_manager.login_message_category = 'warning'


# Database models
class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)

    def __repr__(self):
        return f'<Product {self.title}>'


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(15), unique=True)
    password = db.Column(db.String(80))


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# --------------------------------
# VALIDATE PRODUCT FORM
# --------------------------------
def get_product_data():
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    price_value = request.form.get('price', '').strip()

    if not title or not description or not price_value:
        raise ValueError('All fields are required.')

    try:
        price = Decimal(price_value)
    except InvalidOperation:
        raise ValueError('Please enter a valid price.')

    if not price.is_finite() or price < 0:
        raise ValueError('Price must be a valid non-negative number.')

    if len(title) > 100:
        raise ValueError('The title cannot exceed 100 characters.')

    return title, description, price


# --------------------------------
# PUBLIC & AUTH ROUTES
# --------------------------------
@app.route('/')
def home():
    products = Product.query.order_by(Product.id.desc()).all()
    return render_template('home.html', products=products)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('home'))

        flash('Invalid username or password. Please try again.', 'danger')
        return render_template('login.html', username=username)

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Session closed successfully.', 'info')
    return redirect(url_for('login'))


# --------------------------------
# CREATE PRODUCT
# --------------------------------
@app.route('/add_product', methods=['GET', 'POST'])
@login_required
def add_product():
    if request.method == 'GET':
        return render_template('create_product.html', product=None)

    try:
        title, description, price = get_product_data()
        new_product = Product(title=title, description=description, price=price)
        db.session.add(new_product)
        db.session.commit()

        flash('Course added successfully!', 'success')
        return redirect(url_for('home'))

    except ValueError as error:
        flash(str(error), 'danger')
        return render_template('create_product.html', product=None)


# --------------------------------
# UPDATE PRODUCT
# --------------------------------
@app.route('/edit_product/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    product = db.get_or_404(Product, id)

    if request.method == 'POST':
        try:
            title, description, price = get_product_data()

            product.title = title
            product.description = description
            product.price = price

            db.session.commit()
            flash(f'"{product.title}" updated successfully!', 'success')
            return redirect(url_for('home'))

        except ValueError as error:
            flash(str(error), 'danger')

    # Reutilizamos create_product.html adaptado para modo Crear y Editar
    return render_template('create_product.html', product=product)


# --------------------------------
# DELETE PRODUCT
# --------------------------------
@app.route('/delete_product/<int:id>', methods=['POST'])
@login_required
def delete_product(id):
    product = db.get_or_404(Product, id)
    title = product.title
    db.session.delete(product)
    db.session.commit()

    flash(f'Course "{title}" deleted successfully.', 'success')
    return redirect(url_for('home'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)