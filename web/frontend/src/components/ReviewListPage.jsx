import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Alert, Table } from 'reactstrap';
import moment from 'moment';
import { useUserContext } from '../userContext';
import { apiGet, errorMessage } from '../api';
import Decision from './Decision';

function ReviewListPage() {
  const { user } = useUserContext();
  const [reviews, setReviews] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    apiGet('reviews/')
      .then((res) => setReviews(res.data))
      .catch((err) => setError(errorMessage(err)));
  }, []);

  if (error) return <Alert color="danger">{error}</Alert>;
  if (!reviews) return <p>Loading...</p>;

  return (
    <>
      <h1>{user.role === 'manager' ? 'Reviews' : 'My reviews'}</h1>
      {reviews.length === 0 ? (
        <p>There are no reviews yet.</p>
      ) : (
        <Table responsive>
          <thead>
            <tr>
              <th>Transaction</th>
              <th>Date</th>
              <th>Analyst</th>
              <th>Rule</th>
              <th>Decision</th>
              <th>Comment</th>
            </tr>
          </thead>
          <tbody>
            {reviews.map((r) => (
              <tr key={r.id}>
                <td className="nowrap">
                  <Link to={`/transaction/${r.transaction}`}>{r.transaction_code}</Link>
                </td>
                <td className="nowrap">{moment(r.date).format('YYYY-MM-DD HH:mm')}</td>
                <td>{r.analyst_name}</td>
                <td><Decision value={r.rule_decision} /></td>
                <td><Decision value={r.decision} /></td>
                <td>{r.comment}</td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
    </>
  );
}

export default ReviewListPage;
