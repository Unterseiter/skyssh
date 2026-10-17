const json = (r) => {
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
};

export const api = {
  geocode: (q) => fetch(`/api/geocode?q=${encodeURIComponent(q)}`).then(json),
  locations: () => fetch('/api/locations').then(json),
  addLocation: (payload) =>
    fetch('/api/locations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }).then(json),
  deleteLocation: (id) =>
    fetch(`/api/locations/${id}`, { method: 'DELETE' }).then(json),
  forecast: (id) => fetch(`/api/forecast/${id}`).then(json),
};