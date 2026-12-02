import { useEffect, useState } from 'react';
import { api } from '../services/api';

export function useRequest(path, revision = 0) {
  const key = path + ':' + revision;
  const [state, setState] = useState({});
  useEffect(() => {
    const controller = new AbortController();
    api.get(path, { signal: controller.signal }).then(data => setState({ key, data }))
      .catch(error => { if (!controller.signal.aborted) setState({ key, error: error.message }); });
    return () => controller.abort();
  }, [key, path]);
  return state.key === key ? state : {};
}
