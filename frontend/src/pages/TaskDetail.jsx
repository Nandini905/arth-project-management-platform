import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Pencil, CalendarDays, UserRound, Flag } from 'lucide-react';
import { useRequest } from '../hooks/useRequest';
import { api } from '../services/api';
import { Action, Avatar, Badge, Form, Load, Modal, Toast } from '../components/ui';
import TaskFields, { taskPayload } from '../components/TaskFields';
import { statuses } from '../components/TaskList';
import ActivityTimeline from '../components/ActivityTimeline';
import Attachments from '../components/Attachments';

export default function TaskDetail() {
  const { id } = useParams(), [revision, setRevision] = useState(0);
  const state = useRequest('/tasks/' + id, revision);
  return <Load state={state}>{task => <TaskContent key={task.id} task={task} revision={revision} refresh={() => setRevision(v => v + 1)}/>}</Load>;
}

function TaskContent({ task, refresh, revision }) {
  const roster = useRequest('/projects/' + task.project_id + '/members', revision), navigate = useNavigate();
  const [modal, setModal] = useState(false), [message, setMessage] = useState('');
  const editable = task.permissions['task:update'];
  return <><Link to={'/projects/' + task.project_id} className="back"><ArrowLeft size={16}/> Back to project</Link><div className="page-heading"><div><small className="muted">Task #{task.id}</small><h1>{task.title}</h1><div className="button-row"><Badge value={task.status}/><Badge value={task.priority}/></div></div>{editable && <button className="primary" onClick={() => setModal(true)}><Pencil size={17}/> Edit task</button>}</div>
    <Load state={roster}>{members => <><div className="detail-grid"><section className="panel"><h2>Description</h2><p className="task-description">{task.description || 'No description yet.'}</p><hr/><h2>Activity</h2><div className="member-row"><Avatar name={task.creator}/><div><strong>{task.creator}</strong><small>Created {new Date(task.created_at).toLocaleString()}</small></div></div><small className="muted">Last updated {new Date(task.updated_at).toLocaleString()}</small></section>
      <section className="panel properties"><h2>Task details</h2><div><Flag size={17}/> Priority <Badge value={task.priority}/></div><div><UserRound size={17}/> Assignee <strong>{members.find(m => m.id === task.assignee_id)?.name || 'Unassigned'}</strong></div><div><CalendarDays size={17}/> Due date <strong>{task.due_date || 'Not set'}</strong></div>
      {editable && <Form key={task.status} label="Update status" onSubmit={values => api.patch('/tasks/' + task.id, values)} onDone={() => { setMessage('Status updated.'); refresh(); }}><label>Status<select aria-label="Status" name="status" defaultValue={task.status}>{statuses.map(s => <option key={s}>{s}</option>)}</select></label></Form>}
      {task.permissions['task:delete'] && <Action className="danger" confirm="Permanently delete this task?" run={async () => { await api.delete('/tasks/' + task.id); navigate('/projects/' + task.project_id); }}>Delete task</Action>}</section></div>
      <div className="grid gap-5 mt-6"><Attachments taskId={task.id} editable={task.permissions['attachment:manage']}/><ActivityTimeline projectId={task.project_id} taskId={task.id} revision={revision}/></div>
      {modal && <Modal title="Edit task" onClose={() => setModal(false)}><Form onSubmit={values => api.put('/tasks/' + task.id, taskPayload(values))} onDone={() => { setModal(false); setMessage('Task updated.'); refresh(); }}><TaskFields members={members} task={task}/></Form></Modal>}</>}</Load>
    <Toast message={message} clear={() => setMessage('')}/></>;
}
