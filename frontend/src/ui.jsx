import React, { useState } from "react";

export const statuses = ["Todo", "In Progress", "Completed"];
export const priorities = ["Low", "Medium", "High"];
export function State({ result, children }) {
  if (result.error)
    return (
      <p role="alert" className="error">
        {result.error}
      </p>
    );
  if (result.data === undefined) return <p role="status">Loading…</p>;
  return children(result.data);
}
export function Form({ onSave, children, label = "Save changes", onDone }) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function submit(e) {
    e.preventDefault();
    if (busy) return;
    const form = e.currentTarget;
    setBusy(true);
    setError("");
    try {
      const data = Object.fromEntries(new FormData(form));
      const result = await onSave(data);
      onDone?.(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit}>
      {children}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <button disabled={busy}>{busy ? "Saving…" : label}</button>
    </form>
  );
}
export function Action({ label, run, confirmText }) {
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  return (
    <>
      <button
        className="secondary"
        disabled={busy}
        onClick={async () => {
          if (confirmText && !window.confirm(confirmText)) return;
          setBusy(true);
          setError("");
          try {
            await run();
          } catch (e) {
            setError(e.message);
          } finally {
            setBusy(false);
          }
        }}
      >
        {label}
      </button>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </>
  );
}
export function Choices({ values, ...props }) {
  return (
    <select {...props}>
      {values.map((v) => (
        <option key={v}>{v}</option>
      ))}
    </select>
  );
}
export function ProjectFields({ project = {} }) {
  return (
    <>
      <label>
        Project name
        <input
          name="name"
          required
          maxLength="100"
          defaultValue={project.name}
        />
      </label>
      <label>
        Description
        <textarea
          name="description"
          maxLength="10000"
          defaultValue={project.description}
        />
      </label>
    </>
  );
}
export function TaskFields({ members, task = {} }) {
  return (
    <>
      <label>
        Task title
        <input
          name="title"
          required
          maxLength="180"
          defaultValue={task.title}
        />
      </label>
      <label>
        Description
        <textarea
          name="description"
          maxLength="10000"
          defaultValue={task.description}
        />
      </label>
      <div className="fields">
        <label>
          Assignee
          <select name="assignee_id" defaultValue={task.assignee_id || ""}>
            <option value="">Unassigned</option>
            {members.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name} · {m.email}
              </option>
            ))}
          </select>
        </label>
        <label>
          Priority
          <Choices
            aria-label="Priority"
            name="priority"
            values={priorities}
            defaultValue={task.priority || "Medium"}
          />
        </label>
        <label>
          Status
          <Choices
            aria-label="Status"
            name="status"
            values={statuses}
            defaultValue={task.status || "Todo"}
          />
        </label>
        <label>
          Due date
          <input
            name="due_date"
            type="date"
            defaultValue={task.due_date || ""}
          />
        </label>
      </div>
    </>
  );
}
export function taskPayload(form) {
  return {
    ...form,
    assignee_id: form.assignee_id ? Number(form.assignee_id) : null,
    due_date: form.due_date || null,
  };
}
