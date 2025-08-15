from flask import Flask, jsonify, request, abort, Response
from flasgger import Swagger
from functools import wraps
from flask_cors import CORS
import requests
import redis
import json
import jwt
import os

app = Flask(__name__)
CORS(app)

# --- Swagger Configuration ---
# We will use this configuration to ensure that the Flasgger
# documentation is correctly generated and includes all the necessary information.
app.config['SWAGGER'] = {
    'title': 'API Gateway',
    'uiversion': 3,
    'doc_dir': './'
}
Swagger(app, template={
  "swagger": "2.0",
  "info": {
    "title": "A Swagger API",
    "description": "API documentation for the microservices project.",
    "version": "0.0.1"
  },
  "schemes": [
    "http"
  ],
  "tags": [
    {"name": "Authentication", "description": "User registration and login"},
    {"name": "Users", "description": "User management"},
    {"name": "Products", "description": "Product catalog and management"},
    {"name": "Orders", "description": "Order creation and management"}
  ]
})


CACHE = redis.Redis(host="redis", port=6379)

# Base URLs for each of our microservices.
USER_SERVICE_URL = "http://user-service:5001"
PRODUCT_SERVICE_URL = "http://product-service:5002"
AUTH_SERVICE_URL = "http://auth-service:5003"
ORDER_SERVICE_URL = "http://order-service:5004"


# --- Security Decorator ---
def jwt_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = None

        if "Authorization" in request.headers:
            token_parts = request.headers["Authorization"].split()
            if len(token_parts) == 2 and token_parts[0].lower() == "bearer":
                token = token_parts[1]

        if not token:
            return jsonify({"message": "Token is missing"}), 401

        try:
            data = jwt.decode(token, app.config["SECRET_KEY"], algorithms=["HS256"])
            request.user_id = data["user_id"]
        except jwt.ExpiredSignatureError:
            return jsonify({"message": "Token has expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"message": "Token is invalid"}), 401

        return f(*args, **kwargs)

    return decorated_function


def forward_request(base_url, method, path, data=None):
    try:
        url = f"{base_url}{path}"
        cache_key = f"{method}:{url}"

        if method == "GET":
            cached_response = CACHE.get(cache_key)
            if cached_response:
                print("Cache hit!")
                return Response(cached_response, mimetype="application/json")

        response = requests.request(method, url, json=data)

        response.raise_for_status()

        if method == "GET" and response.status_code == 200:
            print("Cache miss. Caching response.")
            CACHE.setex(cache_key, 60, response.content)
        return Response(
            response.content, response.status_code, response.headers.items()
        )
    except requests.exceptions.RequestException as e:
        print(f"Error communicating with microservice at {base_url}: {e}")
        return jsonify({"error": "Service unavailable", "details": str(e)}), 503
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/")
def home():
    """
    API Gateway Homepage
    ---
    responses:
      200:
        description: A welcome message from the API Gateway.
    """
    return "Hello from API Gateway!"


# --- Unprotected Routes (Login & Registration) ---
@app.route("/api/register", methods=["POST"])
def register():
    """
    Registers a new user through the Auth Service.
    ---
    tags:
      - Authentication
    parameters:
      - name: body
        in: body
        schema:
          type: object
          required:
            - email
            - password
          properties:
            email:
              type: string
              description: The user's email address.
            password:
              type: string
              description: The user's password.
    responses:
      201:
        description: User created successfully.
        schema:
          type: object
          properties:
            message:
              type: string
      400:
        description: Missing email or password.
      409:
        description: User already exists.
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400
    return forward_request(AUTH_SERVICE_URL, "POST", "/register", data)


@app.route("/api/login", methods=["POST"])
def login():
    """
    Authenticates a user and returns a JWT token.
    ---
    tags:
      - Authentication
    parameters:
      - name: body
        in: body
        schema:
          type: object
          required:
            - email
            - password
          properties:
            email:
              type: string
              description: The user's email address.
            password:
              type: string
              description: The user's password.
    responses:
      200:
        description: Login successful, returns JWT token.
        schema:
          type: object
          properties:
            token:
              type: string
              description: The JWT token for authenticated requests.
      400:
        description: Missing email or password.
      401:
        description: Invalid credentials.
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400
    return forward_request(AUTH_SERVICE_URL, "POST", "/login", data)


@app.route("/api/users", methods=["GET", "POST"])
@jwt_required
def handle_users():
    """
    Handles user-related operations (requires authentication).
    ---
    tags:
      - Users
    security:
      - Bearer: []
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Bearer <JWT_TOKEN>"
      - name: body
        in: body
        schema:
          type: object
          required:
            - email
          properties:
            email:
              type: string
              description: The user's email address.
            name:
              type: string
              description: The user's name.
    responses:
      200:
        description: Returns a list of users.
        schema:
          type: array
          items:
            type: object
            properties:
              id:
                type: integer
              name:
                type: string
              email:
                type: string
      201:
        description: User created successfully.
        schema:
          type: object
          properties:
            id:
              type: integer
            name:
              type: string
            email:
              type: string
      401:
        description: Authentication failed.
      503:
        description: User service is unavailable.
    """
    path = "/users"

    if request.method == "GET":
        return forward_request(USER_SERVICE_URL, "GET", path)

    if request.method == "POST":
        data = request.get_json()
        if not data:
            return jsonify({"error": "Request body must be JSON"}), 400

        return forward_request(USER_SERVICE_URL, "POST", path, data)


@app.route("/api/users/<int:user_id>", methods=["GET", "PUT", "DELETE"])
@jwt_required
def handle_user_by_id(user_id):
    """
    Handles single user operations (requires authentication).
    ---
    tags:
      - Users
    security:
      - Bearer: []
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Bearer <JWT_TOKEN>"
      - name: user_id
        in: path
        type: integer
        required: true
        description: The ID of the user.
      - name: body
        in: body
        schema:
          type: object
          properties:
            name:
              type: string
            email:
              type: string
    responses:
      200:
        description: User updated successfully.
        schema:
          type: object
          properties:
            id:
              type: integer
            name:
              type: string
            email:
              type: string
      204:
        description: User deleted successfully.
      401:
        description: Authentication failed.
      404:
        description: User not found.
      503:
        description: User service is unavailable.
    """
    path = f"/users/{user_id}"

    if request.method == "GET":
        return forward_request(USER_SERVICE_URL, "GET", path)

    if request.method == "PUT":
        data = request.get_json()
        if not data:
            return jsonify({"error": "Request body must be JSON"}), 400
        return forward_request(USER_SERVICE_URL, "PUT", path, data)

    if request.method == "DELETE":
        return forward_request(USER_SERVICE_URL, "DELETE", path)


# --- Routes for Product Service ---


@app.route("/api/products", methods=["GET", "POST"])
@jwt_required
def handle_products():
    """
    Handles product-related operations (requires authentication).
    ---
    tags:
      - Products
    security:
      - Bearer: []
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Bearer <JWT_TOKEN>"
      - name: body
        in: body
        schema:
          type: object
          required:
            - name
            - price
            - stock
          properties:
            name:
              type: string
              description: The product's name.
            description:
              type: string
              description: A description of the product.
            price:
              type: number
              description: The product's price.
            stock:
              type: integer
              description: The number of products in stock.
    responses:
      200:
        description: Returns a list of products.
        schema:
          type: array
          items:
            type: object
            properties:
              id:
                type: integer
              name:
                type: string
              description:
                type: string
              price:
                type: number
              stock:
                type: integer
      201:
        description: Product created successfully.
        schema:
          type: object
          properties:
            id:
              type: integer
            name:
              type: string
            description:
              type: string
            price:
              type: number
            stock:
              type: integer
      401:
        description: Authentication failed.
      503:
        description: Product service is unavailable.
    """
    path = "/products"
    if request.method == "GET":
        return forward_request(PRODUCT_SERVICE_URL, "GET", path)

    if request.method == "POST":
        data = request.get_json()
        if not data:
            return jsonify({"error": "Request body must be JSON"}), 400
        return forward_request(PRODUCT_SERVICE_URL, "POST", path, data)


@app.route("/api/products/<int:product_id>", methods=["GET", "PUT", "DELETE"])
@jwt_required
def handle_products_by_id(product_id):
    """
    Handles single product operations (requires authentication).
    ---
    tags:
      - Products
    security:
      - Bearer: []
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Bearer <JWT_TOKEN>"
      - name: product_id
        in: path
        type: integer
        required: true
        description: The ID of the product.
      - name: body
        in: body
        schema:
          type: object
          properties:
            name:
              type: string
            description:
              type: string
            price:
              type: number
            stock:
              type: integer
    responses:
      200:
        description: Product updated successfully.
        schema:
          type: object
          properties:
            id:
              type: integer
            name:
              type: string
            description:
              type: string
            price:
              type: number
            stock:
              type: integer
      204:
        description: Product deleted successfully.
      401:
        description: Authentication failed.
      404:
        description: Product not found.
      503:
        description: Product service is unavailable.
    """
    path = f"/products/{product_id}"

    if request.method == "GET":
        return forward_request(PRODUCT_SERVICE_URL, "GET", path)

    if request.method == "PUT":
        data = request.get_json()
        if not data:
            return jsonify({"error": "Request body must be JSON"}), 400
        return forward_request(PRODUCT_SERVICE_URL, "PUT", path, data)

    if request.method == "DELETE":
        return forward_request(PRODUCT_SERVICE_URL, "DELETE", path)


@app.route("/api/orders", methods=["GET", "POST"])
@jwt_required
def handle_orders():
    """
    Handles order-related operations (requires authentication).
    ---
    tags:
      - Orders
    security:
      - Bearer: []
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Bearer <JWT_TOKEN>"
      - name: body
        in: body
        schema:
          type: object
          required:
            - product_id
            - quantity
          properties:
            product_id:
              type: integer
              description: The ID of the product being ordered.
            quantity:
              type: integer
              description: The quantity of the product.
    responses:
      200:
        description: Returns a list of orders.
        schema:
          type: array
          items:
            type: object
            properties:
              id:
                type: integer
              product_id:
                type: integer
              quantity:
                type: integer
              total_price:
                type: number
              created_at:
                type: string
      201:
        description: Order created successfully.
        schema:
          type: object
          properties:
            id:
              type: integer
            product_id:
              type: integer
            quantity:
              type: integer
            total_price:
              type: number
      400:
        description: Not enough stock for this product.
      401:
        description: Authentication failed.
      503:
        description: Order or Product service is unavailable.
    """
    path = "/orders"
    if request.method == "GET":
        return forward_request(ORDER_SERVICE_URL, "GET", path)

    if request.method == "POST":
        data = request.get_json()
        if not data:
            return jsonify({"error": "Request body must be JSON"}), 400
        return forward_request(ORDER_SERVICE_URL, "POST", path, data)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)