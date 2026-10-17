const WEEKDAYS = ['вс', 'пн', 'вт', 'ср', 'чт', 'пт', 'сб'];

const VS = '\uFE0F';

const ICONS = {
  clearsky: `☀${VS}`,
  fair: `🌤${VS}`,
  partlycloudy: `⛅${VS}`,
  cloudy: `☁${VS}`,
  fog: `🌫${VS}`,
  lightrain: `🌦${VS}`,
  rain: `🌧${VS}`,
  heavyrain: `⛈${VS}`,
  lightrainshowers: `🌦${VS}`,
  rainshowers: `🌧${VS}`,
  heavyrainshowers: `⛈${VS}`,
  lightsleet: `🌨${VS}`,
  sleet: `🌨${VS}`,
  lightsnow: `🌨${VS}`,
  snow: `❄${VS}`,
  heavysnow: `❄${VS}`,
  rainandthunder: `⛈${VS}`,
  thunderstorm: `⚡${VS}`,
};

const iconFor = (code) => ICONS[code] || '○';

function DayCard({ day, today }) {
  const d = new Date(day.date + 'T00:00:00');
  const wd = WEEKDAYS[d.getDay()];
  const dateLabel = `${String(d.getDate()).padStart(2, '0')}.${String(d.getMonth() + 1).padStart(2, '0')}`;

  const cls = ['day-card'];
  if (today) cls.push('today');
  if (!day.has_data) cls.push('no-data');

  return (
    <div className={cls.join(' ')}>
      <div className="day-weekday">{wd}</div>
      <div className="day-date">{dateLabel}</div>
      {day.has_data ? (
        <>
          <div className="day-icon" title={day.symbol_code || ''}>{iconFor(day.symbol_code)}</div>
          <div className="day-temp-max">{day.tmax != null ? `${Math.round(day.tmax)}°` : '—'}</div>
          <div className="day-temp-min">{day.tmin != null ? `${Math.round(day.tmin)}°` : '—'}</div>
          <div className="day-precip">
            {day.precipitation > 0 ? `${day.precipitation} мм` : ''}
          </div>
        </>
      ) : (
        <>
          <div className="day-icon day-icon-placeholder">·</div>
          <div className="day-empty">нет данных</div>
        </>
      )}
    </div>
  );
}

export default function DayStrip({ days }) {
  const todayIso = new Date().toISOString().slice(0, 10);
  return (
    <div className="days-strip">
      {days.map((day) => (
        <DayCard key={day.date} day={day} today={day.date === todayIso} />
      ))}
    </div>
  );
}