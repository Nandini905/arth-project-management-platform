import { useState } from 'react';
import { LayoutDashboard, PanelsTopLeft, ListChecks, LogOut, Menu, Orbit, ChevronRight } from 'lucide-react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Avatar } from '../components/ui';
import { useLiveUpdates } from '../hooks/useLiveUpdates';

export default function Workspace() {
  const connected = useLiveUpdates();
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const nav = [{ path: '/', icon: LayoutDashboard, label: 'Overview' }, { path: '/projects', icon: PanelsTopLeft, label: 'Projects' }, { path: '/tasks', icon: ListChecks, label: 'All tasks' }];
  const current = nav.find(item => item.path !== '/' && location.pathname.startsWith(item.path))?.label || 'Overview';
  return <div className="shell">
    {open && <button className="mobile-overlay" aria-label="Close menu" onClick={() => setOpen(false)}/>}
    <aside className={'sidebar ' + (open ? 'visible' : '')}>
      <NavLink to="/" className="brand"><span className="brand-mark"><Orbit size={26}/></span><span>orbit<span className="brand-dot">.</span></span></NavLink>
      <div className="workspace-label">WORKSPACE</div>
      <nav>{nav.map(({ path, icon: Icon, label }) => <NavLink key={path} to={path} end={path === '/'} onClick={() => setOpen(false)}><Icon size={19}/>{label}</NavLink>)}</nav>
      <div className="sidebar-bottom"><div className="account"><Avatar name={user.name}/><div><strong>{user.name}</strong><small>{user.email}</small></div></div><button onClick={() => logout().catch(() => {})}><LogOut size={18}/> Sign out</button></div>
    </aside>
    <div className="workspace"><header className="topbar"><button className="icon-button menu-button" onClick={() => setOpen(true)} aria-label="Open navigation"><Menu size={22}/></button><div className="breadcrumb">Workspace <ChevronRight size={14}/> <strong>{current}</strong></div><span className="inline-flex items-center gap-2 text-xs text-slate-500"><i className={'h-2 w-2 rounded-full ' + (connected ? 'bg-emerald-500' : 'bg-slate-300')}/>{connected ? 'Live' : 'Reconnecting'}</span><Avatar name={user.name}/></header><main className="content"><Outlet/></main></div>
  </div>;
}
