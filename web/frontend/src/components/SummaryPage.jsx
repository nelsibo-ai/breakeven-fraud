import { useEffect, useState } from 'react';
import { Alert, Button, Form, Input, Label, Table } from 'reactstrap';
import { apiGet, errorMessage } from '../api';
import { money } from '../format';
import BarList from './BarList';

function SummaryPage() {
  const [cost, setCost] = useState(20);
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState('');

  const loadSummary = (value) => {
    apiGet(`summary/${value}`)
      .then((res) => {
        setSummary(res.data);
        setError('');
      })
      .catch((err) => setError(errorMessage(err)));
  };

  useEffect(() => loadSummary(20), []);

  const handleSubmit = (e) => {
    e.preventDefault();
    loadSummary(cost);
  };

  const s = summary;

  return (
    <>
      <h1>Costs</h1>
      <p>
        Synthetic transactions. A new cost here does not change the rule that analysts see.
      </p>
      <Form onSubmit={handleSubmit} className="filters">
        <div>
          <Label for="cost">Cost of a wrong block (dollars)</Label>
          <Input
            id="cost"
            type="number"
            min="1"
            max="1000"
            step="1"
            required
            value={cost}
            onChange={(e) => setCost(e.target.value)}
          />
        </div>
        <Button color="primary" type="submit">Calculate</Button>
      </Form>
      {error && <Alert color="danger">{error}</Alert>}

      {s && (
        <>
          <p aria-live="polite">
            {`With ${money(s.false_block_cost, 0)} per wrong block, the rule blocks ${s.blocked} of ` +
              `the ${s.transactions} transactions. Reviewed by analysts: ${s.reviewed}. Reviews ` +
              `that differ from this rule: ${s.changed}.`}
          </p>
          <BarList
            rows={[
              {
                name: 'Approve everything',
                value: s.cost_approve_all,
                text: money(s.cost_approve_all, 0),
              },
              { name: 'Rule', value: s.cost_rule, text: money(s.cost_rule, 0), strong: true },
              {
                name: 'Rule and analysts',
                value: s.cost_after_reviews,
                text: money(s.cost_after_reviews, 0),
              },
            ]}
          />
          <p className="text-secondary">
            The rule already chooses the lower expected cost, so a different decision can only
            raise this number, even when the analyst is right.
          </p>

          <h2>By product</h2>
          <Table responsive>
            <thead>
              <tr>
                <th>Product</th>
                <th className="number">Transactions</th>
                <th className="number">Blocked</th>
                <th className="number">Cost if all approved</th>
                <th className="number">Cost with the rule</th>
              </tr>
            </thead>
            <tbody>
              {s.products.map((p) => (
                <tr key={p.product}>
                  <td>{p.product}</td>
                  <td className="number">{p.transactions}</td>
                  <td className="number">{p.blocked}</td>
                  <td className="number">{money(p.cost_approve_all, 0)}</td>
                  <td className="number">{money(p.cost_rule, 0)}</td>
                </tr>
              ))}
            </tbody>
          </Table>
        </>
      )}
    </>
  );
}

export default SummaryPage;
