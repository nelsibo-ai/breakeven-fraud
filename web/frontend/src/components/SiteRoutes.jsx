import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Container } from 'reactstrap';
import { useUserContext } from '../userContext';
import Footer from './Footer';
import Header from './Header';
import LoginPage from './LoginPage';
import Message from './Message';
import ResultsPage from './ResultsPage';
import ReviewListPage from './ReviewListPage';
import SummaryPage from './SummaryPage';
import TransactionListPage from './TransactionListPage';
import TransactionPage from './TransactionPage';

function SiteRoutes() {
  const { user } = useUserContext();

  // The API checks the profile again, so this only decides what to show.
  const allow = (roles, page) => {
    if (user === undefined) return <p>Loading...</p>;
    if (user === null) return <Message text="Log in to see this page." login />;
    if (!roles.includes(user.role)) return <Message text="Your profile cannot see this page." />;
    return page;
  };

  return (
    <BrowserRouter>
      <Header />
      <Container tag="main" className="page">
        <Routes>
          <Route path="/" element={<ResultsPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/transactions"
            element={allow(['analyst', 'manager'], <TransactionListPage />)}
          />
          <Route
            path="/transaction/:id"
            element={allow(['analyst', 'manager'], <TransactionPage />)}
          />
          <Route path="/reviews" element={allow(['analyst', 'manager'], <ReviewListPage />)} />
          <Route path="/summary" element={allow(['manager'], <SummaryPage />)} />
          <Route path="*" element={<Message text="This page does not exist." />} />
        </Routes>
      </Container>
      <Footer />
    </BrowserRouter>
  );
}

export default SiteRoutes;
