import { useEffect, useState } from 'react';
import { Alert, Table } from 'reactstrap';
import { apiGet, errorMessage } from '../api';
import { money } from '../format';
import CostChart from './CostChart';
import RuleDemo from './RuleDemo';

function ResultsPage() {
  const [results, setResults] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    apiGet('results/')
      .then((res) => setResults(res.data))
      .catch((err) => setError(errorMessage(err)));
  }, []);

  return (
    <>
      <section className="hero">
        <h1>39% cheaper than blocking by past fraud rates</h1>
        <p className="lead-text">
          <span className="notranslate" translate="no">Breakeven</span> blocks a payment when that is expected to cost less than approving it. In the
          32 days after the training period, fraud and wrong blocks cost $206,335 with the model.
          The same rule with the past fraud rate of similar payments cost $340,435. The 95% interval
          of the reduction is 34% to 45%. Both assume 20 dollars for each wrong block.
        </p>
        <h2>Try the rule</h2>
        <RuleDemo />
      </section>

      <h2>Total cost in the final test</h2>
      <p>92,427 transactions. The simple reference is the past fraud rate.</p>
      {error && <Alert color="danger">{error}</Alert>}
      {results.length > 0 && <CostChart results={results} />}

      <h2>Results of each option</h2>
      <Table responsive>
        <thead>
          <tr>
            <th>Option</th>
            <th className="number">PR-AUC (95% interval)</th>
            <th className="number">Blocked</th>
            <th className="number">Fraudulent amount stopped</th>
            <th className="number">Cost with $20</th>
          </tr>
        </thead>
        <tbody>
          {results.map((r) => (
            <tr key={r.id} className={r.name === 'Gradient Boosting' ? 'chosen' : ''}>
              <td>{r.name}{r.name === 'Gradient Boosting' && ' (chosen)'}</td>
              <td className="number">
                {r.pr_auc === null
                  ? 'no model'
                  : `${r.pr_auc.toFixed(3)} (${r.pr_auc_low.toFixed(3)} to ${r.pr_auc_high.toFixed(3)})`}
              </td>
              <td className="number">{`${r.blocked_percent.toFixed(1)}%`}</td>
              <td className="number">{`${r.amount_stopped_percent.toFixed(1)}%`}</td>
              <td className="number">{money(r.cost_20, 0)}</td>
            </tr>
          ))}
        </tbody>
      </Table>
      <p>
        The difference to Random Forest is only 4% and its interval includes zero, so the test does
        not show that Gradient Boosting is cheaper.
      </p>

      <h2>Limits</h2>
      <p>
        About 72% of the blocked transactions in the test are legitimate. The 20 dollars are an
        assumption that a business would have to measure. Two published studies use about 1
        to 5 euros. With 5 dollars the model still has the lowest cost, but it blocks 18.6% of
        the transactions. The model depends strongly on counting
        variables whose calculation is not disclosed, and the data come from one company and six
        months, so the results may not hold elsewhere.
      </p>
      <p>
        The model was trained as if every fraud were already confirmed. In validation, a delay of 7
        days raised the cost by about 5%. With 30 days, the only month that could be measured in
        full cost 22% more.
      </p>
      <p>
        The chart and the table use real totals from the IEEE-CIS dataset. The transactions that
        analysts and managers see after the login are synthetic, because that dataset cannot be
        shared.
      </p>
    </>
  );
}

export default ResultsPage;
