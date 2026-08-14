const PRIORITIES = ["All", "Low", "Medium", "High"];

export default function FilterBar({ selected, onChange }) {
  return (
    <div className="filter-bar">
      <span className="filter-label">Filter by priority:</span>
      {PRIORITIES.map((p) => (
        <button
          key={p}
          className={`filter-btn ${selected === p ? "active" : ""}`}
          onClick={() => onChange(p)}
        >
          {p}
        </button>
      ))}
    </div>
  );
}