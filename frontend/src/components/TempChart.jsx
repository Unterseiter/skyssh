import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid, ReferenceLine,
} from 'recharts';
import { useTheme } from '../theme';

const LIGHT = {
  grid: '#e3e5e8', axis: '#a0a4aa', text: '#6b7280',
  refLine: '#a0a4aa', warm: '#e0703a', cold: '#3a7ce0',
};
const DARK = {
  grid: '#2a2d35', axis: '#5a5f6b', text: '#8a90a0',
  refLine: '#5a5f6b', warm: '#e58a56', cold: '#5a8fe8',
};

const WEEKDAYS = [
  'воскресенье', 'понедельник', 'вторник', 'среда',
  'четверг', 'пятница', 'суббота',
];

function ChartTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const p = payload[0].payload;
  const d = new Date(p.fullDate + 'T00:00:00');
  const wd = WEEKDAYS[d.getDay()];
  const dateStr = d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' });

  return (
    <div className="chart-tooltip">
      <div className="tt-date">{wd}, {dateStr}</div>
      {p.tmax != null && (
        <div className="tt-row">
          <span className="tt-dot warm" />
          <span className="tt-label">Макс</span>
          <span className="tt-value">{p.tmax}°C</span>
        </div>
      )}
      {p.tmin != null && (
        <div className="tt-row">
          <span className="tt-dot cold" />
          <span className="tt-label">Мин</span>
          <span className="tt-value">{p.tmin}°C</span>
        </div>
      )}
      {p.precip != null && p.precip > 0 && (
        <div className="tt-row">
          <span className="tt-dot" />
          <span className="tt-label">Осадки</span>
          <span className="tt-value">{p.precip} мм</span>
        </div>
      )}
      {p.tmax == null && <div className="tt-empty">нет данных</div>}
    </div>
  );
}

export default function TempChart({ days }) {
  const { dark } = useTheme();
  const c = dark ? DARK : LIGHT;

  const data = days.map((d) => ({
    date: d.date.slice(5),
    fullDate: d.date,
    tmax: d.has_data ? d.tmax : null,
    tmin: d.has_data ? d.tmin : null,
    precip: d.has_data ? d.precipitation : null,
  }));

  const todayLabel = new Date().toISOString().slice(5, 10);

  return (
    <div className="chart">
        <div className="chart-body">
            <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data} margin={{ top: 10, right: 20, bottom: 0, left: -10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke={c.grid} />
                    <XAxis dataKey="date" tick={{ fill: c.text, fontSize: 12 }} stroke={c.axis} />
                    <YAxis unit="°" tick={{ fill: c.text, fontSize: 12 }} stroke={c.axis} />
                    <Tooltip content={<ChartTooltip />} cursor={{ stroke: c.axis, strokeDasharray: '3 3' }} />
                    <ReferenceLine
                        x={todayLabel}
                        stroke={c.refLine}
                        strokeDasharray="4 4"
                        label={{ value: 'сегодня', fill: c.text, fontSize: 12, position: 'insideTopRight' }}
                    />
                    <Line type="monotone" dataKey="tmax" name="макс" stroke={c.warm} strokeWidth={2} dot={false} connectNulls={false} />
                    <Line type="monotone" dataKey="tmin" name="мин" stroke={c.cold} strokeWidth={2} dot={false} connectNulls={false} />
                </LineChart>
            </ResponsiveContainer>
        </div>
    </div>
  );
}