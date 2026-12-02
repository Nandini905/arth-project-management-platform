import { useState } from 'react';
import { Download, Paperclip } from 'lucide-react';
import { api } from '../services/api';
import { useRequest } from '../hooks/useRequest';
import { Action, Form, Load } from './ui';

export default function Attachments({ taskId, editable }) {
  const [revision, setRevision] = useState(0);
  const path = '/tasks/' + taskId + '/attachments';
  const state = useRequest(path, revision);
  function refresh() { setRevision(v => v + 1); }
  async function download(item) {
    const blob = await api.get(path + '/' + item.id + '/download', { responseType: 'blob' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url; link.download = item.filename; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <section className="panel"><h2>Attachments</h2>
    {editable && <Form label="Upload file" onSubmit={({ file }) => {
      if (!file.size || file.size > 5 * 1024 * 1024) throw new Error('Choose a file up to 5 MiB.');
      const form = new FormData(); form.append('file', file); return api.post(path, form);
    }} onDone={refresh}><label>Choose file (max 5 MiB)<input type="file" name="file" required/></label></Form>}
    <Load state={state}>{items => items.length ? items.map(item => <div className="member-row" key={item.id}><Paperclip size={18}/><div className="grow min-w-0"><strong className="break-all">{item.filename}</strong><small>{Math.ceil(item.size / 1024)} KB</small></div><Action run={() => download(item)}><Download size={16}/> Download</Action>{editable && <Action confirm="Remove this attachment?" run={async () => { await api.delete(path + '/' + item.id); refresh(); }}>Remove</Action>}</div>) : <p className="muted text-sm mt-4">No attachments yet.</p>}</Load>
  </section>;
}
