import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import database as db
from app import create_app


@pytest.fixture
def seeded_db(tmp_path):
    path = str(tmp_path / "test.db")
    db.init_db(db_path=path)

    conn = db.get_connection(path)
    cur = conn.execute("INSERT INTO boards (name) VALUES (?)", ("Test Board",))
    board_id = cur.lastrowid

    cur = conn.execute(
        "INSERT INTO columns (board_id, name, position) VALUES (?, ?, ?)", (board_id, "To Do", 0)
    )
    todo_id = cur.lastrowid
    cur = conn.execute(
        "INSERT INTO columns (board_id, name, position) VALUES (?, ?, ?)", (board_id, "Done", 1)
    )
    done_id = cur.lastrowid

    conn.execute(
        "INSERT INTO tasks (column_id, title, priority) VALUES (?, ?, ?)",
        (todo_id, "High priority task", "High"),
    )
    conn.execute(
        "INSERT INTO tasks (column_id, title, priority) VALUES (?, ?, ?)",
        (todo_id, "Low priority task", "Low"),
    )
    conn.commit()
    conn.close()

    return {"path": path, "board_id": board_id, "todo_id": todo_id, "done_id": done_id}


@pytest.fixture
def client(seeded_db):
    app = create_app(db_path=seeded_db["path"])
    app.config["TESTING"] = True
    return app.test_client()


def test_create_task_with_empty_title_fails(client, seeded_db):
    resp = client.post(
        "/api/tasks", json={"column_id": seeded_db["todo_id"], "title": "   ", "priority": "Medium"}
    )
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_move_task_updates_column(client, seeded_db):
    create_resp = client.post(
        "/api/tasks", json={"column_id": seeded_db["todo_id"], "title": "Movable task", "priority": "Low"}
    )
    task_id = create_resp.get_json()["id"]

    move_resp = client.put(f"/api/tasks/{task_id}/move", json={"column_id": seeded_db["done_id"]})
    assert move_resp.status_code == 200
    assert move_resp.get_json()["column_id"] == seeded_db["done_id"]


def test_database_layer_queries_return_correct_rows(seeded_db):
    high_tasks = db.get_tasks_by_priority(seeded_db["board_id"], "High", db_path=seeded_db["path"])
    assert len(high_tasks) == 1
    assert high_tasks[0]["title"] == "High priority task"

    counts = db.get_column_task_counts(seeded_db["board_id"], db_path=seeded_db["path"])
    todo_count = next(c for c in counts if c["column_id"] == seeded_db["todo_id"])
    assert todo_count["task_count"] == 2