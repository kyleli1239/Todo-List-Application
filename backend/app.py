import os
import sqlite3
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import HTTPException

STATUSES = ('Not Started', 'In Progress', 'Completed', 'Blocked')
PRIORITIES = ('Low', 'Medium', 'High', 'Critical')
CATEGORIES = ('University', 'Personal', 'Learning', 'Work', 'Other')
DEFAULT_CATEGORY = 'Other'

MAX_TASK_NAME_LENGTH = 30
MAX_CATEGORY_NAME_LENGTH = 30
MAX_CUSTOM_CATEGORIES = 8

app = Flask(__name__)
CORS(app)

DB_PATH = os.path.join(os.path.dirname(__file__), "instance", "app.db")
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{DB_PATH}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(MAX_CATEGORY_NAME_LENGTH), unique=True, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "is_default": self.name in CATEGORIES,
        }


class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(MAX_TASK_NAME_LENGTH), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default='Not Started')
    priority = db.Column(db.String(20), nullable=False, default='Medium')
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=True)
    category = db.relationship('Category')

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "category_id": self.category_id,
            "category": self.category.name if self.category else None,
        }


def seed_categories():
    # Populates the category table in the database with the default categories
    existing = {category.name for category in Category.query.all()}
    for name in CATEGORIES:
        if name not in existing:
            db.session.add(Category(name=name))
    db.session.commit()


def init_db():
    # Ensure instance directory exists and create tables within the app context
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with app.app_context():
        db.create_all()
        seed_categories()
        columns = {column['name'] for column in db.inspect(db.engine).get_columns('item')}

        if 'status' not in columns:
            with db.engine.begin() as connection:
                connection.execute(db.text(
                    "ALTER TABLE item ADD COLUMN status VARCHAR(20) "
                    "NOT NULL DEFAULT 'Not Started'"
                ))

        if 'priority' not in columns:
            with db.engine.begin() as connection:
                connection.execute(db.text(
                    "ALTER TABLE item ADD COLUMN priority VARCHAR(20) "
                    "NOT NULL DEFAULT 'Medium'"
                ))

        if 'category_id' not in columns:
            with db.engine.begin() as connection:
                connection.execute(db.text(
                    "ALTER TABLE item ADD COLUMN category_id INTEGER "
                    "REFERENCES category(id)"
                ))
                if 'category' in columns:
                    connection.execute(db.text(
                        "UPDATE item SET category_id = "
                        "(SELECT id FROM category WHERE category.name = item.category)"
                    ))
                connection.execute(
                    db.text(
                        "UPDATE item SET category_id = "
                        "(SELECT id FROM category WHERE name = :default) "
                        "WHERE category_id IS NULL"
                    ),
                    {"default": DEFAULT_CATEGORY},
                )
                # DROP column is only supported by SQLite 3.35 or newer
                if 'category' in columns and sqlite3.sqlite_version_info >= (3, 35, 0):
                    connection.execute(db.text("ALTER TABLE item DROP COLUMN category"))


init_db()

def get_json_object():
    # Error returned if body is not a valid JSON object
    if not request.is_json:
        return None, (jsonify({"error": "Request body must be valid JSON."}), 400)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify({"error": "Request body must be a JSON object."}), 400)

    return data, None


def validate_text(value, field, maximum, required=False, allow_none=False):
    # Ensures the input is valid 
    if value is None and allow_none:
        return None
    if not isinstance(value, str):
        return f"{field} must be text."
    value = value.strip()
    if required and not value:
        return f"{field} is required."
    if not value and not required:
        return None
    if len(value) > maximum:
        return f"{field} must be {maximum} characters or fewer."
    return None


def validate_category_id(value):
    # Checks the category ID to see if it's valid (must be boolean)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None
    return Category.query.get(value) # If valid, query the database for matching value


@app.errorhandler(HTTPException)
def handle_http_error(error):
    # Handles HTTP errors
    return jsonify({"error": error.description}), error.code


@app.errorhandler(SQLAlchemyError)
def handle_database_error(error):
    # Handles database errors and rolls back the session  if error occurs
    db.session.rollback()
    app.logger.exception("Database operation failed")
    return jsonify({"error": "A database error occurred. Please try again."}), 500


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    # Catches any unexpected errors 
    db.session.rollback()
    app.logger.exception("Unexpected application error")
    return jsonify({"error": "An unexpected error occurred. Please try again."}), 500


@app.route('/api/categories', methods=['GET'])
def list_categories():
    categories = Category.query.order_by(Category.id).all()
    return jsonify([category.to_dict() for category in categories])


@app.route('/api/categories', methods=['POST'])
def create_category():
    data, error_response = get_json_object()
    if error_response:
        return error_response

    # Rejects whitespace only names
    raw_name = data.get('name')
    if not isinstance(raw_name, str) or not raw_name.strip():
        return jsonify({"error": "Category name is required."}), 400

    # Rejects long category names
    name = raw_name.strip()
    if len(name) > MAX_CATEGORY_NAME_LENGTH:
        return jsonify({
            "error": f"Category name must be {MAX_CATEGORY_NAME_LENGTH} characters or fewer."
        }), 400

    # Rejects names that match a default category
    if name.casefold() in {default.casefold() for default in CATEGORIES}:
        return jsonify({"error": "That name is reserved for a default category."}), 409

    # Rejects names that are duplicates
    duplicate = Category.query.filter(
        func.lower(Category.name) == name.lower()
    ).first()
    if duplicate:
        return jsonify({"error": "A category with that name already exists."}), 409

    # Rejects category if the max limit has been reached
    custom_count = Category.query.filter(~Category.name.in_(CATEGORIES)).count()
    if custom_count >= MAX_CUSTOM_CATEGORIES:
        return jsonify({
            "error": f"You can create a maximum of {MAX_CUSTOM_CATEGORIES} custom categories."
        }), 409

    # Adds the category to the database (if database error occurs, session rollbacks)
    category = Category(name=name)
    db.session.add(category)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "A category with that name already exists."}), 409

    return jsonify(category.to_dict()), 201


@app.route('/api/categories/<int:category_id>', methods=['DELETE'])
def delete_category(category_id):
    category = Category.query.get_or_404(category_id)

    if category.name in CATEGORIES:
        return jsonify({'error': 'Default categories cannot be deleted.'}), 403

    default_category = Category.query.filter_by(name=DEFAULT_CATEGORY).first()
    Item.query.filter_by(category_id=category.id).update(
        {'category_id': default_category.id},
        synchronize_session=False
    )
    db.session.delete(category)
    db.session.commit()
    return '', 204


@app.route('/api/items', methods=['GET'])
def list_items():
    items = Item.query.all()
    return jsonify([item.to_dict() for item in items])


@app.route('/api/items', methods=['POST'])
def create_item():
    # Reject malformed JSON objects
    data, error_response = get_json_object()
    if error_response:
        return error_response

    # Validates the task name
    name = data.get('name')
    name_error = validate_text(name, 'Task name', MAX_TASK_NAME_LENGTH, required=True)
    if name_error:
        return jsonify({"error": name_error}), 400

    # Checks that status is among the allowed values
    status = data.get('status', 'Not Started')
    if not isinstance(status, str) or status not in STATUSES:
        return jsonify({'error': f"Status must be one of: {', '.join(STATUSES)}."}), 400

    # Checks that priority is among the allowed values
    priority = data.get('priority', 'Medium')
    if not isinstance(priority, str) or priority not in PRIORITIES:
        return jsonify({'error': f"Priority must be one of: {', '.join(PRIORITIES)}."}), 400

    # Use the default category if no category is provided. If provided query the database
    category_id = data.get('category_id')
    if category_id is None:
        category = Category.query.filter_by(name=DEFAULT_CATEGORY).first()
    # If category doesn't exist in the database, return error 
    else:
        category = validate_category_id(category_id)
        if category is None:
            return jsonify({"error": "The selected category does not exist."}), 400

    item = Item(
        name=name.strip(),
        status=status,
        priority=priority,
        category_id=category.id,
    )
    db.session.add(item)
    db.session.commit()
    return jsonify(item.to_dict()), 201


@app.route('/api/items/<int:item_id>', methods=['GET'])
def get_item(item_id):
    item = Item.query.get_or_404(item_id)
    return jsonify(item.to_dict())


@app.route('/api/items/<int:item_id>', methods=['PUT'])
def update_item(item_id):
    item = Item.query.get_or_404(item_id)
    data, error_response = get_json_object()
    if error_response:
        return error_response

    # Rejects name if empty or max length has been reached
    if 'name' in data:
        name_error = validate_text(
            data['name'], 'Task name', MAX_TASK_NAME_LENGTH, required=True
        )
        if name_error:
            return jsonify({"error": name_error}), 400
        item.name = data['name'].strip()

    # Status must be one of the allowed values
    if 'status' in data:
        if not isinstance(data['status'], str) or data['status'] not in STATUSES:
            return jsonify({'error': f"Status must be one of: {', '.join(STATUSES)}."}), 400
        item.status = data['status']

    # Priority must be one of the allowed values
    if 'priority' in data:
        if not isinstance(data['priority'], str) or data['priority'] not in PRIORITIES:
            return jsonify({'error': f"Priority must be one of: {', '.join(PRIORITIES)}."}), 400
        item.priority = data['priority']

    # Category ID must refer to an existing category
    if 'category_id' in data:
        category = validate_category_id(data['category_id'])
        if category is None:
            return jsonify({"error": "The selected category does not exist."}), 400
        item.category_id = category.id

    # Saves changes to the database and returns the updated task as JSON
    db.session.commit()
    return jsonify(item.to_dict())


@app.route('/api/items/<int:item_id>', methods=['DELETE'])
def delete_item(item_id):
    item = Item.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    return '', 204


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)