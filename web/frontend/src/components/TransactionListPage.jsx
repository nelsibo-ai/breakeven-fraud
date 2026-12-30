import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Alert, Button, Input, Label, Table } from 'reactstrap';
import moment from 'moment';
import { apiGet, errorMessage } from '../api';
import { money, percent } from '../format';
import Decision from './Decision';
import DecisionPlot from './DecisionPlot';
import RiskScale from './RiskScale';

const PAGE_SIZE = 20;

function TransactionListPage() {
  const [transactions, setTransactions] = useState(null);
  const [error, setError] = useState('');
  const [rule, setRule] = useState('block');
  const [review, setReview] = useState('all');
  const [risk, setRisk] = useState('all');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const navigate = useNavigate();

  useEffect(() => {
    apiGet('transactions/')
      .then((res) => setTransactions(res.data))
      .catch((err) => setError(errorMessage(err)));
  }, []);

  if (error) return <Alert color="danger">{error}</Alert>;
  if (!transactions) return <p>Loading...</p>;

  const chosen = transactions.filter((t) => {
    if (rule !== 'all' && t.rule_decision !== rule) return false;
    if (risk !== 'all' && t.risk_level !== risk) return false;
    if (review === 'done' && !t.reviewed_decision) return false;
    if (review === 'missing' && t.reviewed_decision) return false;
    return t.code.toLowerCase().includes(search.trim().toLowerCase());
  });
  const pages = Math.max(1, Math.ceil(chosen.length / PAGE_SIZE));
  const visible = chosen.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const points = chosen.map((t) => ({
    id: t.id,
    code: t.code,
    amount: Number(t.amount),
    probability: t.probability,
  }));
  // The largest amount of all of them, so that the axis stays still when a filter changes.
  const maxAmount = Math.max(...transactions.map((t) => Number(t.amount)));

  // A new filter always starts on the first page.
  const change = (setValue) => (e) => {
    setValue(e.target.value);
    setPage(1);
  };

  return (
    <>
      <h1>Transactions</h1>
      <p>Synthetic data.</p>

      <div className="filters">
        <div>
          <Label for="rule">Rule</Label>
          <Input id="rule" type="select" value={rule} onChange={change(setRule)}>
            <option value="block">Block</option>
            <option value="approve">Approve</option>
            <option value="all">All</option>
          </Input>
        </div>
        <div>
          <Label for="risk">Risk</Label>
          <Input id="risk" type="select" value={risk} onChange={change(setRisk)}>
            <option value="all">All</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </Input>
        </div>
        <div>
          <Label for="review">Review</Label>
          <Input id="review" type="select" value={review} onChange={change(setReview)}>
            <option value="all">All</option>
            <option value="missing">Not reviewed</option>
            <option value="done">Reviewed</option>
          </Input>
        </div>
        <div>
          <Label for="search">Code</Label>
          <Input id="search" type="search" value={search} onChange={change(setSearch)} />
        </div>
      </div>

      <p aria-live="polite">{`${chosen.length} of ${transactions.length} transactions`}</p>
      <DecisionPlot
        points={points}
        maxAmount={maxAmount}
        onChoose={(p) => navigate(`/transaction/${p.id}`)}
        label="The transactions of the table below, by amount and fraud probability, with the threshold of the rule."
      />
      <Table responsive hover>
        <thead>
          <tr>
            <th>Code</th>
            <th>Date</th>
            <th>Product</th>
            <th className="number">Amount</th>
            <th className="number">Probability</th>
            <th className="number">Threshold</th>
            <th>Risk</th>
            <th>Rule</th>
            <th>Analyst</th>
          </tr>
        </thead>
        <tbody>
          {visible.map((t) => (
            <tr key={t.id}>
              <td className="nowrap"><Link to={`/transaction/${t.id}`}>{t.code}</Link></td>
              <td className="nowrap">{moment(t.date).format('YYYY-MM-DD HH:mm')}</td>
              <td>{t.product}</td>
              <td className="number">{money(t.amount)}</td>
              <td className="number">
                {percent(t.probability)}
                <RiskScale probability={t.probability} threshold={t.threshold} />
              </td>
              <td className="number">{percent(t.threshold)}</td>
              <td className="capital">{t.risk_level}</td>
              <td><Decision value={t.rule_decision} /></td>
              <td><Decision value={t.reviewed_decision} /></td>
            </tr>
          ))}
        </tbody>
      </Table>

      {pages > 1 && (
        <div className="d-flex align-items-center gap-3">
          <Button size="sm" outline disabled={page === 1} onClick={() => setPage(page - 1)}>
            Previous
          </Button>
          <span>{`Page ${page} of ${pages}`}</span>
          <Button size="sm" outline disabled={page === pages} onClick={() => setPage(page + 1)}>
            Next
          </Button>
        </div>
      )}
    </>
  );
}

export default TransactionListPage;
