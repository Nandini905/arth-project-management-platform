import { priorities, statuses } from './TaskList';

export function taskPayload(values) {
  return { ...values, assignee_id: values.assignee_id ? Number(values.assignee_id) : null, due_date: values.due_date || null };
}

export default function TaskFields({ members, task = {} }) {
  return <><label>Task title<input required name="title" maxLength={180} defaultValue={task.title} placeholder="What needs to be done?"/></label><label>Description<textarea name="description" maxLength={10000} defaultValue={task.description} placeholder="Add details…"/></label><div className="form-grid"><label>Status<select name="status" defaultValue={task.status || 'Todo'}>{statuses.map(x => <option key={x}>{x}</option>)}</select></label><label>Priority<select name="priority" defaultValue={task.priority || 'Medium'}>{priorities.map(x => <option key={x}>{x}</option>)}</select></label><label>Assignee<select name="assignee_id" defaultValue={task.assignee_id || ''}><option value="">Unassigned</option>{members.map(m => <option value={m.id} key={m.id}>{m.name}</option>)}</select></label><label>Due date<input type="date" name="due_date" defaultValue={task.due_date || ''}/></label></div></>;
}
