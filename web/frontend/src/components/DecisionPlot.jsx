import { money, percent } from '../format';
import { decide, threshold } from '../rule';

const LEFT = 58;
const RIGHT = 572;
const TOP = 14;
const BOTTOM = 290;

// The threshold of the rule for each amount, with one or more transactions as points.
// Each point has an amount and a probability. With onChoose, a click on a point calls it.
// The square root gives more space to the low probabilities, where most transactions are.
function DecisionPlot({ points, label, maxAmount = 1000, onChoose }) {
  const largest = Math.max(1000, Math.ceil(maxAmount / 200) * 200);
  const x = (value) => LEFT + ((RIGHT - LEFT) * value) / largest;
  const y = (value) => BOTTOM - (BOTTOM - TOP) * Math.sqrt(value);

  const curve = [];
  for (let value = 0; value <= largest; value += 5) {
    curve.push(`${x(value).toFixed(1)},${y(threshold(value)).toFixed(1)}`);
  }
  const only = points.length === 1 ? points[0] : null;

  return (
    <svg className="plot" viewBox="0 0 600 340" role="img" aria-label={label}>
      <polygon
        className="plot-area"
        points={`${curve.join(' ')} ${RIGHT},${TOP} ${LEFT},${TOP}`}
      />
      {[0.01, 0.1, 0.25, 0.5, 1].map((value) => (
        <g key={value}>
          <line className="plot-grid" x1={LEFT} x2={RIGHT} y1={y(value)} y2={y(value)} />
          <text className="notranslate" translate="no" x={LEFT - 10} y={y(value) + 4} textAnchor="end">
            {`${100 * value}%`}
          </text>
        </g>
      ))}
      {[0, largest / 4, largest / 2, (3 * largest) / 4, largest].map((value) => (
        <text
          key={value}
          className="notranslate"
          translate="no"
          x={x(value)}
          y={BOTTOM + 20}
          textAnchor="middle"
        >
          {money(value, 0)}
        </text>
      ))}
      <line className="plot-axis" x1={LEFT} x2={RIGHT} y1={BOTTOM} y2={BOTTOM} />
      <polyline className="plot-curve" points={curve.join(' ')} />
      {only && (
        <line
          className="plot-guide"
          x1={x(only.amount)}
          x2={x(only.amount)}
          y1={BOTTOM}
          y2={y(only.probability)}
        />
      )}
      <text className="plot-region" x={x(largest * 0.62)} y={y(0.42)}>Block</text>
      <text className="plot-region low" x={x(largest * 0.03)} y={y(0.016)}>Approve</text>
      {points.map((p, i) => (
        <circle
          key={p.id || i}
          translate="no"
          className={
            'notranslate plot-point ' +
            decide(p.probability, threshold(p.amount)) +
            (onChoose ? ' clickable' : '')
          }
          cx={x(p.amount)}
          cy={y(p.probability)}
          r={only ? 5 : 4}
          onClick={onChoose && (() => onChoose(p))}
        >
          {p.code && <title className="notranslate" translate="no">{`${p.code}: ${money(p.amount)}, ${percent(p.probability)}`}</title>}
        </circle>
      ))}
    </svg>
  );
}

export default DecisionPlot;
