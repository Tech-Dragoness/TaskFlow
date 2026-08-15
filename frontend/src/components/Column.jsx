import { useState, useRef, useEffect, useCallback } from "react";
import { Droppable } from "@hello-pangea/dnd";
import TaskCard from "./TaskCard";

const SCROLL_THRESHOLD_PX = 80;

export default function Column({ column, columns, onAddTask, onEdit, onDelete, onMove, onLoadMore }) {
  const [loadingMore, setLoadingMore] = useState(false);
  const scrollRef = useRef(null);
  const hasMore = column.has_more;
  const loadedCount = column.tasks.length;

  const loadMore = useCallback(async () => {
    if (loadingMore || !hasMore) return;
    setLoadingMore(true);
    try {
      await onLoadMore(column.id);
    } finally {
      setLoadingMore(false);
    }
  }, [loadingMore, hasMore, onLoadMore, column.id]);

  // Fires only on an actual scroll event -- never at mount -- so it can't
  // cascade-load everything the instant the component renders.
  const handleScroll = useCallback(() => {
    const el = scrollRef.current;
    if (!el || !hasMore || loadingMore) return;
    const nearBottom = el.scrollTop + el.clientHeight >= el.scrollHeight - SCROLL_THRESHOLD_PX;
    if (nearBottom) loadMore();
  }, [hasMore, loadingMore, loadMore]);

  // Separately: if the currently-loaded tasks don't even fill the visible
  // area (so there's nothing to scroll), top up automatically. This is what
  // makes tasks "come back" right after some are dragged out of the column
  // -- it's driven by a real DOM measurement each time, so it naturally
  // stops the moment content fills the container or has_more runs out;
  // it cannot loop indefinitely.
  useEffect(() => {
    const el = scrollRef.current;
    if (!el || !hasMore || loadingMore) return;
    if (el.scrollHeight <= el.clientHeight + 4) {
      loadMore();
    }
  }, [hasMore, loadingMore, loadedCount, loadMore]);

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
            ref={(node) => {
              provided.innerRef(node);
              scrollRef.current = node;
            }}
            onScroll={handleScroll}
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

      {hasMore && (
        <button className="load-more-btn" onClick={loadMore} disabled={loadingMore}>
          {loadingMore ? "Loading…" : `Load more (${loadedCount} of ${column.total_count})`}
        </button>
      )}
    </div>
  );
}