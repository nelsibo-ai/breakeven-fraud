// Horizontal bars. Each row has a name, a value, the text of the value and if it stands out.
function BarList({ rows }) {
  const largest = Math.max(...rows.map((row) => row.value));

  return (
    <ul className="bars">
      {rows.map((row) => (
        <li key={row.name} className={row.strong ? 'strong' : ''}>
          <span className="bar-name">{row.name}</span>
          <span className="bar-track">
            <span
              className="bar"
              style={{ width: `${largest === 0 ? 0 : (100 * row.value) / largest}%` }}
            />
            <span className="bar-value">{row.text}</span>
          </span>
        </li>
      ))}
    </ul>
  );
}

export default BarList;
