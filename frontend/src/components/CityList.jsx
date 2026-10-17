export default function CityList({ locations, selectedId, onSelect, onDelete }) {
  return (
    <div className="city-list">
      <h2>Города</h2>
      {locations.length === 0 && <div className="hint">Пока пусто</div>}
      <ul>
        {locations.map((loc) => (
          <li
            key={loc.id}
            className={loc.id === selectedId ? 'active' : ''}
            onClick={() => onSelect(loc.id)}
          >
            <span>{loc.name}</span>
            {!loc.is_default && (
              <button
                className="del"
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete(loc.id);
                }}
                title="Удалить город"
              >
                ×
              </button>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}