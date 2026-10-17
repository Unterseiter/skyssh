import { useEffect, useState } from 'react';
import { api } from './api';
import { useTheme } from './theme';
import CityList from './components/CityList';
import AddCity from './components/AddCity';
import Forecast from './components/Forecast';

const SIDEBAR_KEY = 'skyssh-sidebar-collapsed';

export default function App() {
  const { mode, cycle } = useTheme();
  const [locations, setLocations] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [forecast, setForecast] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [collapsed, setCollapsed] = useState(
    () => localStorage.getItem(SIDEBAR_KEY) === '1'
  );

  const toggleSidebar = () => {
    const next = !collapsed;
    setCollapsed(next);
    localStorage.setItem(SIDEBAR_KEY, next ? '1' : '0');
  };

  const reloadLocations = async () => {
    const data = await api.locations();
    setLocations(data.locations);
    if (!selectedId && data.locations.length) {
      setSelectedId(data.locations[0].id);
    }
  };

  useEffect(() => {
    reloadLocations().catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!selectedId) {
      setForecast(null);
      return;
    }
    setLoading(true);
    setError(null);
    api
      .forecast(selectedId)
      .then(setForecast)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [selectedId]);

  const handleAdd = async (payload) => {
    try {
      await api.addLocation(payload);
      await reloadLocations();
    } catch (e) {
      setError(e.message);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteLocation(id);
      if (selectedId === id) {
        setSelectedId(null);
        setForecast(null);
      }
      await reloadLocations();
    } catch (e) {
      setError(e.message);
    }
  };

  const themeIcon = mode === 'system' ? '🌓' : mode === 'light' ? '☀' : '☾';
  const themeTitle =
    mode === 'system' ? 'Тема: как в системе' : mode === 'light' ? 'Тема: светлая' : 'Тема: тёмная';

  return (
    <div className={`app ${collapsed ? 'sidebar-collapsed' : ''}`}>
      <header>
        <div className="header-inner">
          <button
            className="icon-btn sidebar-toggle"
            onClick={toggleSidebar}
            aria-label={collapsed ? 'Открыть панель' : 'Скрыть панель'}
            title={collapsed ? 'Открыть панель' : 'Скрыть панель'}
          >
            {collapsed ? '☰' : '‹'}
          </button>
          <h1>SkySSH — прогноз погоды</h1>
          <button
            className="icon-btn theme-toggle"
            onClick={cycle}
            aria-label={themeTitle}
            title={themeTitle}
          >
            {themeIcon}
          </button>
        </div>
      </header>

      <aside>
        <CityList
          locations={locations}
          selectedId={selectedId}
          onSelect={setSelectedId}
          onDelete={handleDelete}
        />
        <AddCity onAdd={handleAdd} />
      </aside>

      <main>
        {error && <div className="error">{error}</div>}
        {loading && <div className="loading">Загрузка…</div>}
        {!loading && forecast && <Forecast data={forecast} />}
        {!loading && !forecast && !error && (
          <div className="empty">Выберите город</div>
        )}
      </main>
    </div>
  );
}