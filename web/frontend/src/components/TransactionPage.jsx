import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Alert } from 'reactstrap';
import moment from 'moment';
import { useUserContext } from '../userContext';
import { apiGet, errorMessage } from '../api';
import { money, percent } from '../format';
import CostLedger from './CostLedger';
import Decision from './Decision';
import DecisionPlot from './DecisionPlot';
import ReviewForm from './ReviewForm';

function TransactionPage() {
  const { id } = useParams();
  const { user } = useUserContext();
  const [transaction, setTransaction] = useState(null);
  const [error, setError] = useState('');

  const loadTransaction = useCallback(() => {
    apiGet(`transaction/${id}`)
      .then((res) => setTransaction(res.data))
      .catch((err) => {
        const missing = err.response?.status === 404;
        setError(missing ? 'This transaction does not exist.' : errorMessage(err));
      });
  }, [id]);

  useEffect(() => {
    loadTransaction();
  }, [loadTransaction]);

  if (error) return <Alert color="danger">{error}</Alert>;
  if (!transaction) return <p>Loading...</p>;

  const t = transaction;
  const review = t.review;
  const canWrite = user.role === 'analyst' && (!review || review.analyst_name === user.username);

  return (
    <>
      <p><Link to="/transactions">Back to the transactions</Link></p>
      <h1>{t.code}</h1>
      <p>
        {money(t.amount)} in {t.product} on {moment(t.date).format('YYYY-MM-DD HH:mm')}, with
        a {t.card_type} card. Device: {t.device}.
      </p>

      <h2>What the rule says</h2>
      <p>
        The fraud probability is {percent(t.probability)}. For {money(t.amount)} the threshold
        is {percent(t.threshold)}, so the decision of the rule is{' '}
        <Decision value={t.rule_decision} />.
      </p>
      <p>
        The risk level is {t.risk_level}: approving it has an expected loss of{' '}
        {money(t.cost_if_approved)}. Below $5 the level is low and from $20 it is high. The level
        does not change the decision.
      </p>
      <div className="plot-and-costs">
        <DecisionPlot
          points={[{ amount: Number(t.amount), probability: t.probability }]}
          maxAmount={Number(t.amount)}
          label={`Threshold of the rule for each amount. The decision for ${t.code} is ${t.rule_decision}.`}
        />
        <CostLedger
          approve={t.cost_if_approved}
          block={t.cost_if_blocked}
          decision={t.rule_decision}
        />
      </div>

      <h2>Review</h2>
      {review && (
        <p key={review.date}>
          Decision of {review.analyst_name}: <Decision value={review.decision} /> on{' '}
          {moment(review.date).format('YYYY-MM-DD HH:mm')}.
          {review.comment && ` Comment: ${review.comment}`}
        </p>
      )}
      {!review && !canWrite && <p>No analyst has reviewed this transaction.</p>}
      {canWrite && (
        <ReviewForm key={review?.date || 'new'} transaction={t} onChange={loadTransaction} />
      )}
    </>
  );
}

export default TransactionPage;
