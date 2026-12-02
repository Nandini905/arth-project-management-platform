import { useState } from 'react';
import { ChevronLeft, ChevronRight, ClipboardList, Search } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useRequest } from '../hooks/useRequest';
import { Badge, Empty, Load, Avatar } from './ui';
import Kanban from './Kanban';

export const statuses = ['Todo', 'In Progress', 'Completed'];
export const priorities = ['Low', 'Medium', 'High'];
export default function TaskList({ projectId, revision = 0 }) {
  const [filters, setFilters] = useState({ search: '', status: '', priority: '', page: 1 });
  const [view, setView] = useState('list'), [localRevision, setLocalRevision] = useState(0);
  const params = new URLSearchParams({ page: filters.page, limit: 10 });
  for (const field of ['search', 'status', 'priority']) if (filters[field]) params.set(field, filters[field]);
  const path = projectId ? '/projects/' + projectId + '/tasks' : '/tasks';
  const state = useRequest(path + '?' + params, revision + ':' + localRevision);
  function change(key, value) { setFilters(old => ({ ...old, [key]: value, page: 1 })); }
  return <section className="table-panel"><div className="toolbar task-toolbar"><div className="search-box"><Search size={17}/><input aria-label="Search tasks" placeholder="Search tasks…" value={filters.search} onChange={e => change('search', e.target.value)}/></div>
    <select aria-label="Filter by status" value={filters.status} onChange={e => change('status', e.target.value)}><option value="">All statuses</option>{statuses.map(x => <option key={x}>{x}</option>)}</select>
    <select aria-label="Filter by priority" value={filters.priority} onChange={e => change('priority', e.target.value)}><option value="">All priorities</option>{priorities.map(x => <option key={x}>{x}</option>)}</select><div className="button-row"><button className={view === 'list' ? 'primary' : 'secondary'} onClick={() => setView('list')}>List</button><button className={view === 'board' ? 'primary' : 'secondary'} onClick={() => setView('board')}>Board</button></div></div>
    <Load state={state}>{page => <>{view === 'board' ? <Kanban items={page.items} statuses={statuses} onChanged={() => setLocalRevision(v => v + 1)}/> : page.items.length ? <div className="table-scroll"><table><thead><tr><th>Task name</th><th>Status</th><th>Priority</th><th>Assignee</th><th>Due date</th></tr></thead><tbody>{page.items.map(t => <tr key={t.id}><td><Link to={'/tasks/' + t.id}>{t.title}</Link><small>#{t.id}</small></td><td><Badge value={t.status}/></td><td><Badge value={t.priority}/></td><td><span className="inline-flex items-center gap-2">{t.assignee && <Avatar name={t.assignee}/>} {t.assignee || 'Unassigned'}</span></td><td>{t.due_date || '—'}</td></tr>)}</tbody></table></div> : <Empty icon={ClipboardList} title={filters.search || filters.status || filters.priority ? 'No matching tasks' : 'No tasks yet'} detail="Tasks will appear here as your project progresses."/>}
      <div className="pagination"><small>{page.total} tasks · Page {page.page} of {Math.max(page.total_pages, 1)}</small><div><button aria-label="Previous page" className="icon-button" disabled={filters.page <= 1} onClick={() => setFilters(f => ({ ...f, page: f.page - 1 }))}><ChevronLeft size={18}/></button><button aria-label="Next page" className="icon-button" disabled={filters.page >= page.total_pages} onClick={() => setFilters(f => ({ ...f, page: f.page + 1 }))}><ChevronRight size={18}/></button></div></div></>}</Load>
  </section>;
}
