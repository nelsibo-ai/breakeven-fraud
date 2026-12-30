import UserProvider from './components/UserProvider';
import SiteRoutes from './components/SiteRoutes';

function App() {
  return (
    <UserProvider>
      <SiteRoutes />
    </UserProvider>
  );
}

export default App;
