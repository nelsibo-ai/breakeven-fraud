import { percent } from '../format';

// Thin line from 0% to 100%: the colour is the fraud probability and the mark is the threshold.
function RiskScale({ probability, threshold }) {
  const text = `Probability ${percent(probability)}, threshold ${percent(threshold)}`;

  return (
    <div
      className={'scale' + (probability >= threshold ? ' above' : '')}
      role="img"
      aria-label={text}
      title={text}
    >
      <div className="scale-fill" style={{ width: `${100 * probability}%` }} />
      <div className="scale-mark" style={{ left: `${100 * threshold}%` }} />
    </div>
  );
}

export default RiskScale;
