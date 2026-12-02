import { useEffect, useState } from 'react';
import { api } from '../services/api';

export function useRequest(path, revision = 0) {
  const [liveRevision, setLiveRevision] = useState(0);
  useEffect(() => {
    const update = () => setLiveRevision(v => v + 1);
    window.addEventListener('workspace-updated', update);
    return () => window.removeEventListener('workspace-updated', update);
  }, []);
  const key = path + ':' + revision + ':' + liveRevision;
  const [state, setState] = useState({});
  useEffect(() => {
    const controller = new AbortController();
    api.get(path, { signal: controller.signal }).then(data => setState({ key, path, data }))
      .catch(error => { if (!controller.signal.aborted) setState({ key, path, error: error.message }); });
    return () => controller.abort();
  }, [key, path]);
  return state.key === key || (state.path === path && state.data !== undefined) ? state : {};
}
