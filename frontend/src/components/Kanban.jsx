import { useState } from 'react';
import { Link } from 'react-router-dom';
import { GripVertical } from 'lucide-react';
import { api } from '../services/api';
import { Badge, Avatar } from './ui';

export default function Kanban({ items, statuses, onChanged }) {
  const [dragging, setDragging] = useState(null);
  const [target, setTarget] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function move(id, status) {
    const task = items.find(item => item.id === id);
    if (busy || !task?.permissions?.['task:update'] || task.status === status) return;
    setBusy(true); setError('');
    try { await api.patch('/tasks/' + id, { status }); onChanged(); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return <>{error && <p role="alert" className="notice error m-3">{error}</p>}<div className="kanban">
    {statuses.map(status => <section key={status} className={'kanban-column ' + (target === status ? 'drop-target' : '')}
      onDragOver={event => { if (dragging !== null && !busy) { event.preventDefault(); setTarget(status); } }}
      onDragLeave={event => { if (!event.currentTarget.contains(event.relatedTarget)) setTarget(null); }}
      onDrop={event => { event.preventDefault(); setTarget(null); const id = dragging; setDragging(null); if (id !== null) move(id, status); }}>
      <div className="flex items-center justify-between mb-3"><Badge value={status}/><span className="muted text-xs">{items.filter(item => item.status === status).length}</span></div>
      {items.filter(item => item.status === status).map(task => <article key={task.id} className="kanban-card"
        draggable={!busy && !!task.permissions?.['task:update']} onDragStart={event => { event.dataTransfer.setData('text/plain', String(task.id)); setDragging(task.id); }}
        onDragEnd={() => { setDragging(null); setTarget(null); }}>
        <div className="flex items-center gap-2">{task.permissions?.['task:update'] && <GripVertical size={16} className="muted"/>}<Link to={'/tasks/' + task.id} className="font-semibold text-sm hover:text-violet-600">{task.title}</Link></div>
        <p className="muted text-xs mt-2">{task.description || 'No description'}</p>
        <div className="flex flex-wrap items-center gap-2 justify-between mt-3"><Badge value={task.priority}/><small>{task.due_date || 'No due date'}</small></div>
        <div className="flex items-center gap-2 mt-3">{task.assignee && <Avatar name={task.assignee}/>}<small>{task.assignee || 'Unassigned'}</small></div>
        {task.permissions?.['task:update'] && <select aria-label={'Move ' + task.title} className="mt-3" value={task.status} disabled={busy} onChange={e => move(task.id, e.target.value)}>{statuses.map(value => <option key={value}>{value}</option>)}</select>}
      </article>)}
      {!items.some(item => item.status === status) && <p className="text-xs text-slate-400 p-3">No tasks on this page.</p>}
    </section>)}
  </div></>;
}
