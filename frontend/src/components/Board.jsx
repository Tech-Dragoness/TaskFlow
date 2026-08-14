import { useState, useEffect, useCallback } from "react";
import { DragDropContext } from "@hello-pangea/dnd";
import Column from "./Column";
import FilterBar from "./FilterBar";
import TaskModal from "./TaskModal";
import ErrorBanner from "./ErrorBanner";
import ConfirmDialog from "./ConfirmDialog";
import { fetchBoard, createTask, updateTask, moveTask, deleteTask, fetchColumnTasksPage } from "../api";

export default function Board() {
  const [board, setBoard] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("All");
  const [modalOpen, setModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState(null);
  const [newTaskColumnId, setNewTaskColumnId] = useState(null);
  const [pendingDeleteId, setPendingDeleteId] = useState(null);

  const loadBoard = useCallback(async () => {
    try {
      setLoading(true);
      const data = await fetchBoard();
      setBoard(data);
      setError("");
    } catch (err) {
      setError("Couldn't load the board. Please check that the backend is running and refresh.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadBoard();
  }, [loadBoard]);

  const handleAddTask = (columnId) => {
    setEditingTask(null);
    setNewTaskColumnId(columnId);
    setModalOpen(true);
  };

  const handleEditTask = (task) => {
    setEditingTask(task);
    setModalOpen(true);
  };

  const handleSaveTask = async (payload) => {
    try {
      if (editingTask) {
        await updateTask(editingTask.id, payload);
      } else {
        await createTask(payload);
      }
      setModalOpen(false);
      await loadBoard();
    } catch (err) {
      setError(err?.response?.data?.error || "Something went wrong saving the task.");
    }
  };

  // Opens the custom confirmation dialog instead of deleting immediately.
  const requestDeleteTask = (taskId) => {
    setPendingDeleteId(taskId);
  };

  const cancelDeleteTask = () => setPendingDeleteId(null);

  const confirmDeleteTask = async () => {
    const taskId = pendingDeleteId;
    setPendingDeleteId(null);
    try {
      await deleteTask(taskId);
      setModalOpen(false);
      await loadBoard();
    } catch (err) {
      setError("Couldn't delete the task. Please try again.");
    }
  };

  const handleMoveTask = async (taskId, columnId) => {
    setBoard((prev) => {
      if (!prev) return prev;
      const next = structuredClone(prev);
      let moved = null;
      next.columns.forEach((c) => {
        const idx = c.tasks.findIndex((t) => t.id === taskId);
        if (idx !== -1) {
          [moved] = c.tasks.splice(idx, 1);
          if (typeof c.total_count === "number") c.total_count -= 1;
        }
      });
      if (moved) {
        moved.column_id = columnId;
        const destCol = next.columns.find((c) => c.id === columnId);
        destCol.tasks.unshift(moved);
        if (typeof destCol.total_count === "number") destCol.total_count += 1;
      }
      return next;
    });

    try {
      await moveTask(taskId, columnId);
    } catch (err) {
      setError("Couldn't move the task. Reloading the board.");
      await loadBoard();
    }
  };

  // Fetches the next page of tasks for one column (lazy loading / "Load more").
  const handleLoadMore = async (columnId) => {
    const col = board.columns.find((c) => c.id === columnId);
    if (!col || !col.has_more) return;
    try {
      const page = await fetchColumnTasksPage(columnId, col.tasks.length, 10);
      setBoard((prev) => {
        const next = structuredClone(prev);
        const target = next.columns.find((c) => c.id === columnId);
        target.tasks = [...target.tasks, ...page.tasks];
        target.total_count = page.total_count;
        target.has_more = page.has_more;
        return next;
      });
    } catch (err) {
      setError("Couldn't load more tasks. Please try again.");
    }
  };

  const handleDragEnd = (result) => {
    const { source, destination, draggableId } = result;
    if (!destination) return;
    if (source.droppableId === destination.droppableId && source.index === destination.index) return;
    handleMoveTask(Number(draggableId), Number(destination.droppableId));
  };

  if (loading) return <div className="status-message">Loading board…</div>;
  if (!board) return <ErrorBanner message={error} onClose={() => setError("")} />;

  // High priority always first, then Medium, then Low. Array.prototype.sort is
  // stable in modern JS engines, so within each group the existing order
  // (newest first) is preserved -- this is purely a display-order concern and
  // doesn't touch how tasks are fetched, paginated, or stored on the backend.
  const PRIORITY_RANK = { High: 0, Medium: 1, Low: 2 };
  const byPriorityGroup = (a, b) => PRIORITY_RANK[a.priority] - PRIORITY_RANK[b.priority];

  const visibleColumns = board.columns.map((c) => ({
    ...c,
    tasks: (filter === "All" ? c.tasks : c.tasks.filter((t) => t.priority === filter))
      .slice()
      .sort(byPriorityGroup),
  }));

  const pendingTaskTitle = pendingDeleteId
    ? board.columns.flatMap((c) => c.tasks).find((t) => t.id === pendingDeleteId)?.title
    : null;

  return (
    <div className="board-wrapper">
      <ErrorBanner message={error} onClose={() => setError("")} />
      <FilterBar selected={filter} onChange={setFilter} />
      <DragDropContext onDragEnd={handleDragEnd}>
        <div className="board">
          {visibleColumns.map((col) => (
            <Column
              key={col.id}
              column={col}
              columns={board.columns}
              onAddTask={handleAddTask}
              onEdit={handleEditTask}
              onDelete={requestDeleteTask}
              onMove={handleMoveTask}
              onLoadMore={handleLoadMore}
            />
          ))}
        </div>
      </DragDropContext>
      <TaskModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onSave={handleSaveTask}
        onDelete={requestDeleteTask}
        initialTask={editingTask}
        defaultColumnId={newTaskColumnId}
      />
      <ConfirmDialog
        open={pendingDeleteId !== null}
        title="Delete this task?"
        message={
          pendingTaskTitle
            ? `"${pendingTaskTitle}" will be permanently deleted. This can't be undone.`
            : "This task will be permanently deleted. This can't be undone."
        }
        confirmLabel="Delete task"
        onConfirm={confirmDeleteTask}
        onCancel={cancelDeleteTask}
      />
    </div>
  );
}
