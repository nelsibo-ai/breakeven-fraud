import { useEffect, useState } from 'react';
import { UserContext } from '../userContext';
import { apiGet } from '../api';

// user is undefined while the session is being checked and null when nobody is logged in.
function UserProvider({ children }) {
  const [user, setUser] = useState(undefined);

  useEffect(() => {
    apiGet('user/')
      .then((res) => setUser(res.data))
      .catch(() => setUser(null));
  }, []);

  return <UserContext.Provider value={{ user, setUser }}>{children}</UserContext.Provider>;
}

export default UserProvider;
