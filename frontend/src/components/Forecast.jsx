import TempChart from './TempChart';
import DayStrip from './DayStrip';

const fmt = (ts) => (ts ? new Date(ts * 1000).toLocaleString('ru-RU') : '—');

export default function Forecast({ data }) {
  const { days, aggregates, last_update_ts } = data;
  return (
    <div className="forecast">
      <div className="aggregates">
        <Card
          title="Средняя за прошлую неделю"
          value={aggregates.avg_past_tmax}
          unit="°C"
        />
        <Card
          title="Средняя за следующую неделю"
          value={aggregates.avg_future_tmax}
          unit="°C"
        />
        <Card
          title="Разница"
          value={aggregates.diff}
          unit="°C"
          accent={aggregates.diff > 0 ? 'warm' : aggregates.diff < 0 ? 'cold' : null}
        />
        <Card
          title="Дождливых дней (прошл. / след.)"
          value={`${aggregates.past_rain_days} / ${aggregates.future_rain_days}`}
        />
      </div>

      <TempChart days={days} />
        
        
            <DayStrip days={days} />

      <div className="updated">Данные MET Norway обновлены: {fmt(last_update_ts)}</div>
    </div>
  );
}

function Card({ title, value, unit, accent }) {
  return (
    <div className={`card ${accent || ''}`}>
      <div className="card-title">{title}</div>
      <div className="card-value">
        {value == null ? '—' : value}
        {value != null && unit ? <span className="unit"> {unit}</span> : null}
      </div>
    </div>
  );
}