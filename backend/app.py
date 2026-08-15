import os

from flask import Flask, jsonify, request
from flask_cors import CORS

import database as db


def create_app(db_path=None):
    app = Flask(__name__)
    CORS(app)
    app.config["DB_PATH"] = db_path or db.DB_PATH

    @app.route("/api/boards/<int:board_id>", methods=["GET"])
    def get_board(board_id):
        board = db.get_board_full(board_id, db_path=app.config["DB_PATH"])
        if board is None:
            return jsonify({"error": "Board not found"}), 404
        return jsonify(board)

    @app.route("/api/boards/<int:board_id>/tasks", methods=["GET"])
    def get_filtered_tasks(board_id):
        priority = request.args.get("priority")
        if priority:
            if priority not in ("Low", "Medium", "High"):
                return jsonify({"error": "Invalid priority"}), 400
            tasks = db.get_tasks_by_priority(board_id, priority, db_path=app.config["DB_PATH"])
            return jsonify(tasks)

        board = db.get_board_full(board_id, db_path=app.config["DB_PATH"])
        if board is None:
            return jsonify({"error": "Board not found"}), 404
        all_tasks = [t for c in board["columns"] for t in c["tasks"]]
        return jsonify(all_tasks)

    @app.route("/api/boards/<int:board_id>/columns/stats", methods=["GET"])
    def column_stats(board_id):
        stats = db.get_column_task_counts(board_id, db_path=app.config["DB_PATH"])
        return jsonify(stats)

    @app.route("/api/columns/<int:column_id>/tasks", methods=["GET"])
    def get_column_tasks_page_route(column_id):
        try:
            offset = int(request.args.get("offset", 0))
            limit = int(request.args.get("limit", 10))
        except ValueError:
            return jsonify({"error": "offset and limit must be integers"}), 400
        if offset < 0 or limit <= 0:
            return jsonify({"error": "offset must be >= 0 and limit must be > 0"}), 400

        if not db.column_exists(column_id, db_path=app.config["DB_PATH"]):
            return jsonify({"error": "Column not found"}), 404

        page = db.get_column_tasks_page(
            column_id, offset=offset, limit=limit, db_path=app.config["DB_PATH"]
        )
        return jsonify(page)

    @app.route("/api/tasks", methods=["POST"])
    def create_task_route():
        data = request.get_json(silent=True) or {}
        try:
            task = db.create_task(
                column_id=data.get("column_id"),
                title=data.get("title", ""),
                description=data.get("description"),
                priority=data.get("priority", "Medium"),
                db_path=app.config["DB_PATH"],
            )
            return jsonify(task), 201
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/tasks/<int:task_id>", methods=["PUT"])
    def edit_task_route(task_id):
        data = request.get_json(silent=True) or {}
        try:
            task = db.update_task(
                task_id,
                title=data.get("title"),
                description=data.get("description"),
                priority=data.get("priority"),
                db_path=app.config["DB_PATH"],
            )
            return jsonify(task)
        except ValueError as e:
            msg = str(e)
            code = 404 if "not found" in msg.lower() else 400
            return jsonify({"error": msg}), code

    @app.route("/api/tasks/<int:task_id>/move", methods=["PUT"])
    def move_task_route(task_id):
        data = request.get_json(silent=True) or {}
        column_id = data.get("column_id")
        if column_id is None:
            return jsonify({"error": "column_id is required"}), 400
        try:
            task = db.move_task(task_id, column_id, db_path=app.config["DB_PATH"])
            return jsonify(task)
        except ValueError as e:
            msg = str(e)
            code = 404 if "not found" in msg.lower() else 400
            return jsonify({"error": msg}), code

    @app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
    def delete_task_route(task_id):
        try:
            db.delete_task(task_id, db_path=app.config["DB_PATH"])
            return "", 204
        except ValueError as e:
            return jsonify({"error": str(e)}), 404

    return app


# Module-level `app` so a production WSGI server (e.g. `gunicorn app:app`) can
# import it directly -- gunicorn never executes the __main__ block below.
app = create_app()
# init_db() uses CREATE TABLE IF NOT EXISTS, so it's always safe to call: it
# never wipes existing data, and it guarantees the schema exists on every
# process start (local dev, gunicorn on Render, etc.) instead of only when
# the db file happens to be missing.
db.init_db()

if __name__ == "__main__":
    print(f"Using database at: {db.DB_PATH}")
    app.run(debug=True, port=5000)