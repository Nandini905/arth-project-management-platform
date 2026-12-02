import axios from 'axios';

export const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE || '/api' });
const refreshClient = axios.create({ baseURL: api.defaults.baseURL });
let refreshPromise = null;

export function saveSession(data) {
  sessionStorage.setItem('orbit_token', data.access_token);
  sessionStorage.setItem('orbit_refresh', data.refresh_token);
  window.dispatchEvent(new Event('session-refreshed'));
}

export function clearSession() {
  sessionStorage.removeItem('orbit_token');
  sessionStorage.removeItem('orbit_refresh');
  window.dispatchEvent(new Event('session-expired'));
}

export async function refreshSession() {
  if (!refreshPromise) {
    const token = sessionStorage.getItem('orbit_refresh');
    if (!token) throw new Error('Please sign in again.');
    refreshPromise = refreshClient.post('/auth/refresh', { refresh_token: token })
      .then(response => { if (sessionStorage.getItem('orbit_refresh') !== token) throw new Error('Session changed.'); saveSession(response.data.data); return response.data.data; })
      .finally(() => { refreshPromise = null; });
  }
  return refreshPromise;
}
api.interceptors.request.use(config => {
  const token = sessionStorage.getItem('orbit_token');
  if (token) config.headers.Authorization = 'Bearer ' + token;
  return config;
});
api.interceptors.response.use(response => response.config.responseType === 'blob' ? response.data : response.data?.data, async error => {
  if (error.response?.status === 401 && sessionStorage.getItem('orbit_token') && !error.config.url.startsWith('/auth/login')) {
    if (!error.config.retried) {
      error.config.retried = true;
      try {
        const current = sessionStorage.getItem('orbit_token');
        if (error.config.headers.Authorization === 'Bearer ' + current) await refreshSession();
        return api.request(error.config);
      } catch { clearSession(); }
    } else {
      clearSession();
    }
  }
  const payload = error.response?.data;
  return Promise.reject(new Error(payload?.errors?.map(e => e.message).join(' ') || payload?.message || 'Unable to reach the service. Please try again.'));
});
