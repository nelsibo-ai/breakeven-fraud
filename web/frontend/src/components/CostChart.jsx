import { useState } from 'react';
import { money } from '../format';
import BarList from './BarList';

function CostChart({ results }) {
  const [cost, setCost] = useState(20);

  const column = `cost_${cost}`;
  const boosting = results.find((r) => r.name === 'Gradient Boosting');
  const reference = results.find((r) => r.name === 'Simple reference');
  const saving = Math.round(100 * (1 - boosting[column] / reference[column]));

  return (
    <>
      <div className="chart-options">
        <span id="cost-label">Cost of a wrong block</span>
        <div role="group" aria-labelledby="cost-label">
          {[5, 20, 50].map((value) => (
            <button
              key={value}
              type="button"
              aria-pressed={cost === value}
              onClick={() => setCost(value)}
            >
              {`$${value}`}
            </button>
          ))}
        </div>
      </div>
      <BarList
        rows={results.map((r) => ({
          name: r.name,
          value: r[column],
          text: money(r[column], 0),
          strong: r.name === 'Gradient Boosting',
        }))}
      />
      <p aria-live="polite">
        {`With ${money(cost, 0)} per wrong block, Gradient Boosting costs ${saving}% less than the ` +
          'simple reference.'}
      </p>
    </>
  );
}

export default CostChart;
