import { ArrowRight, FolderKanban, Activity, ListChecks, CheckCircle2, Clock, Plus } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useRequest } from '../hooks/useRequest';
import { useAuth } from '../context/AuthContext';
import { Badge, Empty, Load } from '../components/ui';

const metrics = [
  ['Total projects', 'total_projects', FolderKanban, 'violet'],
  ['Active projects', 'active_projects', Activity, 'blue'],
  ['Total tasks', 'total_tasks', ListChecks, 'slate'],
  ['Completed', 'completed_tasks', CheckCircle2, 'green'],
  ['Pending', 'pending_tasks', Clock, 'amber'],
];
export default function Dashboard() {
  const { user } = useAuth(), state = useRequest('/dashboard/stats');
  return <><div className="page-heading"><div><div className="muted text-sm">{new Date().toLocaleDateString(undefined, { weekday: 'long', month: 'long', day: 'numeric' })}</div><h1>Welcome, {user.name.split(' ')[0]}.</h1><p>Here’s what’s happening across your workspace.</p></div><Link className="primary" to="/projects"><Plus size={18}/> Manage projects</Link></div>
    <Load state={state}>{stats => <><div className="metric-grid">{metrics.map(([label, key, Icon, color]) => <article className="metric" key={key}><div className={'metric-icon ' + color}><Icon size={21}/></div><div className="metric-value">{stats[key]}</div><span>{label}</span></article>)}</div>
      <div className="dashboard-grid"><section className="panel progress-panel"><h2>Task progress</h2><p>Completed tasks across your projects</p><div className="progress-ring" style={{ '--progress': (stats.total_tasks ? stats.completed_tasks / stats.total_tasks * 100 : 0) + '%' }}><div><strong>{stats.total_tasks ? Math.round(stats.completed_tasks / stats.total_tasks * 100) : 0}%</strong><small>Completed</small></div></div><div className="legend"><span><i className="dot completed"/>{stats.completed_tasks} completed</span><span><i className="dot pending"/>{stats.pending_tasks} pending</span></div></section>
        <section className="panel"><div className="section-heading"><h2>Recent projects</h2><Link to="/projects" className="text-link">All projects <ArrowRight size={15}/></Link></div>{stats.recent_projects.length ? stats.recent_projects.map(p => <Link key={p.id} className="recent-row" to={'/projects/' + p.id}><span className="project-icon"><FolderKanban size={20}/></span><div><strong>{p.name}</strong><small>{p.description || 'Project workspace'}</small></div><ArrowRight size={17} className="muted"/></Link>) : <Empty icon={FolderKanban} title="No projects yet" detail="Create a project to get started." action={<Link className="text-link" to="/projects">Go to projects <ArrowRight size={16}/></Link>}/>}</section></div>
      <section className="panel"><div className="section-heading"><h2>Recent tasks</h2><Link to="/tasks" className="text-link">All tasks <ArrowRight size={15}/></Link></div>{stats.recent_tasks.length ? stats.recent_tasks.map(t => <Link className="recent-row" key={t.id} to={'/tasks/' + t.id}><span className="project-icon"><ListChecks size={18}/></span><div><strong>{t.title}</strong><small>{t.due_date || 'No due date'}</small></div><Badge value={t.status}/><Badge value={t.priority}/></Link>) : <Empty icon={ListChecks} title="No recent tasks" detail="Tasks from your projects will appear here."/>}</section></>}</Load></>;
}
