import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "tasks.db")


def get_connection(db_path=None):
    conn = sqlite3.connect(db_path or DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=None):
    conn = get_connection(db_path)
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path, "r") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()


def get_board_full(board_id, db_path=None, page_size=10):
    conn = get_connection(db_path)
    board = conn.execute("SELECT * FROM boards WHERE id = ?", (board_id,)).fetchone()
    if board is None:
        conn.close()
        return None

    columns = conn.execute(
        "SELECT * FROM columns WHERE board_id = ? ORDER BY position ASC",
        (board_id,),
    ).fetchall()
    conn.close()

    result = {"id": board["id"], "name": board["name"], "columns": []}
    for col in columns:
        # Only the first page of tasks is sent up front; the rest are fetched
        # lazily via GET /api/columns/<id>/tasks as the user scrolls/clicks "Load more".
        page = get_column_tasks_page(col["id"], offset=0, limit=page_size, db_path=db_path)
        result["columns"].append(
            {
                "id": col["id"],
                "name": col["name"],
                "position": col["position"],
                "tasks": page["tasks"],
                "total_count": page["total_count"],
                "has_more": page["has_more"],
            }
        )
    return result


def create_task(column_id, title, description, priority, db_path=None):
    title = (title or "").strip()
    if not title:
        raise ValueError("Title is required")
    if priority not in ("Low", "Medium", "High"):
        priority = "Medium"

    conn = get_connection(db_path)
    col = conn.execute("SELECT id FROM columns WHERE id = ?", (column_id,)).fetchone()
    if col is None:
        conn.close()
        raise ValueError("Column does not exist")

    cur = conn.execute(
        "INSERT INTO tasks (column_id, title, description, priority) VALUES (?, ?, ?, ?)",
        (column_id, title, description, priority),
    )
    conn.commit()
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return dict(task)


def update_task(task_id, title=None, description=None, priority=None, db_path=None):
    conn = get_connection(db_path)
    existing = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if existing is None:
        conn.close()
        raise ValueError("Task not found")

    new_title = existing["title"] if title is None else title.strip()
    if not new_title:
        conn.close()
        raise ValueError("Title is required")

    new_description = existing["description"] if description is None else description
    new_priority = existing["priority"] if priority is None else priority
    if new_priority not in ("Low", "Medium", "High"):
        conn.close()
        raise ValueError("Invalid priority")

    conn.execute(
        "UPDATE tasks SET title = ?, description = ?, priority = ? WHERE id = ?",
        (new_title, new_description, new_priority, task_id),
    )
    conn.commit()
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    return dict(task)


def move_task(task_id, column_id, db_path=None):
    conn = get_connection(db_path)
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if task is None:
        conn.close()
        raise ValueError("Task not found")

    col = conn.execute("SELECT id FROM columns WHERE id = ?", (column_id,)).fetchone()
    if col is None:
        conn.close()
        raise ValueError("Column does not exist")

    conn.execute("UPDATE tasks SET column_id = ? WHERE id = ?", (column_id, task_id))
    conn.commit()
    updated = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    return dict(updated)


def delete_task(task_id, db_path=None):
    conn = get_connection(db_path)
    existing = conn.execute("SELECT id FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if existing is None:
        conn.close()
        raise ValueError("Task not found")
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    return True

def column_exists(column_id, db_path=None):
    conn = get_connection(db_path)
    row = conn.execute("SELECT id FROM columns WHERE id = ?", (column_id,)).fetchone()
    conn.close()
    return row is not None


# --- Pagination: fetch one page of tasks for a single column (lazy loading) ---
def get_column_tasks_page(column_id, offset=0, limit=10, db_path=None):
    conn = get_connection(db_path)
    total = conn.execute(
        "SELECT COUNT(*) AS c FROM tasks WHERE column_id = ?", (column_id,)
    ).fetchone()["c"]
    rows = conn.execute(
        """
        SELECT * FROM tasks
        WHERE column_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT ? OFFSET ?
        """,
        (column_id, limit, offset),
    ).fetchall()
    conn.close()
    tasks = [dict(r) for r in rows]
    return {
        "tasks": tasks,
        "total_count": total,
        "has_more": offset + len(tasks) < total,
        "offset": offset,
        "limit": limit,
    }


# --- Required non-trivial query #1: count of tasks per column on a board ---
def get_column_task_counts(board_id, db_path=None):
    conn = get_connection(db_path)
    rows = conn.execute(
        """
        SELECT c.id AS column_id, c.name AS column_name, COUNT(t.id) AS task_count
        FROM columns c
        LEFT JOIN tasks t ON t.column_id = c.id
        WHERE c.board_id = ?
        GROUP BY c.id, c.name
        ORDER BY c.position ASC
        """,
        (board_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# --- Required non-trivial query #2: tasks with a given priority, newest first ---
def get_tasks_by_priority(board_id, priority, db_path=None):
    conn = get_connection(db_path)
    rows = conn.execute(
        """
        SELECT t.*
        FROM tasks t
        JOIN columns c ON t.column_id = c.id
        WHERE c.board_id = ? AND t.priority = ?
        ORDER BY t.created_at DESC
        """,
        (board_id, priority),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

# Checking if the table is empty
def has_any_board(db_path=None):
    conn = get_connection(db_path)
    row = conn.execute("SELECT 1 FROM boards LIMIT 1").fetchone()
    conn.close()
    return row is not None