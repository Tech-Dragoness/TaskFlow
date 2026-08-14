import { Draggable } from "@hello-pangea/dnd";

const PRIORITY_COLORS = {
  High: "#ef4444",
  Medium: "#f59e0b",
  Low: "#22c55e",
};

export default function TaskCard({ task, index, columns, onEdit, onDelete, onMove }) {
  return (
    <Draggable draggableId={String(task.id)} index={index}>
      {(provided, snapshot) => (
        <div
          className={`task-card ${snapshot.isDragging ? "dragging" : ""}`}
          ref={provided.innerRef}
          {...provided.draggableProps}
          {...provided.dragHandleProps}
        >
          <div className="task-card-top" onClick={() => onEdit(task)}>
            <span
              className="priority-dot"
              style={{ backgroundColor: PRIORITY_COLORS[task.priority] }}
              title={`${task.priority} priority`}
            />
            <span className="task-title">{task.title}</span>
          </div>

          <div className="task-card-actions">
            <select
              className="move-select"
              value={task.column_id}
              onChange={(e) => onMove(task.id, Number(e.target.value))}
              onClick={(e) => e.stopPropagation()}
            >
              {columns.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            <button
              className="icon-btn delete-btn"
              onClick={(e) => {
                e.stopPropagation();
                onDelete(task.id);
              }}
            >
              🗑
            </button>
          </div>
        </div>
      )}
    </Draggable>
  );
}