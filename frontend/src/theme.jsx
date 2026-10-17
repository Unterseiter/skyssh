import { createContext, useContext, useEffect, useState } from 'react';

const QUERY = '(prefers-color-scheme: dark)';
const STORAGE_KEY = 'skyssh-theme';
const MODES = ['system', 'light', 'dark'];

const ThemeContext = createContext(null);

export function ThemeProvider({ children }) {
  const [mode, setModeState] = useState(() => {
    const v = localStorage.getItem(STORAGE_KEY);
    return MODES.includes(v) ? v : 'system';
  });
  const [systemDark, setSystemDark] = useState(
    () => window.matchMedia(QUERY).matches
  );

  useEffect(() => {
    const mq = window.matchMedia(QUERY);
    const onChange = (e) => setSystemDark(e.matches);
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, []);

  useEffect(() => {
    const resolved = mode === 'system' ? (systemDark ? 'dark' : 'light') : mode;
    document.documentElement.setAttribute('data-theme', resolved);
    localStorage.setItem(STORAGE_KEY, mode);
  }, [mode, systemDark]);

  const setMode = (m) => setModeState(m);
  const cycle = () => {
    const i = MODES.indexOf(mode);
    setModeState(MODES[(i + 1) % MODES.length]);
  };

  const dark = mode === 'system' ? systemDark : mode === 'dark';

  return (
    <ThemeContext.Provider value={{ mode, setMode, cycle, dark }}>
      {children}
    </ThemeContext.Provider>
  );
}

export const useTheme = () => useContext(ThemeContext);