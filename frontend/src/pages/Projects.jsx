import { useState } from 'react';
import { Plus, FolderKanban, Search } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useRequest } from '../hooks/useRequest';
import { api } from '../services/api';
import { Empty, Form, Load, Modal } from '../components/ui';
import ProjectCard from '../components/ProjectCard';

export function ProjectFields({ project = {} }) {
  return <><label>Project name<input name="name" placeholder="e.g. Website redesign" required maxLength={120} defaultValue={project.name}/></label><label>Description<textarea name="description" placeholder="What is this project about?" maxLength={10000} defaultValue={project.description}/></label></>;
}

export default function Projects() {
  const result = useRequest('/projects'), navigate = useNavigate();
  const [modal, setModal] = useState(false), [search, setSearch] = useState('');
  return <><div className="page-heading"><div><h1>Projects</h1><p>Manage your work and keep teams aligned.</p></div><button className="primary" onClick={() => setModal(true)}><Plus size={18}/> New project</button></div>
    <div className="toolbar"><div className="search-box"><Search size={18}/><input aria-label="Search projects" placeholder="Search projects" value={search} onChange={e => setSearch(e.target.value)}/></div></div>
    <Load state={result}>{projects => {
      const filtered = projects.filter(p => (p.name + ' ' + p.description).toLowerCase().includes(search.toLowerCase()));
      return filtered.length ? <div className="project-grid">{filtered.map(p => <ProjectCard key={p.id} project={p}/>)}</div> : <Empty icon={FolderKanban} title={projects.length ? 'No matching projects' : 'Create your first project'} detail={projects.length ? 'Try a different search.' : 'Create a project to organize your team and tasks.'} action={!projects.length && <button className="primary" onClick={() => setModal(true)}><Plus size={16}/> New project</button>}/>;
    }}</Load>{modal && <Modal title="Create project" onClose={() => setModal(false)}><Form label="Create project" onSubmit={body => api.post('/projects', body)} onDone={p => navigate('/projects/' + p.id)}><ProjectFields/></Form></Modal>}</>;
}
