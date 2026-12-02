import { Link, useNavigate } from 'react-router-dom';
import { Orbit, ArrowUpRight, CheckCircle2, Layers3 } from 'lucide-react';
import { Form } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';

export default function Auth({ register }) {
  const navigate = useNavigate();
  const { login } = useAuth();
  return <main className="auth-shell">
    <section className="auth-visual"><div className="brand"><span className="brand-mark"><Orbit size={26}/></span>orbit.</div>
      <div className="visual-content"><div className="visual-icon"><Layers3 size={34}/></div><h1>Good work<br/>starts together.</h1><p>Bring projects, people and progress into one workspace.</p>
      <div className="visual-board"><div><b>Project launch</b><span>In progress</span></div><div className="visual-track"><i/></div><div><small><CheckCircle2 size={16}/> Track what matters</small><ArrowUpRight size={20}/></div></div></div>
      <small>Project management, made simple.</small>
    </section>
    <section className="auth-form"><div><h1>{register ? 'Create your account' : 'Welcome back'}</h1><p>{register ? 'Set up your workspace in a few seconds.' : 'Sign in to your project workspace.'}</p>
      <Form label={register ? 'Create account' : 'Sign in'} onSubmit={async values => {
        if (register) {
          if (values.password !== values.confirm) throw new Error('Passwords do not match.');
          await api.post('/auth/register', { name: values.name, email: values.email, password: values.password });
          await login({ email: values.email, password: values.password });
        } else await login(values);
      }} onDone={() => navigate('/')}>
        {register && <label>Full name<input name="name" autoComplete="name" placeholder="Your name" required maxLength={100}/></label>}
        <label>Email address<input name="email" type="email" autoComplete="email" placeholder="you@example.com" required/></label>
        <label>Password<input name="password" type="password" autoComplete={register ? 'new-password' : 'current-password'} placeholder={register ? 'At least 8 characters' : 'Enter your password'} minLength={register ? 8 : 1} maxLength={128} required/></label>
        {register && <><small>Use uppercase, lowercase and a number.</small><label>Confirm password<input name="confirm" type="password" autoComplete="new-password" required/></label></>}
      </Form><p className="auth-switch">{register ? 'Already have an account?' : 'New to Orbit?'} <Link to={register ? '/login' : '/register'}>{register ? 'Sign in' : 'Create an account'}</Link></p></div></section>
  </main>;
}
