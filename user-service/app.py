from flask import Flask, jsonify, request
from sqlalchemy.exc import SQLAlchemyError
from database import SessionLocal, User, create_db_table
import os

app = Flask(__name__)

with app.app_context():
    create_db_table()

@app.errorhandler(SQLAlchemyError)
def handle_db_error(e):
    print(f"Database error occurred: {e}")
    return jsonify({'error':"A database error occurred","details": str(e)}), 500

@app.route("/")
def home():
    return "Hello from User Service!"


@app.route("/users", methods=['GET'])
def get_users():

    db = SessionLocal()
    try:
        users = db.query(User).all()
        users_data = [{
            "id": user.id, 
            "name": user.name, 
            "email": user.email
            } 
            for user in users]
        
        return jsonify(users_data)
    finally:
        db.close()


@app.route("/users/<int:user_id>", methods=['GET'])
def get_user(user_id):

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user is None:
            return jsonify({"message": "User not found"}), 404
        return jsonify({
            "id": user.id,
            "name": user.name,
            "email": user.email
        })
    finally:
        db.close()

@app.route("/users", methods=['POST'])
def create_user():
    data = request.get_json()
    if not data or not all(key in data for key in ['name', 'email']):
        return jsonify({"error": "MIssing 'name' or 'email'"}), 400
    
    db = SessionLocal()
    try:
        existing_user = db.query(User).filter(User.email == data['email']).first()
        if existing_user:
            return jsonify({"error": "User with this email already exists"}), 409
        
        new_user = User(name=data['name'], email=data['email'])
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return jsonify({
            "id": new_user.id,
            "name": new_user.name,
            "email": new_user.email
            })
    except SQLAlchemyError as e:
        db.rollback()
        raise
    finally:
        db.close()

@app.route('/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    data =  request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    db =  SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user is None:
            return jsonify({"message":"User not found"}), 404
        if 'name' in data:
            user.name = data['name']
        if 'email' in data:
            if data['email'] != user.email:
                existing_user = db.query(User).filter(User.email == data['email']).first()
                if existing_user and existing_user.id != user_id:
                    return jsonify({"error":"Email already in use by another user"}), 409
            user.email = data['email']
        db.commit()
        db.refresh(user)
        return jsonify({
            "id": user.id, 
            "name": user.name, 
            "email": user.email
            })
    except SQLAlchemyError as e:
        db.rollback()
        raise
    finally:
        db.close()

@app.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user is None:
            return jsonify({"message": "User not found"}), 404
        
        db.delete(user)
        db.commit()
        return jsonify({"message":"User deleted successfully"}), 204
    except SQLAlchemyError as e:
        db.rollback()
        raise
    finally:
        db.close()



if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
