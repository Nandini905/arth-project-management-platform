import { useEffect, useRef, useState } from 'react';
import { AlertCircle, CircleCheck, LoaderCircle, X } from 'lucide-react';

export function Load({ state, children }) {
  if (state.error) return <div role="alert" className="notice error"><AlertCircle size={18}/>{state.error}</div>;
  if (state.data === undefined) return <div role="status" className="loading"><LoaderCircle className="animate-spin" size={22}/> Loading…</div>;
  return children(state.data);
}
export function Empty({ icon: Icon, title, detail, action }) {
  return <div className="empty">{Icon && <div className="empty-icon"><Icon size={26}/></div>}<h3>{title}</h3><p>{detail}</p>{action}</div>;
}
export function Modal({ title, onClose, children }) {
  const ref = useRef(null);
  useEffect(() => { ref.current.showModal(); }, []);
  return <dialog ref={ref} className="modal" onCancel={e => { e.preventDefault(); onClose(); }}><div className="modal-heading"><h2>{title}</h2><button className="icon-button" aria-label="Close" onClick={onClose}><X size={20}/></button></div>{children}</dialog>;
}
export function Form({ children, onSubmit, onDone, label = 'Save changes' }) {
  const [busy, setBusy] = useState(false), [error, setError] = useState('');
  async function submit(e) {
    e.preventDefault();
    if (busy) return;
    const values = Object.fromEntries(new FormData(e.currentTarget));
    setBusy(true); setError('');
    try { const result = await onSubmit(values); onDone?.(result); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  return <form className="form" onSubmit={submit}>{children}{error && <div role="alert" className="notice error"><AlertCircle size={16}/>{error}</div>}<button className="primary" disabled={busy}>{busy && <LoaderCircle size={16} className="animate-spin"/>}{busy ? 'Saving…' : label}</button></form>;
}
export function Action({ children, run, confirm, className = 'secondary' }) {
  const [busy, setBusy] = useState(false), [error, setError] = useState('');
  return <><button className={className} disabled={busy} onClick={async () => {
    if (confirm && !window.confirm(confirm)) return;
    setError(''); setBusy(true);
    try { await run(); } catch (err) { setError(err.message); } finally { setBusy(false); }
  }}>{children}</button>{error && <small role="alert" className="text-red-600">{error}</small>}</>;
}
export function Toast({ message, clear }) {
  useEffect(() => { if (message) { const timer = setTimeout(clear, 4500); return () => clearTimeout(timer); } }, [message, clear]);
  return message && <div role="status" className="toast"><CircleCheck size={18}/>{message}<button aria-label="Dismiss" onClick={clear}><X size={15}/></button></div>;
}
export function Badge({ value }) {
  return <span className={'badge badge-' + value.toLowerCase().replaceAll(' ', '-') }>{value}</span>;
}
export function Avatar({ name }) { return <span className="avatar" title={name}>{(name || '?').slice(0, 2).toUpperCase()}</span>; }
