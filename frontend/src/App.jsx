import Board from "./components/Board";
import "./index.css";

export default function App() {
  return (
    <div className="app">
      <header className="app-header">
        <h1>🗂️ TaskFlow</h1>
      </header>
      <Board />
    </div>
  );
}