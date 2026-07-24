"""
Expense Tracker - Flask + SQLAlchemy + Flask-Login
----------------------------------------------------
This is your main application file. It contains:
  1. App setup & configuration
  2. Database models (User, Expense)
  3. Auth routes (register, login, logout)
  4. CRUD routes (add, view, edit, delete expenses)

Read through this top to bottom before you touch anything -
understanding this file is the whole point of the project.
"""

from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user,
    login_required, logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from sqlalchemy import func

# ---------- APP SETUP ----------
app = Flask(__name__)
app.config['SECRET_KEY'] = 'change-this-to-something-random'  # used to secure sessions/cookies
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///expenses.db'  # creates a local file: expenses.db

db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'  # redirects here if @login_required blocks access


# ---------- DATABASE MODELS ----------
# Each class below becomes a table in the database.
# SQLAlchemy turns these Python classes into SQL CREATE TABLE statements for you.

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    # one user can have many expenses -> this creates that relationship
    expenses = db.relationship('Expense', backref='owner', lazy=True)

    def set_password(self, password):
        # never store raw passwords - always hash them
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(200))
    date = db.Column(db.Date, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # links to a User


@login_manager.user_loader
def load_user(user_id):
    # Flask-Login calls this to figure out who's logged in from the session cookie
    return User.query.get(int(user_id))


# ---------- AUTH ROUTES ----------

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash('Username already taken.')
            return redirect(url_for('register'))

        new_user = User(username=username)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        flash('Account created! Please log in.')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


# ---------- CRUD ROUTES ----------

@app.route('/')
@login_required
def dashboard():
    # optional filters passed via query string, e.g. /?category=Food
    category_filter = request.args.get('category')

    query = Expense.query.filter_by(user_id=current_user.id)
    if category_filter and category_filter != 'All':
        query = query.filter_by(category=category_filter)

    expenses = query.order_by(Expense.date.desc()).all()

    # aggregate: total spent per category (for the chart + badges)
    monthly_totals = (
        db.session.query(Expense.category, func.sum(Expense.amount))
        .filter(Expense.user_id == current_user.id)
        .group_by(Expense.category)
        .all()
    )

    total_spent = sum(e.amount for e in expenses)

    # all distinct categories the user has used, for the filter dropdown
    all_categories = [c[0] for c in db.session.query(Expense.category)
                       .filter_by(user_id=current_user.id).distinct()]

    # data formatted for Chart.js: needs plain lists, not SQLAlchemy Row objects
    chart_labels = [row[0] for row in monthly_totals]
    chart_values = [float(row[1]) for row in monthly_totals]

    return render_template(
        'dashboard.html',
        expenses=expenses,
        monthly_totals=monthly_totals,
        total_spent=total_spent,
        all_categories=all_categories,
        selected_category=category_filter or 'All',
        chart_labels=chart_labels,
        chart_values=chart_values
    )


@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_expense():
    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            if amount <= 0:
                raise ValueError('Amount must be positive.')
        except (ValueError, KeyError):
            flash('Please enter a valid amount greater than 0.')
            return redirect(url_for('add_expense'))

        category = request.form['category']
        description = request.form.get('description', '').strip()

        new_expense = Expense(
            amount=amount,
            category=category,
            description=description,
            user_id=current_user.id
        )
        db.session.add(new_expense)
        db.session.commit()

        flash('Expense added.')
        return redirect(url_for('dashboard'))

    return render_template('add_expense.html')


@app.route('/edit/<int:expense_id>', methods=['GET', 'POST'])
@login_required
def edit_expense(expense_id):
    expense = Expense.query.get_or_404(expense_id)

    # security check: make sure this expense actually belongs to the logged-in user
    if expense.user_id != current_user.id:
        flash("You don't have permission to edit this.")
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        try:
            new_amount = float(request.form['amount'])
            if new_amount <= 0:
                raise ValueError('Amount must be positive.')
        except (ValueError, KeyError):
            flash('Please enter a valid amount greater than 0.')
            return redirect(url_for('edit_expense', expense_id=expense.id))

        expense.amount = new_amount
        expense.category = request.form['category']
        expense.description = request.form.get('description', '').strip()
        db.session.commit()

        flash('Expense updated.')
        return redirect(url_for('dashboard'))

    return render_template('edit_expense.html', expense=expense)


@app.route('/delete/<int:expense_id>', methods=['POST'])
@login_required
def delete_expense(expense_id):
    expense = Expense.query.get_or_404(expense_id)

    if expense.user_id != current_user.id:
        flash("You don't have permission to delete this.")
        return redirect(url_for('dashboard'))

    db.session.delete(expense)
    db.session.commit()

    flash('Expense deleted.')
    return redirect(url_for('dashboard'))


# ---------- RUN ----------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # creates expenses.db and tables on first run
    app.run(debug=True)
