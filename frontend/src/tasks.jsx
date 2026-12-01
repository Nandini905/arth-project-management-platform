import React, { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, useLoad } from "./api";
import {
  Action,
  Choices,
  Form,
  State,
  TaskFields,
  priorities,
  statuses,
  taskPayload,
} from "./ui";

export function TaskList({ pid, mine = false, version = 0 }) {
  const [filters, setFilters] = useState({
    search: "",
    status: "",
    priority: "",
    page: 1,
  });
  const params = new URLSearchParams({ page: filters.page, limit: 10 });
  for (const key of ["search", "priority", "status"])
    if (filters[key]) params.set(key, filters[key]);
  if (pid) params.set("project_id", pid);
  if (mine) params.set("mine", "true");
  const result = useLoad("/tasks?" + params, version);
  const change = (key, value) =>
    setFilters((f) => ({ ...f, [key]: value, page: 1 }));
  return (
    <section>
      <div className="filters">
        <label>
          Search tasks
          <input
            type="search"
            placeholder="Title or description"
            value={filters.search}
            onChange={(e) => change("search", e.target.value)}
          />
        </label>
        {Object.entries({ status: statuses, priority: priorities }).map(
          ([key, values]) => (
            <label key={key}>
              {key}
              <select
                value={filters[key]}
                onChange={(e) => change(key, e.target.value)}
              >
                <option value="">All</option>
                {values.map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>
          ),
        )}
      </div>
      <State result={result}>
        {(data) => (
          <>
            {data.items.length ? (
              <div className="tasklist">
                {data.items.map((t) => (
                  <article key={t.id}>
                    <div>
                      <Link to={"/tasks/" + t.id}>{t.title}</Link>
                      <p>{t.description}</p>
                      <small>
                        {t.assignee || "Unassigned"} ·{" "}
                        {t.due_date || "No due date"}
                      </small>
                    </div>
                    <div className="tags">
                      <span>{t.status}</span>
                      <span>{t.priority}</span>
                    </div>
                  </article>
                ))}
              </div>
            ) : (
              <p className="empty">No tasks match this view.</p>
            )}
            <div className="pager">
              <button
                disabled={filters.page <= 1}
                onClick={() =>
                  setFilters({ ...filters, page: filters.page - 1 })
                }
              >
                Previous
              </button>
              <small>
                {data.total} tasks · Page {filters.page} of{" "}
                {Math.max(1, data.pages)}
              </small>
              <button
                disabled={filters.page >= data.pages}
                onClick={() =>
                  setFilters({ ...filters, page: filters.page + 1 })
                }
              >
                Next
              </button>
            </div>
          </>
        )}
      </State>
    </section>
  );
}
export function TaskDetail() {
  const { id } = useParams(),
    [version, refresh] = useState(0),
    result = useLoad("/tasks/" + id, version);
  return (
    <State result={result}>
      {(task) => (
        <TaskView
          key={task.id}
          task={task}
          refresh={() => refresh((v) => v + 1)}
        />
      )}
    </State>
  );
}
function TaskView({ task, refresh }) {
  const people = useLoad("/projects/" + task.project_id + "/members"),
    navigate = useNavigate();
  return (
    <>
      <Link to={"/projects/" + task.project_id}>← Project</Link>
      <h1>{task.title}</h1>
      <State result={people}>
        {(members) => (
          <>
            <section className="panel">
              <p>{task.description || "No description yet."}</p>
              <dl>
                {Object.entries({
                  Status: task.status,
                  Priority: task.priority,
                  Creator: task.creator,
                  Assignee:
                    members.find((m) => m.id === task.assignee_id)?.name ||
                    "Unassigned",
                  "Due date": task.due_date || "No due date",
                  Created: new Date(task.created_at).toLocaleString(),
                  Updated: new Date(task.updated_at).toLocaleString(),
                }).map(([k, v]) => (
                  <React.Fragment key={k}>
                    <dt>{k}</dt>
                    <dd>{v}</dd>
                  </React.Fragment>
                ))}
              </dl>
            </section>
            {task.can_edit && (
              <details className="panel">
                <summary>Edit task</summary>
                <Form
                  onSave={(f) =>
                    api("/tasks/" + task.id, "PUT", taskPayload(f))
                  }
                  onDone={refresh}
                >
                  <TaskFields task={task} members={members} />
                </Form>
              </details>
            )}
            {task.can_delete && (
              <Action
                label="Delete task"
                confirmText="Delete this task permanently?"
                run={async () => {
                  await api("/tasks/" + task.id, "DELETE");
                  navigate("/projects/" + task.project_id);
                }}
              />
            )}
          </>
        )}
      </State>
    </>
  );
}
