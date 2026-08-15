import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:5000/api";
export const BOARD_ID = 1;

const client = axios.create({ baseURL: API_BASE });

export async function fetchBoard() {
  const res = await client.get(`/boards/${BOARD_ID}`);
  return res.data;
}

export async function createTask({ column_id, title, description, priority }) {
  const res = await client.post("/tasks", { column_id, title, description, priority });
  return res.data;
}

export async function updateTask(taskId, { title, description, priority }) {
  const res = await client.put(`/tasks/${taskId}`, { title, description, priority });
  return res.data;
}

export async function moveTask(taskId, columnId) {
  const res = await client.put(`/tasks/${taskId}/move`, { column_id: columnId });
  return res.data;
}

export async function deleteTask(taskId) {
  await client.delete(`/tasks/${taskId}`);
}

export async function fetchColumnTasksPage(columnId, offset, limit = 10) {
  const res = await client.get(`/columns/${columnId}/tasks`, { params: { offset, limit } });
  return res.data;
}