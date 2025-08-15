# auth-service/app.py
from flask import Flask, jsonify, request
from flask_bcrypt import Bcrypt
from database import SessionLocal, User, create_db_tables
import jwt
import datetime
import os

app = Flask(__name__)
bcrypt = Bcrypt(app)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "a-very-secret-key")

# Create database tables on startup
with app.app_context():
    create_db_tables()


@app.route("/")
def home():
    return "Hello from Auth Service!"


@app.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    if not data or "email" not in data or "password" not in data:
        return jsonify({"message": "Missing email or password"}), 400

    db = SessionLocal()
    try:
        # Check if user already exists
        existing_user = db.query(User).filter_by(email=data["email"]).first()
        if existing_user:
            return jsonify({"message": "User already exists"}), 409

        # Hash the password and create a new user
        hashed_password = bcrypt.generate_password_hash(data["password"]).decode(
            "utf-8"
        )
        new_user = User(email=data["email"], password_hash=hashed_password)
        db.add(new_user)
        db.commit()
        return jsonify({"message": "User created successfully"}), 201
    finally:
        db.close()


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    if not data or "email" not in data or "password" not in data:
        return jsonify({"message": "Missing email or password"}), 400
    db = SessionLocal()

    try:
        user = db.query(User).filter_by(email=data["email"]).first()
        if not user or not bcrypt.check_password_hash(
            user.password_hash, data["password"]
        ):
            return jsonify({"message": "Invalid credentials"}), 401
        token = jwt.encode(
            {
                "user_id": user.id,
                "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24),
            },
            app.config["SECRET_KEY"],
            algorithm="HS256",
        )
        return jsonify({"token": token}), 200

    finally:
        db.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)
