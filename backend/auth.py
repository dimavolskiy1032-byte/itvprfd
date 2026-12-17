from flask import Blueprint, jsonify, request
from flask_bcrypt import Bcrypt
from sqlalchemy.exc import IntegrityError

from models import User, db

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
bcrypt = Bcrypt()


def fields():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return "", "", ""

    def string(key):
        return data[key] if isinstance(data.get(key), str) else ""

    return string("username").strip(), string("email").strip().lower(), string("password")


def usable(password):
    return 6 <= len(password) and len(password.encode()) <= 72 and "\0" not in password


@auth_bp.post("/register")
def register():
    name, email, password = fields()
    if not name or len(name) > 80 or not email or len(email) > 120 or not usable(password):
        return jsonify(error="invalid registration data"), 400
    user = User(username=name, email=email, password_hash=bcrypt.generate_password_hash(password).decode())
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="username or email already exists"), 409
    return jsonify(id=user.id, username=user.username), 201


@auth_bp.post("/login")
def login():
    _, email, password = fields()
    user = User.query.filter_by(email=email).first()
    if not user or not usable(password) or not bcrypt.check_password_hash(user.password_hash, password):
        return jsonify(error="invalid credentials"), 401
    return jsonify(message="login successful", user_id=user.id)
