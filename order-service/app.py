# order-service/app.py
from flask import Flask, jsonify, request
from sqlalchemy.exc import SQLAlchemyError
from database import SessionLocal, Order, create_db_tables
import requests
import os

app = Flask(__name__)

# --- Database Setup (Modular approach) ---
with app.app_context():
    create_db_tables()

@app.errorhandler(SQLAlchemyError)
def handle_db_error(e):
    print(f"Database error occurred: {e}")
    return jsonify({"error": "A database error occurred.", "details": str(e)}), 500

# --- Inter-Service Communication ---
# The hostname 'product-service' comes from the docker-compose.yml service name
PRODUCT_SERVICE_URL = "http://product-service:5002"

@app.route('/')
def home():
    return "Hello from Order Service!"

# GET all orders
@app.route('/orders', methods=['GET'])
def get_orders():
    db = SessionLocal()
    try:
        orders = db.query(Order).all()
        orders_data = [{"id": o.id, "product_id": o.product_id, "quantity": o.quantity, "total_price": o.total_price, "created_at": o.created_at} for o in orders]
        return jsonify(orders_data)
    finally:
        db.close()

# POST (create) a new order
@app.route('/orders', methods=['POST'])
def create_order():
    data = request.get_json()
    if not data or not all(key in data for key in ['product_id', 'quantity']):
        return jsonify({"error": "Missing required fields: 'product_id', 'quantity'"}), 400

    product_id = data['product_id']
    quantity = data['quantity']

    # Step 1: Communicate with the product service to check stock and get price
    try:
        product_url = f"{PRODUCT_SERVICE_URL}/products/{product_id}"
        response = requests.get(product_url)
        response.raise_for_status()
        product_data = response.json()

        current_stock = product_data.get('stock', 0)
        if current_stock < quantity:
            return jsonify({"error": "Not enough stock for this product"}), 400

        # Step 2: Calculate total price and new stock level
        total_price = product_data['price'] * quantity
        new_stock = current_stock - quantity

        # Step 3 (NEW): Update the stock in the product service
        update_stock_data = {'stock': new_stock}
        update_response = requests.put(product_url, json=update_stock_data)
        update_response.raise_for_status() # Raise error if product service fails to update

        # Step 4: Create the order in our local database
        db = SessionLocal()
        try:
            new_order = Order(
                product_id=product_id,
                quantity=quantity,
                total_price=total_price
            )
            db.add(new_order)
            db.commit()
            db.refresh(new_order)

            return jsonify({
                "id": new_order.id,
                "product_id": new_order.product_id,
                "quantity": new_order.quantity,
                "total_price": new_order.total_price
            }), 201
        except SQLAlchemyError as e:
            db.rollback()
            return jsonify({"error": "Failed to create order", "details": str(e)}), 500
        finally:
            db.close()

    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Service communication error: {e}"}), 503
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5004) 