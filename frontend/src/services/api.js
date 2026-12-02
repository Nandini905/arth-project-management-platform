import axios from 'axios';

export const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE || '/api' });
api.interceptors.request.use(config => {
  const token = sessionStorage.getItem('orbit_token');
  if (token) config.headers.Authorization = 'Bearer ' + token;
  return config;
});
api.interceptors.response.use(response => response.data?.data, error => {
  if (error.response?.status === 401 && sessionStorage.getItem('orbit_token')) {
    sessionStorage.removeItem('orbit_token');
    window.dispatchEvent(new Event('session-expired'));
  }
  const payload = error.response?.data;
  return Promise.reject(new Error(payload?.errors?.map(e => e.message).join(' ') || payload?.message || 'Unable to reach the service. Please try again.'));
});
