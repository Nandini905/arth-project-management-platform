import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Plus, Settings2, UserPlus, Users, FolderKanban } from 'lucide-react';
import { useRequest } from '../hooks/useRequest';
import { api } from '../services/api';
import { Action, Avatar, Form, Load, Modal, Toast } from '../components/ui';
import { ProjectFields } from './Projects';
import TaskFields, { taskPayload } from '../components/TaskFields';
import TaskList from '../components/TaskList';
import ActivityTimeline from '../components/ActivityTimeline';

export default function ProjectDetail() {
  const { id } = useParams(), navigate = useNavigate();
  const [revision, setRevision] = useState(0), [modal, setModal] = useState(''), [tab, setTab] = useState('tasks'), [message, setMessage] = useState('');
  const state = useRequest('/projects/' + id, revision), roster = useRequest('/projects/' + id + '/members', revision);
  function saved(text) { setMessage(text); setRevision(v => v + 1); setModal(''); }
  return <><Link to="/projects" className="back"><ArrowLeft size={16}/> All projects</Link>
    <Load state={state}>{project => <><div className="page-heading"><div className="project-heading"><span className="project-icon large"><FolderKanban size={28}/></span><div><h1>{project.name}</h1><p>{project.description || 'No description added.'}</p></div></div><div className="button-row">{project.permissions['project:update'] && <button className="secondary" onClick={() => setModal('settings')}><Settings2 size={17}/> Settings</button>}<button className="primary" onClick={() => setModal('task')}><Plus size={18}/> New task</button></div></div>
      <Load state={roster}>{members => <><div className="project-summary"><div className="inline-flex items-center gap-2"><Users size={18}/><strong>{members.length}</strong> team members</div><div className="flex -space-x-2">{members.slice(0, 6).map(m => <Avatar key={m.id} name={m.name}/>)}</div></div>
        <div className="tabs"><button className={tab === 'tasks' ? 'selected' : ''} onClick={() => setTab('tasks')}>Tasks</button><button className={tab === 'members' ? 'selected' : ''} onClick={() => setTab('members')}>Members <span>{members.length}</span></button><button className={tab === 'activity' ? 'selected' : ''} onClick={() => setTab('activity')}>Activity</button></div>
        {tab === 'tasks' ? <TaskList projectId={id} revision={revision}/> : tab === 'activity' ? <ActivityTimeline projectId={id} revision={revision}/> : <section className="panel"><div className="section-heading"><h2>Project members</h2>{project.permissions['project:manage_members'] && <button className="primary" onClick={() => setModal('member')}><UserPlus size={16}/> Add member</button>}</div>{members.map(m => <div className="member-row" key={m.id}><Avatar name={m.name}/><div className="grow"><strong>{m.name}</strong><small>{m.email}</small></div>{m.id === project.owner_id ? <span className="badge">Owner</span> : project.permissions['project:manage_members'] && <Action confirm={'Remove ' + m.name + ' from the project? Assigned tasks will be unassigned and completed tasks reopened.'} run={async () => { await api.delete('/projects/' + id + '/members/' + m.id); saved('Member removed.'); }}>Remove</Action>}</div>)}</section>}
        {modal === 'task' && <Modal title="Create task" onClose={() => setModal('')}><Form label="Create task" onSubmit={values => api.post('/projects/' + id + '/tasks', taskPayload(values))} onDone={() => saved('Task created.')}><TaskFields members={members}/></Form></Modal>}
        {modal === 'member' && <Modal title="Add a project member" onClose={() => setModal('')}><Form label="Add member" onSubmit={values => api.post('/projects/' + id + '/members', values)} onDone={() => saved('Member added.')}><label>Registered email address<input name="email" type="email" placeholder="teammate@example.com" required/></label></Form></Modal>}
        {modal === 'settings' && <Modal title="Project settings" onClose={() => setModal('')}><Form onSubmit={values => api.put('/projects/' + id, values)} onDone={() => saved('Project updated.')}><ProjectFields project={project}/></Form><div className="danger-zone"><p>Deleting a project also deletes its tasks and memberships.</p><Action className="danger" confirm="Permanently delete this project?" run={async () => { await api.delete('/projects/' + id); navigate('/projects'); }}>Delete project</Action></div></Modal>}
      </>}</Load></>}</Load><Toast message={message} clear={() => setMessage('')}/></>;
}
