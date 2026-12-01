import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  NavLink,
  Navigate,
  Route,
  Routes,
  useNavigate,
} from "react-router-dom";
import { api, useLoad } from "./api";
import { Form, State, Action } from "./ui";
import { Projects, ProjectDetail } from "./projects";
import { TaskList, TaskDetail } from "./tasks";
import "./style.css";

function Auth({ register, login }) {
  const navigate = useNavigate();
  return (
    <main className="auth">
      <div className="brand">◈ Fieldwork</div>
      <div className="panel">
        <h1>{register ? "Create account" : "Welcome back"}</h1>
        <Form
          label={register ? "Create account" : "Sign in"}
          onSave={async (f) => {
            if (register) {
              if (f.password !== f.confirm)
                throw new Error("Passwords must match.");
              return api("/auth/register", "POST", {
                name: f.name,
                email: f.email,
                password: f.password,
              });
            }
            return api("/auth/login", "POST", f);
          }}
          onDone={(r) => {
            if (register) navigate("/login?registered=1");
            else {
              sessionStorage.setItem("session", r.access_token);
              login();
              navigate("/");
            }
          }}
        >
          {!register && location.search.includes("registered=1") && (
            <p role="status">Account created. Sign in to continue.</p>
          )}
          {register && (
            <label>
              Name
              <input required name="name" maxLength="100" autoComplete="name" />
            </label>
          )}
          <label>
            Email
            <input required name="email" type="email" autoComplete="email" />
          </label>
          <label>
            Password
            <input
              required
              name="password"
              type="password"
              minLength={register ? 10 : 1}
              maxLength="256"
              autoComplete={register ? "new-password" : "current-password"}
            />
          </label>
          {register && (
            <label>
              Confirm password
              <input
                required
                name="confirm"
                type="password"
                autoComplete="new-password"
              />
            </label>
          )}
        </Form>
        <Link to={register ? "/login" : "/register"}>
          {register ? "Already registered? Sign in" : "Create an account"}
        </Link>
      </div>
    </main>
  );
}
function Dashboard() {
  const stats = useLoad("/dashboard/stats");
  return (
    <>
      <h1>Dashboard</h1>
      <State result={stats}>
        {(s) => (
          <div className="stats">
            {Object.entries({
              "Total projects": s.total_projects,
              "Active projects": s.active_projects,
              "Total tasks": s.total_tasks,
              "Completed tasks": s.completed_tasks,
              "Pending tasks": s.pending_tasks,
            }).map(([label, count]) => (
              <div key={label}>
                <small>{label}</small>
                <b>{count}</b>
              </div>
            ))}
          </div>
        )}
      </State>
      <Projects preview />
    </>
  );
}
function Workspace({ logout }) {
  const me = useLoad("/auth/me");
  return (
    <div className="shell">
      <aside>
        <div className="brand">◈ Fieldwork</div>
        <nav>
          <NavLink to="/" end>
            Dashboard
          </NavLink>
          <NavLink to="/projects">Projects</NavLink>
          <NavLink to="/my-tasks">My tasks</NavLink>
        </nav>
      </aside>
      <div className="work">
        <header>
          <strong>Project workspace</strong>
          <div>
            {me.data?.name}{" "}
            <Action
              label="Sign out"
              run={async () => {
                await api("/auth/logout", "POST");
                logout();
              }}
            />
          </div>
        </header>
        <main>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/projects" element={<Projects />} />
            <Route path="/projects/:id" element={<ProjectDetail />} />
            <Route path="/tasks/:id" element={<TaskDetail />} />
            <Route
              path="/my-tasks"
              element={
                <>
                  <h1>My tasks</h1>
                  <TaskList mine />
                </>
              }
            />
            <Route path="*" element={<Navigate replace to="/" />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
function App() {
  const [signed, setSigned] = useState(!!sessionStorage.getItem("session"));
  const logout = () => {
    sessionStorage.removeItem("session");
    setSigned(false);
  };
  useEffect(() => {
    window.addEventListener("signed-out", logout);
    return () => window.removeEventListener("signed-out", logout);
  }, []);
  return signed ? (
    <Workspace logout={logout} />
  ) : (
    <Routes>
      {["login", "register"].map((path) => (
        <Route
          key={path}
          path={"/" + path}
          element={
            <Auth
              key={path}
              register={path === "register"}
              login={() => setSigned(true)}
            />
          }
        />
      ))}
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);
