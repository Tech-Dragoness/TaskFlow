# TaskFlow

A small Kanban-style task board: React (Vite) frontend, Python (Flask) backend, SQLite database with raw SQL (no ORM).

## Stack
- Frontend: React + Vite, `@hello-pangea/dnd` for drag-and-drop, axios for API calls
- Backend: Flask, raw `sqlite3` (no ORM) so queries are explicit and easy to inspect
- Database: SQLite

## Folder structure

task-board/
├── backend/
│   ├── app.py
│   ├── database.py
│   ├── schema.sql
│   ├── requirements.txt
│   └── tests/
│       └── test_app.py
├── frontend/                 
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── api.js
│   │   ├── index.css
│   │   └── components/
│   │       ├── Board.jsx
│   │       ├── Column.jsx
│   │       ├── TaskCard.jsx
│   │       ├── TaskModal.jsx
│   │       ├── FilterBar.jsx
│   │       └── ErrorBanner.jsx
│   └── package.json          
└── README.md
└── seed.py

## Setup

### Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python seed.py                # creates tasks.db with schema + sample data
python app.py                 # runs on http://localhost:5000
```

Run tests:
```bash
pytest
```

### Frontend
```bash
cd frontend
npm install
npm install @hello-pangea/dnd axios
npm run dev                   # runs on http://localhost:5173
```

Both servers need to be running at the same time.

### Database file only (no seed data)
If you just want the empty schema, using the SQLite CLI:
```bash
sqlite3 tasks.db < schema.sql
```

## Features
- View a board with its columns and tasks
- Create / edit / delete tasks (empty titles are rejected on both frontend and backend)
- Move tasks between columns two ways: drag-and-drop, or the per-card dropdown (always visible, not just a fallback)
- Filter visible tasks by priority
- Priority shown as a colored dot next to each task title: red = High, orange = Medium, green = Low
- Failed requests show a dismissible error banner instead of a blank screen or console error

## Database
Schema is in `backend/schema.sql`: three tables (`boards`, `columns`, `tasks`) with primary keys, foreign keys (`columns.board_id → boards.id`, `tasks.column_id → columns.id`), and `NOT NULL` on required fields like `title`.

Two required non-trivial queries, both in `backend/database.py`:
- `get_column_task_counts` — count of tasks per column on a board (`GROUP BY` + `LEFT JOIN`)
- `get_tasks_by_priority` — tasks with a given priority, newest first (`JOIN` + `ORDER BY created_at DESC`)

Both are used directly by API routes (`/api/boards/<id>/columns/stats` and `/api/boards/<id>/tasks?priority=High`), not filtered in Python after fetching everything.

## Tests
`backend/tests/test_app.py` covers:
1. Creating a task with an empty title fails (400)
2. Moving a task updates its column
3. A test that hits the database layer directly and checks the two required queries against known seed data

## Assumptions & trade-offs
- Single board, hardcoded as `board_id = 1` on the frontend — multi-board support wasn't in scope, so I didn't build a board switcher.
- Move-via-dropdown is shown on every card at all times rather than only as a fallback, since it's a cheap, always-reliable way to move a task and works well alongside drag-and-drop.
- No task ordering within a column beyond "newest first" — the spec didn't call for manual re-ordering within a column, only between columns.
- Used raw `sqlite3` instead of an ORM specifically so the two required queries are visible, real SQL rather than ORM-generated calls.
- Skipped text search and the per-column task count badge in the UI (both stretch goals) to keep focus on a solid, fully working core.

## Time spent
Approximately 3 hours.