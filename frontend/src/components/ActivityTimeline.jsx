import { useState } from 'react';
import { Clock3 } from 'lucide-react';
import { useRequest } from '../hooks/useRequest';
import { Avatar, Empty, Load } from './ui';

export default function ActivityTimeline({ projectId, taskId, revision = 0 }) {
  const [before, setBefore] = useState(null);
  const query = new URLSearchParams({ limit: 30 });
  if (before) query.set('before', before);
  if (taskId) query.set('task_id', taskId);
  const state = useRequest('/projects/' + projectId + '/activity?' + query, revision);
  return <section className="panel"><h2>Activity timeline</h2><Load state={state}>{data => <>{data.items.length ? data.items.map(item => <div className="member-row" key={item.id}><Avatar name={item.actor_name}/><div className="grow min-w-0"><strong>{item.actor_name} · {item.action.replaceAll('.', ' ')}</strong><small>{item.details.title || item.details.name || item.details.member_name || item.details.filename || ''}</small><small>{new Date(item.created_at).toLocaleString()}</small></div>{item.details.status && <small>{item.details.status}</small>}</div>) : <Empty icon={Clock3} title="No activity yet" detail="Project changes will appear here."/>}<div className="button-row mt-3">{before && <button className="secondary" onClick={() => setBefore(null)}>Most recent</button>}{data.next_before && <button className="secondary" onClick={() => setBefore(data.next_before)}>Older activity</button>}</div></>}</Load></section>;
}
