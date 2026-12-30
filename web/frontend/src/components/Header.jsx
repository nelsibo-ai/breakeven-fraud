import { NavLink, useNavigate } from 'react-router-dom';
import { Button, Container } from 'reactstrap';
import { useUserContext } from '../userContext';
import { apiPost, errorMessage } from '../api';
import Logo from './Logo';

function Header() {
  const { user, setUser } = useUserContext();
  const navigate = useNavigate();

  const handleLogout = () => {
    apiPost('logout/')
      .then(() => {
        setUser(null);
        navigate('/');
      })
      .catch((err) => alert(errorMessage(err)));
  };

  return (
    <header className="site-header">
      <Container className="d-flex flex-wrap align-items-center gap-3">
        <span className="site-name notranslate" translate="no"><Logo />Breakeven</span>
        <nav className="d-flex flex-wrap gap-3" aria-label="Main">
          <NavLink to="/" end>Results</NavLink>
          {user?.role && <NavLink to="/transactions">Transactions</NavLink>}
          {user?.role && (
            <NavLink to="/reviews">{user.role === 'manager' ? 'Reviews' : 'My reviews'}</NavLink>
          )}
          {user?.role === 'manager' && <NavLink to="/summary">Costs</NavLink>}
        </nav>
        <div className="ms-auto d-flex align-items-center gap-3">
          {user && <span>{user.username}, {user.role || 'no profile'}</span>}
          {user && <Button size="sm" color="light" outline onClick={handleLogout}>Log out</Button>}
          {user === null && <NavLink to="/login">Log in</NavLink>}
        </div>
      </Container>
    </header>
  );
}

export default Header;
