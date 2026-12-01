import { useEffect, useState } from "react";

export async function api(path, method = "GET", body, signal) {
  const token = sessionStorage.getItem("session");
  const response = await fetch(
    (import.meta.env.VITE_API_BASE || "/api") + path,
    {
      method,
      signal,
      headers: {
        "Content-Type": "application/json",
        ...(token && { Authorization: "Bearer " + token }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    },
  );
  if (response.status === 204) return null;
  const data = await response
    .json()
    .catch(() => ({ error: "The service is unavailable." }));
  if (!response.ok) {
    if (response.status === 401 && token && !path.startsWith("/auth/login")) {
      sessionStorage.removeItem("session");
      window.dispatchEvent(new Event("signed-out"));
    }
    throw new Error(
      data.details?.join(" • ") || data.error || "Request failed.",
    );
  }
  return data;
}

export function useLoad(path, version = 0) {
  const key = path + "|" + version;
  const [result, setResult] = useState({});
  useEffect(() => {
    const controller = new AbortController();
    api(path, "GET", undefined, controller.signal)
      .then((data) => setResult({ key, data }))
      .catch((e) => {
        if (!controller.signal.aborted) setResult({ key, error: e.message });
      });
    return () => controller.abort();
  }, [key, path]);
  return result.key === key ? result : {};
}
