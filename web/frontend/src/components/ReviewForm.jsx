import { useState } from 'react';
import { Alert, Button, Form, FormGroup, Input, Label } from 'reactstrap';
import { apiDelete, apiPost, apiPut, errorMessage } from '../api';

function ReviewForm({ transaction, onChange }) {
  const review = transaction.review;
  const [decision, setDecision] = useState(review?.decision || transaction.rule_decision);
  const [comment, setComment] = useState(review?.comment || '');
  const [error, setError] = useState('');
  const changesRule = decision !== transaction.rule_decision;

  const handleSubmit = (e) => {
    e.preventDefault();
    const data = { transaction: transaction.id, decision, comment };
    const request = review ? apiPut(`review/${review.id}`, data) : apiPost('reviews/', data);
    request.then(() => onChange()).catch((err) => setError(errorMessage(err)));
  };

  const handleDelete = () => {
    if (window.confirm('Delete this review?')) {
      apiDelete(`review/${review.id}`)
        .then(() => onChange())
        .catch((err) => setError(errorMessage(err)));
    }
  };

  return (
    <Form onSubmit={handleSubmit} className="narrow">
      {error && <Alert color="danger">{error}</Alert>}
      <FormGroup tag="fieldset">
        <legend>Your decision</legend>
        <FormGroup check inline>
          <Input
            type="radio"
            name="decision"
            id="approve"
            checked={decision === 'approve'}
            onChange={() => setDecision('approve')}
          />
          <Label check for="approve">Approve</Label>
        </FormGroup>
        <FormGroup check inline>
          <Input
            type="radio"
            name="decision"
            id="block"
            checked={decision === 'block'}
            onChange={() => setDecision('block')}
          />
          <Label check for="block">Block</Label>
        </FormGroup>
      </FormGroup>
      <FormGroup>
        <Label for="comment">
          {changesRule ? 'Reason for not following the rule (required)' : 'Comment (optional)'}
        </Label>
        <Input
          id="comment"
          type="textarea"
          maxLength={300}
          required={changesRule}
          value={comment}
          onChange={(e) => setComment(e.target.value)}
        />
      </FormGroup>
      <Button color="primary" type="submit" className="me-2">
        {review ? 'Save changes' : 'Save review'}
      </Button>
      {review && <Button color="danger" outline onClick={handleDelete}>Delete review</Button>}
    </Form>
  );
}

export default ReviewForm;
