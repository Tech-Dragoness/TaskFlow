import { Droppable } from "@hello-pangea/dnd";
import TaskCard from "./TaskCard";

export default function Column({ column, columns, onAddTask, onEdit, onDelete, onMove }) {
  return (
    <div className="column">
      <div className="column-header">
        <h2>{column.name}</h2>
        <button className="add-task-btn" onClick={() => onAddTask(column.id)}>
          + Add
        </button>
      </div>

      <Droppable droppableId={String(column.id)}>
        {(provided, snapshot) => (
          <div
            className={`task-list ${snapshot.isDraggingOver ? "drag-over" : ""}`}
            ref={provided.innerRef}
            {...provided.droppableProps}
          >
            {column.tasks.map((task, index) => (
              <TaskCard
                key={task.id}
                task={task}
                index={index}
                columns={columns}
                onEdit={onEdit}
                onDelete={onDelete}
                onMove={onMove}
              />
            ))}
            {provided.placeholder}
            {column.tasks.length === 0 && <div className="empty-column">No tasks</div>}
          </div>
        )}
      </Droppable>
    </div>
  );
}