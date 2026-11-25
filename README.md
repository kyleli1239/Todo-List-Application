# Task Flow Todo List Application


## Setup and Run

### 1. Start the Flask backend

**Windows Command Prompt:**

```bat
python -m venv backend\.venv
backend\.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
python backend\app.py
```

**Linux / macOS:**

```bash
python3 -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
python backend/app.py
```

The Flask development server runs at:

`http://localhost:5000`

The SQLite database is created at `backend/instance/app.db`, which is initialised automatically. 

### 2. Start the React frontend

Open a second terminal window, navigate to the repository root, and run:

```bash
cd frontend
npm install
npm run dev
```

Vite displays the local development URL in the terminal. By default, the frontend is available at:

`http://localhost:5173`

Open that address in a browser. The frontend sends API requests to `http://localhost:5000`.


Vite will serve the frontend at http://localhost:5173 by default. The React app calls the Flask API at http://localhost:5000/api/items.

## API endpoints

All endpoints are served by the Flask backend at `http://localhost:5000`.

### Tasks

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/items` | Retrieve tasks |
| `POST` | `/api/items` | Create a task |
| `GET` | `/api/items/<id>` | Retrieve one task |
| `PUT` | `/api/items/<id>` | Update a task |
| `DELETE` | `/api/items/<id>` | Delete a task |

### Categories

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/categories` | Retrieve categories |
| `POST` | `/api/categories` | Create a custom category |
| `DELETE` | `/api/categories/<id>` | Delete a custom category |

## Features

- Create, view, update and delete tasks.
- Manage task status:
  - `Not Started`
  - `In Progress`
  - `Completed`
  - `Blocked`
- Set task priority:
  - `Low`
  - `Medium`
  - `High`
  - `Critical`
- Default categories (cannot be deleted):
   - `University`
   - `Work`
   - `Personal`
   - `Learning`
   - `Other`
- Organise tasks using default and custom categories.
- Create up to **8 custom categories**.
- Prevent deletion of default categories. When a custom category is deleted, its tasks are reassigned to the default `Other` category.
- Validate task and category names on the backend:
  - Names must not be empty or contain only whitespace.
  - Task and category names must be no longer than **30 characters**.
  - Duplicate category names and names reserved for default categories are rejected.
- Validate submitted status, priority and category identifiers.
- Return JSON error responses for invalid requests and unexpected errors.

## Sample API tests for the backend (using Linux)

### 1. Creating a valid task

```bash
curl -i -X POST http://localhost:5000/api/items \
-H "Content-Type: application/json" \
-d '{
  "name": "Test",
  "status": "Not Started",
  "priority": "High"
}'
```

### 2. Creating a valid category

```bash
curl -i -X POST http://localhost:5000/api/categories \
-H "Content-Type: application/json" \
-d '{"name":"Testing"}'
```

### 2. Retrieving existing tasks and categories

```bash
curl -i http://localhost:5000/api/items

curl -i http://localhost:5000/api/categories
```

### 3. Attempt to create a task with an empty name


```bash
curl -i -X POST http://localhost:5000/api/items \
-H "Content-Type: application/json" \
-d '{"name":""}'
```

## Threat Modelling

The project's threat-modelling documentation is in [`docs/threat-model.md`](docs/threat-model.md). It includes the system overview, assets, actors, data-flow diagram, STRIDE threat register, security requirements and review triggers.