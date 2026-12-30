import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Button, Form, FormGroup, Input, Label } from 'reactstrap';
import { useUserContext } from '../userContext';
import { apiPost, errorMessage } from '../api';

function LoginPage() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const { user, setUser } = useUserContext();
  const navigate = useNavigate();

  const handleSubmit = (e) => {
    e.preventDefault();
    apiPost('login/', { username, password })
      .then((res) => {
        setUser(res.data);
        navigate(res.data.role === 'manager' ? '/summary' : '/transactions');
      })
      .catch((err) => setError(errorMessage(err)));
  };

  if (user) return <p>You are logged in as {user.username}. Log out to change the account.</p>;

  return (
    <Form onSubmit={handleSubmit} className="narrow">
      <h1>Log in</h1>
      {error && <Alert color="danger">{error}</Alert>}
      <FormGroup>
        <Label for="username">Username</Label>
        <Input
          id="username"
          autoComplete="username"
          required
          value={username}
          onChange={(e) => setUsername(e.target.value)}
        />
      </FormGroup>
      <FormGroup>
        <Label for="password">Password</Label>
        <Input
          id="password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
      </FormGroup>
      <Button color="primary" type="submit">Log in</Button>
      <p className="mt-3 text-secondary">Accounts are created by the administrator.</p>
    </Form>
  );
}

export default LoginPage;
