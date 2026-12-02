import { ArrowUpRight, FolderKanban, ListChecks, Users } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Avatar } from './ui';

export default function ProjectCard({ project }) {
  return <Link to={'/projects/' + project.id} className="project-card"><div className="project-top"><span className="project-icon"><FolderKanban size={22}/></span><ArrowUpRight size={18} className="muted"/></div><h3>{project.name}</h3><p>{project.description || 'No description added.'}</p><div className="project-meta"><span><Users size={16}/>{project.member_count ?? '—'} members</span><span><ListChecks size={16}/>{project.task_count ?? '—'} tasks</span></div><div className="card-footer"><Avatar name={project.owner || 'Project'}/><small>{project.owner || 'Project workspace'}</small></div></Link>;
}
