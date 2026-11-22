import os
import sqlite3
from flask import Flask, jsonify, request, abort
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS

STATUSES = ('Not Started', 'In Progress', 'Completed', 'Blocked')
PRIORITIES = ('Low', 'Medium', 'High', 'Critical')
CATEGORIES = ('University', 'Personal', 'Learning', 'Work', 'Other')
DEFAULT_CATEGORY = 'Other'

app = Flask(__name__)
CORS(app)

DB_PATH = os.path.join(os.path.dirname(__file__), "instance", "app.db")
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{DB_PATH}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30), unique=True, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "is_default": self.name in CATEGORIES,
        }


class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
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
                # Remove the old text column (DROP COLUMN needs SQLite 3.35 or newer)
                if 'category' in columns and sqlite3.sqlite_version_info >= (3, 35, 0):
                    connection.execute(db.text("ALTER TABLE item DROP COLUMN category"))


# Initialize the database at import time (safe for local development)
init_db()


@app.route('/api/categories', methods=['GET'])
def list_categories():
    categories = Category.query.order_by(Category.id).all()
    return jsonify([category.to_dict() for category in categories])


@app.route('/api/categories', methods=['POST'])
def create_category():
    data = request.get_json() or {}
    category = Category(name=data.get('name'))
    db.session.add(category)
    db.session.commit()
    return jsonify(category.to_dict()), 201


@app.route('/api/categories/<int:category_id>', methods=['DELETE'])
def delete_category(category_id):
    category = Category.query.get_or_404(category_id)

    # Default categories contained in CATEGORIES cannot be deleted
    if category.name in CATEGORIES:
        return jsonify({'error': 'default categories cannot be deleted'}), 403

    # Tasks containing deleted categories automatically get changed to 'Other'
    default_category = Category.query.filter_by(name=DEFAULT_CATEGORY).first()
    Item.query.filter_by(category_id=category.id).update({'category_id': default_category.id})
    db.session.delete(category)
    db.session.commit()
    return '', 204


@app.route('/api/items', methods=['GET'])
def list_items():
    items = Item.query.all()
    return jsonify([item.to_dict() for item in items])


@app.route('/api/items', methods=['POST'])
def create_item():
    data = request.get_json() or {}
    name = data.get('name')
    if not name:
        return jsonify({'error': 'name is required'}), 400

    status = data.get('status', 'Not Started')
    if status not in STATUSES:
        return jsonify({'error': f"status must be one of: {', '.join(STATUSES)}"}), 400

    priority = data.get('priority', 'Medium')
    if priority not in PRIORITIES:
        return jsonify({'error': f"priority must be one of: {', '.join(PRIORITIES)}"}), 400

    category_id = data.get('category_id')
    if category_id is None:
        category_id = Category.query.filter_by(name=DEFAULT_CATEGORY).first().id

    item = Item(
        name=name,
        description=data.get('description'),
        status=status,
        priority=priority,
        category_id=category_id,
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
    data = request.get_json() or {}

    if 'status' in data:
        if data['status'] not in STATUSES:
            return jsonify({'error': f"status must be one of: {', '.join(STATUSES)}"}), 400
        item.status = data['status']

    if 'priority' in data:
        if data['priority'] not in PRIORITIES:
            return jsonify({'error': f"priority must be one of: {', '.join(PRIORITIES)}"}), 400
        item.priority = data['priority']

    if 'category_id' in data:
        item.category_id = data['category_id']

    item.name = data.get('name', item.name)
    item.description = data.get('description', item.description)
    db.session.commit()
    return jsonify(item.to_dict())


@app.route('/api/items/<int:item_id>', methods=['DELETE'])
def delete_item(item_id):
    item = Item.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    return '', 204


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)