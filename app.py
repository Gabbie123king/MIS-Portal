import math
import secrets
from functools import wraps

import requests
from flask import Flask, render_template, request, redirect, url_for, flash, session

from config import API_URL, PAGE_SIZE

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)


# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            flash('Please login to access this page', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)

    return decorated_function


@app.route("/")
@login_required
def index():
    return render_template("index.html")


@app.route("/customers")
@login_required
def customers():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", PAGE_SIZE))

    headers = {}
    if 'token' in session:
        headers['Authorization'] = f'Bearer {session["token"]}'

    try:
        api_url = f"{API_URL}/customer"
        response = requests.get(api_url, headers=headers)

        if response.status_code == 401:
            flash('Your session has expired. Please login again.', 'warning')
            return redirect(url_for('login'))

        response.raise_for_status()
        customers = response.json()

    except requests.exceptions.HTTPError as e:
        print(f"HTTP Error fetching customers: {e}")
        customers = []
        flash(f'Error fetching customers: HTTP {response.status_code}', 'danger')
    except Exception as e:
        print(f"Unexpected error fetching customers: {e}")
        customers = []
        flash(f'Error: {str(e)}', 'danger')

    total_customers = len(customers)
    total_pages = math.ceil(total_customers / page_size) if total_customers > 0 else 1

    if page < 1:
        page = 1
    elif page > total_pages and total_pages > 0:
        page = total_pages

    start = (page - 1) * page_size
    end = start + page_size
    paginated_customers = customers[start:end]

    return render_template(
        "customers.html",
        customers=paginated_customers,
        page=page,
        total_pages=total_pages,
        total_customers=total_customers,
        page_size=page_size,
        min=min
    )


@app.route("/customer/<customer_id>")
@login_required
def customer_detail(customer_id):
    headers = {}
    if 'token' in session:
        headers['Authorization'] = f'Bearer {session["token"]}'

    try:
        response = requests.get(f"{API_URL}/customer/{customer_id}", headers=headers)

        if response.status_code == 401:
            flash('Your session has expired. Please login again.', 'warning')
            return redirect(url_for('login'))

        response.raise_for_status()
        customer = response.json()
        return render_template('customer_detail.html', customer=customer)

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            return render_template('customer_detail.html', error="Customer not found")
        return render_template('customer_detail.html', error=f"Error: {e}")
    except Exception as e:
        return render_template('customer_detail.html', error="An error occurred")


@app.route("/products")
@login_required
def products():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", PAGE_SIZE))

    headers = {}
    if 'token' in session:
        headers['Authorization'] = f'Bearer {session["token"]}'

    try:
        response = requests.get(f"{API_URL}/product", headers=headers)
        response.raise_for_status()
        products = response.json()
    except Exception as e:
        print(f"Error fetching products: {e}")
        products = []

    total_products = len(products)
    total_pages = math.ceil(total_products / page_size) if total_products > 0 else 1

    if page < 1:
        page = 1
    elif page > total_pages and total_pages > 0:
        page = total_pages

    start = (page - 1) * page_size
    end = start + page_size
    paginated_products = products[start:end]

    return render_template(
        "products.html",
        products=paginated_products,
        page=page,
        total_pages=total_pages,
        total_products=total_products,
        page_size=page_size,
        min=min
    )


@app.route("/add-product", methods=['GET', 'POST'])
@login_required
def add_product():
    headers = {}
    if 'token' in session:
        headers['Authorization'] = f'Bearer {session["token"]}'

    if request.method == 'GET':
        return render_template("add_product.html")

    elif request.method == 'POST':
        product_data = {
            "name": request.form.get('name'),
            "type": request.form.get('type'),
            "description": request.form.get('description'),
            "targetAudience": request.form.get('targetAudience'),
            "minAge": int(request.form.get('minAge')),
            "maxAge": int(request.form.get('maxAge')),
            "premiumType": request.form.get('premiumType'),
            "premiumAmount": float(request.form.get('premiumAmount')),
            "coverageLimits": float(request.form.get('coverageLimits')),
        }
        try:
            response = requests.post(f"{API_URL}/product", json=product_data, headers=headers)

            if response.status_code == 401:
                flash('Your session has expired. Please login again.', 'warning')
                return redirect(url_for('login'))

            if response.status_code in [200, 201]:
                flash('Product added successfully!', 'success')
                return redirect(url_for('products'))
            else:
                flash(f'Error: Failed to add product', 'danger')

        except Exception as e:
            print(f"Error adding product: {e}")
            flash(f'Error adding product: {str(e)}', 'danger')
            return redirect(url_for('products'))


@app.route("/product/<product_id>")
@login_required
def product_detail(product_id):
    try:
        response = requests.get(f"{API_URL}/product/{product_id}")
        response.raise_for_status()
        product = response.json()
        return render_template("product_detail.html", product=product)
    except Exception as e:
        print(f"Error fetching product: {e}")
        return render_template("product_detail.html", error="Product not found")


@app.route("/product/<product_id>/edit", methods=['GET', 'POST'])
@login_required
def product_edit(product_id):
    headers = {}
    if 'token' in session:
        headers['Authorization'] = f'Bearer {session["token"]}'

    if request.method == 'POST':
        product_data = {
            "name": request.form.get('name'),
            "type": request.form.get('type'),
            "description": request.form.get('description'),
            "targetAudience": request.form.get('targetAudience'),
            "minAge": int(request.form.get('minAge')),
            "maxAge": int(request.form.get('maxAge')),
            "premiumType": request.form.get('premiumType'),
            "premiumAmount": float(request.form.get('premiumAmount')),
            "coverageLimits": float(request.form.get('coverageLimits')),
            "isActive": request.form.get('isActive') == 'on'
        }

        try:
            response = requests.put(
                f"{API_URL}/product/{product_id}",
                json=product_data,
                headers=headers
            )

            if response.status_code == 401:
                flash('Your session has expired. Please login again.', 'warning')
                return redirect(url_for('login'))

            if response.status_code in [200, 201, 204]:
                flash('Product updated successfully!', 'success')
                return redirect(url_for('product_detail', product_id=product_id))
            else:
                flash(f'Error: Failed to update product', 'danger')

        except Exception as e:
            print(f"Error updating product: {e}")
            flash(f'Error updating product: {str(e)}', 'danger')

    try:
        response = requests.get(f"{API_URL}/product/{product_id}", headers=headers)

        if response.status_code == 401:
            flash('Your session has expired. Please login again.', 'warning')
            return redirect(url_for('login'))

        response.raise_for_status()
        product = response.json()
        return render_template('product_edit.html', product=product)

    except Exception as e:
        print(f"Error fetching product: {e}")
        flash('Product not found', 'danger')
        return redirect(url_for('products'))


@app.route("/product/<product_id>/delete", methods=['POST'])
@login_required
def product_delete(product_id):
    headers = {}
    if 'token' in session:
        headers['Authorization'] = f'Bearer {session["token"]}'

    try:
        response = requests.delete(f"{API_URL}/product/{product_id}", headers=headers)

        if response.status_code == 401:
            flash('Your session has expired. Please login again.', 'warning')
            return redirect(url_for('login'))

        if response.status_code in [200, 201, 204]:
            flash('Product deleted successfully!', 'success')
        else:
            flash('Failed to delete product', 'danger')

    except Exception as e:
        print(f"Error deleting product: {e}")
        flash(f'Error deleting product: {str(e)}', 'danger')

    return redirect(url_for('products'))


@app.route("/policies")
@login_required
def policies():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", PAGE_SIZE))

    headers = {}
    if 'token' in session:
        headers['Authorization'] = f'Bearer {session["token"]}'

    try:
        response = requests.get(f"{API_URL}/policy", headers=headers)

        if response.status_code == 401:
            flash('Your session has expired. Please login again.', 'warning')
            return redirect(url_for('login'))

        response.raise_for_status()
        policies = response.json()

    except Exception as e:
        print(f"Error fetching policies: {e}")
        policies = []
        flash(f'Error fetching policies: {str(e)}', 'danger')

    total_policies = len(policies)
    total_pages = math.ceil(total_policies / page_size) if total_policies > 0 else 1

    if page < 1:
        page = 1
    elif page > total_pages and total_pages > 0:
        page = total_pages

    start = (page - 1) * page_size
    end = start + page_size
    paginated_policies = policies[start:end]

    return render_template(
        "policies.html",
        policies=paginated_policies,
        page=page,
        total_pages=total_pages,
        total_policies=total_policies,
        page_size=page_size,
        min=min
    )


@app.route("/policy/<policy_id>")
@login_required
def policy_detail(policy_id):
    headers = {}
    if 'token' in session:
        headers['Authorization'] = f'Bearer {session["token"]}'

    try:
        response = requests.get(f"{API_URL}/policy/{policy_id}", headers=headers)

        if response.status_code == 401:
            flash('Your session has expired. Please login again.', 'warning')
            return redirect(url_for('login'))

        response.raise_for_status()
        policy = response.json()
        return render_template('policy_detail.html', policy=policy)

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            return render_template('policy_detail.html', error="Policy not found")
        return render_template('policy_detail.html', error=f"Error: {e}")
    except Exception as e:
        return render_template('policy_detail.html', error="An error occurred")


@app.route("/auth/login", methods=['GET', 'POST'])
def login():
    if 'user' in session:
        flash('You are already logged in!', 'info')
        return redirect(url_for('index'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        if not email or not password:
            flash('Please provide both email and password', 'danger')
            return render_template('login.html')

        try:
            login_data = {"email": email, "password": password}
            response = requests.post(f"{API_URL}/auth/login", json=login_data)

            if response.status_code == 200:
                auth_data = response.json()
                session['token'] = auth_data.get('accessToken')
                session['user'] = {
                    'email': auth_data.get('email', email),
                    'userId': auth_data.get('userId'),
                    'customerId': auth_data.get('customerId'),
                    'roles': auth_data.get('roles', [])
                }
                session['refresh_token'] = auth_data.get('refreshToken')

                flash(f'Welcome back, {email}!', 'success')

                # Redirect to the page user was trying to access
                next_page = request.args.get('next', url_for('index'))
                return redirect(next_page)
            else:
                flash('Invalid email or password', 'danger')

        except Exception as e:
            flash(f'An error occurred: {str(e)}', 'danger')

    return render_template('login.html')


@app.route("/auth/logout")
def logout():
    session.clear()
    flash('You have been logged out successfully', 'info')
    return redirect(url_for('login'))


@app.route("/profile")
@login_required
def profile():
    return render_template('profile.html', user=session.get('user'))


# Make user available to all templates
@app.context_processor
def inject_user():
    return dict(user=session.get('user'))


if __name__ == "__main__":
    print(f"Starting Flask app...")
    print(f"API URL: {API_URL}")
    print(f"Login page: http://127.0.0.1:5000/auth/login")
    app.run(debug=True)
