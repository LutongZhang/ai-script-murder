import { useCallback, useEffect, useRef, useState } from "react";
import { request } from "../api.js";

const SESSION_KEY = "script-kill.session-changed";

function notifyTabs() {
  try { localStorage.setItem(SESSION_KEY, `${Date.now()}:${Math.random()}`); } catch { /* Optional storage. */ }
}

export function useAuth() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const revision = useRef(0);

  const refresh = useCallback(async () => {
    const current = ++revision.current;
    try {
      const data = await request("auth/me");
      if (current !== revision.current) return;
      setUser(data.user);
      setError("");
    } catch {
      if (current !== revision.current) return;
      // Hide private content if we cannot confirm the browser's current identity.
      setUser(null);
      setError("无法确认登录状态，请检查后端连接后重试。");
    } finally { if (current === revision.current) setLoading(false); }
  }, []);

  useEffect(() => {
    refresh();
    const onSessionChanged = () => { setUser(null); refresh(); };
    const onStorage = (event) => { if (event.key === SESSION_KEY) onSessionChanged(); };
    const onVisibility = () => { if (document.visibilityState === "visible") refresh(); };
    window.addEventListener("storage", onStorage);
    window.addEventListener("focus", refresh);
    window.addEventListener("npc-session-changed", onSessionChanged);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.removeEventListener("storage", onStorage);
      window.removeEventListener("focus", refresh);
      window.removeEventListener("npc-session-changed", onSessionChanged);
      document.removeEventListener("visibilitychange", onVisibility);
      revision.current += 1;
    };
  }, [refresh]);

  async function submit(mode, username, password) {
    const current = ++revision.current;
    setBusy(true);
    setError("");
    try {
      const data = await request(`auth/${mode}`, { username, password }, { userId: user?.id });
      if (current !== revision.current) { await refresh(); return; }
      setUser(data.user);
      notifyTabs();
    } catch (err) { if (current === revision.current) setError(err.message); }
    finally { setBusy(false); }
  }

  async function guest() {
    const current = ++revision.current;
    setBusy(true);
    setError("");
    try {
      const data = await request("auth/guest", {});
      if (current !== revision.current) { await refresh(); return; }
      setUser(data.user);
      notifyTabs();
    } catch (err) { if (current === revision.current) setError(err.message); }
    finally { setBusy(false); }
  }

  async function logout() {
    const current = ++revision.current;
    setBusy(true);
    setError("");
    try {
      await request("auth/logout", {}, { userId: user?.id });
      if (current !== revision.current) { await refresh(); return; }
      setUser(null);
      notifyTabs();
    } catch (err) { if (current === revision.current) setError(err.message); }
    finally { setBusy(false); }
  }

  return { user, loading, busy, error, submit, guest, logout, refresh };
}
