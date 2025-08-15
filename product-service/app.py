# product-service/app.py - Refactored for modularity
from flask import Flask, jsonify, request
from sqlalchemy.exc import SQLAlchemyError
from database import SessionLocal, Product, create_db_tables  # Import from our new file
import os

app = Flask(__name__)

# Ensure database tables are created when the app starts
with app.app_context():
    create_db_tables()


@app.errorhandler(SQLAlchemyError)
def handle_db_error(e):
    print(f"Database error occurred: {e}")
    return jsonify({"error": "A database error occurred.", "details": str(e)}), 500


# --- API Endpoints ---


@app.route("/")
def home():
    return "Hello from Product Service!"


# GET all products
@app.route("/products", methods=["GET"])
def get_products():
    db = SessionLocal()
    try:
        products = db.query(Product).all()
        products_data = [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "price": p.price,
                "stock": p.stock,
            }
            for p in products
        ]
        return jsonify(products_data)
    finally:
        db.close()


# GET a single product by ID
@app.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    db = SessionLocal()
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        if product is None:
            return jsonify({"message": "Product not found"}), 404
        return jsonify(
            {
                "id": product.id,
                "name": product.name,
                "description": product.description,
                "price": product.price,
                "stock": product.stock,
            }
        )
    finally:
        db.close()


# POST a new product
@app.route("/products", methods=["POST"])
def create_product():
    data = request.get_json()
    if not data or not all(key in data for key in ["name", "price", "stock"]):
        return jsonify(
            {"error": "Missing required fields: 'name', 'price', 'stock'"}
        ), 400

    db = SessionLocal()
    try:
        new_product = Product(
            name=data["name"],
            description=data.get("description", ""),
            price=data["price"],
            stock=data["stock"],
        )
        db.add(new_product)
        db.commit()
        db.refresh(new_product)
        return jsonify(
            {
                "id": new_product.id,
                "name": new_product.name,
                "description": new_product.description,
                "price": new_product.price,
                "stock": new_product.stock,
            }
        ), 201
    except SQLAlchemyError as e:
        db.rollback()
        return jsonify({"error": "Failed to create product", "details": str(e)}), 500
    finally:
        db.close()


# PUT (Update) a product by ID
@app.route("/products/<int:product_id>", methods=["PUT"])
def update_product(product_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    db = SessionLocal()
    try:
        product = db.query(Product).filter(Product.id == product_id).first()

        if product is None:
            return jsonify({"message": "Product not found"}), 404

        # Update fields if they exist in the incoming JSON
        if "name" in data:
            product.name = data["name"]
        if "description" in data:
            product.description = data["description"]
        if "price" in data:
            product.price = data["price"]
        if "stock" in data:
            product.stock = data["stock"]

        db.commit()
        db.refresh(product)

        return jsonify(
            {
                "id": product.id,
                "name": product.name,
                "description": product.description,
                "price": product.price,
                "stock": product.stock,
            }
        )

    except SQLAlchemyError as e:
        db.rollback()
        return jsonify({"error": "Failed to update product", "details": str(e)}), 500
    finally:
        db.close()


# DELETE a product by ID
@app.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    db = SessionLocal()
    try:
        product = db.query(Product).filter(Product.id == product_id).first()

        if product is None:
            return jsonify({"message": "Product not found"}), 404

        db.delete(product)
        db.commit()

        return jsonify({"message": "Product deleted successfully"}), 200

    except SQLAlchemyError as e:
        db.rollback()
        return jsonify({"error": "Failed to delete product", "details": str(e)}), 500
    finally:
        db.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
