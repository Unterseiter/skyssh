import { useState } from 'react';
import { api } from '../api';

export default function AddCity({ onAdd }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);

  const search = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setBusy(true);
    setErr(null);
    try {
      const data = await api.geocode(query.trim());
      setResults(data.results);
      if (data.results.length === 0) setErr('Ничего не найдено');
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const pick = async (r) => {
    await onAdd({
      name: r.name,
      display_name: r.display_name,
      lat: r.lat,
      lon: r.lon,
    });
    setResults([]);
    setQuery('');
  };

  return (
    <div className="add-city">
      <h2>Добавить город</h2>
      <form onSubmit={search}>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Название города"
        />
        <button type="submit" disabled={busy}>
          {busy ? '…' : 'Найти'}
        </button>
      </form>
      {err && <div className="error small">{err}</div>}
      {results.length > 0 && (
        <ul className="search-results">
          {results.map((r, i) => (
            <li key={i} onClick={() => pick(r)}>
              <div>{r.name}</div>
              <div className="muted">{r.display_name}</div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}