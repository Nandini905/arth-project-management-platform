import { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../services/api';

const AuthContext = createContext(null);
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(!!sessionStorage.getItem('orbit_token'));
  useEffect(() => {
    const expired = () => { setUser(null); setLoading(false); };
    window.addEventListener('session-expired', expired);
    if (sessionStorage.getItem('orbit_token')) {
      api.get('/auth/me').then(setUser).catch(expired).finally(() => setLoading(false));
    }
    return () => window.removeEventListener('session-expired', expired);
  }, []);
  async function login(credentials) {
    const { user, access_token } = await api.post('/auth/login', credentials);
    sessionStorage.setItem('orbit_token', access_token);
    setUser(user);
  }
  async function logout() {
    try { await api.post('/auth/logout'); }
    finally { sessionStorage.removeItem('orbit_token'); setUser(null); }
  }
  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>;
}
export const useAuth = () => useContext(AuthContext);
