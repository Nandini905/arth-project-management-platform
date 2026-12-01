import React, { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, useLoad } from "./api";
import {
  Action,
  Form,
  ProjectFields,
  State,
  TaskFields,
  taskPayload,
} from "./ui";
import { TaskList } from "./tasks";

export function Projects({ preview = false }) {
  const result = useLoad("/projects"),
    navigate = useNavigate();
  return (
    <>
      <div className="heading">
        {preview ? <h2>Recent projects</h2> : <h1>Projects</h1>}
        {preview && <Link to="/projects">All projects →</Link>}
      </div>
      {!preview && (
        <details className="panel">
          <summary>Create project</summary>
          <Form
            label="Create project"
            onSave={(f) => api("/projects", "POST", f)}
            onDone={(p) => navigate("/projects/" + p.id)}
          >
            <ProjectFields />
          </Form>
        </details>
      )}
      <State result={result}>
        {(items) =>
          items.length ? (
            <div className="cards">
              {(preview ? items.slice(0, 3) : items).map((p) => (
                <Link className="card" key={p.id} to={"/projects/" + p.id}>
                  <small>
                    {p.member_count} members · {p.task_count} tasks
                  </small>
                  <h3>{p.name}</h3>
                  <p>{p.description}</p>
                  <small>
                    {p.owner} · {new Date(p.created_at).toLocaleDateString()}
                  </small>
                </Link>
              ))}
            </div>
          ) : (
            <p className="empty">
              No projects yet.{" "}
              {preview && <Link to="/projects">Create your first project</Link>}
            </p>
          )
        }
      </State>
    </>
  );
}
export function ProjectDetail() {
  const { id } = useParams(),
    [version, refresh] = useState(0),
    [message, setMessage] = useState("");
  const project = useLoad("/projects/" + id, version),
    roster = useLoad("/projects/" + id + "/members", version),
    navigate = useNavigate();
  function saved(text) {
    setMessage(text);
    refresh((v) => v + 1);
  }
  return (
    <>
      <Link to="/projects">← Projects</Link>
      {message && <p role="status">{message}</p>}
      <State result={project}>
        {(p) => (
          <>
            <h1>{p.name}</h1>
            <p>{p.description}</p>
            <State result={roster}>
              {(members) => (
                <>
                  <section className="panel">
                    <h2>Members</h2>
                    {members.map((m) => (
                      <div className="member" key={m.id}>
                        <div>
                          <strong>{m.name}</strong>{" "}
                          <small>{m.id === p.owner_id ? "Owner" : ""}</small>
                          <br />
                          <small>{m.email}</small>
                        </div>
                        {p.can_manage && m.id !== p.owner_id && (
                          <Action
                            label="Remove"
                            confirmText={"Remove " + m.name + "?"}
                            run={async () => {
                              await api(
                                "/projects/" + id + "/members/" + m.id,
                                "DELETE",
                              );
                              saved("Member removed.");
                            }}
                          />
                        )}
                      </div>
                    ))}
                    {p.can_manage && (
                      <details>
                        <summary>Add member</summary>
                        <Form
                          label="Add member"
                          onSave={(f) =>
                            api("/projects/" + id + "/members", "POST", f)
                          }
                          onDone={() => saved("Member added.")}
                        >
                          <label>
                            Registered email
                            <input type="email" required name="email" />
                          </label>
                        </Form>
                      </details>
                    )}
                  </section>
                  <div className="heading">
                    <h2>Tasks</h2>
                  </div>
                  <details className="panel">
                    <summary>Create task</summary>
                    <Form
                      label="Create task"
                      onSave={(f) =>
                        api(
                          "/projects/" + id + "/tasks",
                          "POST",
                          taskPayload(f),
                        )
                      }
                      onDone={(t) => navigate("/tasks/" + t.id)}
                    >
                      <TaskFields members={members} />
                    </Form>
                  </details>
                  <TaskList pid={id} version={version} />
                  {p.can_manage && (
                    <details className="panel">
                      <summary>Project settings</summary>
                      <Form
                        onSave={(f) => api("/projects/" + id, "PUT", f)}
                        onDone={() => saved("Project updated.")}
                      >
                        <ProjectFields project={p} />
                      </Form>
                      <Action
                        label="Delete project"
                        confirmText="Delete this project, its tasks and memberships permanently?"
                        run={async () => {
                          await api("/projects/" + id, "DELETE");
                          navigate("/projects");
                        }}
                      />
                    </details>
                  )}
                </>
              )}
            </State>
          </>
        )}
      </State>
    </>
  );
}
