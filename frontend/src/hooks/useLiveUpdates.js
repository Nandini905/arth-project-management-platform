import { useEffect, useState } from 'react';
import { refreshSession, clearSession } from '../services/api';

export function useLiveUpdates() {
  const [connected, setConnected] = useState(false);
  useEffect(() => {
    let socket, timer, stopped = false;
    function connect() {
      if (stopped || !sessionStorage.getItem('orbit_token')) return;
      const endpoint = new URL(import.meta.env.VITE_API_BASE || '/api', location.origin);
      endpoint.protocol = endpoint.protocol === 'https:' ? 'wss:' : 'ws:';
      endpoint.pathname = endpoint.pathname.replace(/\/$/, '') + '/live';
      socket = new WebSocket(endpoint);
      const current = socket;
      current.onopen = () => current.send(sessionStorage.getItem('orbit_token'));
      current.onmessage = event => {
        const data = JSON.parse(event.data);
        if (data.type === 'ready') { setConnected(true); window.dispatchEvent(new Event('workspace-updated')); }
        if (data.type === 'workspace.updated') window.dispatchEvent(new Event('workspace-updated'));
      };
      current.onclose = async event => {
        if (stopped || current !== socket) return;
        setConnected(false);
        if (event.code === 1008) {
          try { await refreshSession(); } catch { clearSession(); }
        } else timer = setTimeout(connect, 3000);
      };
    }
    function reconnect() {
      clearTimeout(timer);
      if (socket) { socket.onclose = null; socket.close(); }
      connect();
    }
    window.addEventListener('session-refreshed', reconnect);
    connect();
    return () => {
      stopped = true; clearTimeout(timer);
      window.removeEventListener('session-refreshed', reconnect);
      if (socket) { socket.onclose = null; socket.close(); }
    };
  }, []);
  return connected;
}
