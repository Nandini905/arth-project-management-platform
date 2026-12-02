import React from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, Navigate, Outlet, Route, Routes } from 'react-router-dom';
import { LoaderCircle } from 'lucide-react';
import { AuthProvider, useAuth } from './context/AuthContext';
import Workspace from './layouts/Workspace';
import Auth from './pages/Auth';
import Dashboard from './pages/Dashboard';
import Projects from './pages/Projects';
import ProjectDetail from './pages/ProjectDetail';
import TaskDetail from './pages/TaskDetail';
import TaskList from './components/TaskList';
import './style.css';

function Protected() {
  const { user, loading } = useAuth();
  if (loading) return <div className="loading min-h-screen"><LoaderCircle className="animate-spin"/> Loading workspace…</div>;
  return user ? <Outlet/> : <Navigate to="/login" replace/>;
}
function Public({ register }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="loading min-h-screen">Loading…</div>;
  return user ? <Navigate to="/" replace/> : <Auth key={String(register)} register={register}/>;
}
function App() {
  return <BrowserRouter><AuthProvider><Routes><Route path="/login" element={<Public register={false}/>}/><Route path="/register" element={<Public register/>}/><Route element={<Protected/>}><Route element={<Workspace/>}><Route index element={<Dashboard/>}/><Route path="/projects" element={<Projects/>}/><Route path="/projects/:id" element={<ProjectDetail/>}/><Route path="/tasks" element={<><div className="page-heading"><div><h1>All tasks</h1><p>Track tasks across your projects.</p></div></div><TaskList/></>}/><Route path="/tasks/:id" element={<TaskDetail/>}/></Route></Route><Route path="*" element={<Navigate to="/" replace/>}/></Routes></AuthProvider></BrowserRouter>;
}
createRoot(document.getElementById('root')).render(<App/>);
