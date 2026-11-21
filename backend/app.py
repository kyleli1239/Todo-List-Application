import os
from flask import Flask, jsonify, request, abort
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS

STATUSES = ('Not Started', 'In Progress', 'Completed', 'Blocked')
PRIORITIES = ('Low', 'Medium', 'High', 'Critical')
CATEGORIES = ('University', 'Personal', 'Learning', 'Work', 'Other')

app = Flask(__name__)
CORS(app)

DB_PATH = os.path.join(os.path.dirname(__file__), "instance", "app.db")
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{DB_PATH}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default='Not Started')
    priority = db.Column(db.String(20), nullable=False, default='Medium')
    category = db.Column(db.String(20), nullable=False, default='Other')

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "category": self.category,
        }


def init_db():
    # Ensure instance directory exists and create tables within the app context
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with app.app_context():
        db.create_all()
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

        if 'category' not in columns:
            with db.engine.begin() as connection:
                connection.execute(db.text(
                    "ALTER TABLE item ADD COLUMN category VARCHAR(20) "
                    "NOT NULL DEFAULT 'Other'"
                ))


# Initialize the database at import time (safe for local development)
init_db()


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

    item = Item(
        name=name,
        description=data.get('description'),
        status=status,
        priority=priority,
        category=data.get('category', 'Other'),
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

    item.name = data.get('name', item.name)
    item.description = data.get('description', item.description)
    item.category = data.get('category', item.category)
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
