import os

import backend.database as db


def seed():
    if os.path.exists(db.DB_PATH):
        os.remove(db.DB_PATH)

    db.init_db()
    conn = db.get_connection()

    cur = conn.execute("INSERT INTO boards (name) VALUES (?)", ("Sample Project Board",))
    board_id = cur.lastrowid

    column_ids = {}
    for i, name in enumerate(["To Do", "In Progress", "Done"]):
        cur = conn.execute(
            "INSERT INTO columns (board_id, name, position) VALUES (?, ?, ?)",
            (board_id, name, i),
        )
        column_ids[name] = cur.lastrowid

    tasks = [
        ("To Do", "Set up project repository", "Initialize git and add README", "Medium"),
        ("To Do", "Design database schema", "Boards, columns, tasks tables", "High"),
        ("To Do", "Write onboarding docs", None, "Low"),
        ("In Progress", "Build task API", "CRUD endpoints for tasks", "High"),
        ("In Progress", "Style the board UI", "Add priority colors and animations", "Medium"),
        ("Done", "Choose tech stack", "React + Flask + SQLite", "Low"),
        ("Done", "Create wireframes", None, "Medium"),
    ]
    for col_name, title, desc, priority in tasks:
        conn.execute(
            "INSERT INTO tasks (column_id, title, description, priority) VALUES (?, ?, ?, ?)",
            (column_ids[col_name], title, desc, priority),
        )

    conn.commit()
    conn.close()
    print(f"Seeded database at {db.DB_PATH} (board_id={board_id})")


if __name__ == "__main__":
    seed()