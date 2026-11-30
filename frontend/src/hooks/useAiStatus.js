import { useCallback, useEffect, useRef, useState } from "react";
import { friendlyError, request } from "../api.js";

export function useAiStatus(userId) {
  const [status, setStatus] = useState(null);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState("");
  const controllerRef = useRef(null);

  const refresh = useCallback(async () => {
    if (controllerRef.current) return;
    const controller = new AbortController();
    controllerRef.current = controller;
    setChecking(true);
    const timeout = window.setTimeout(() => controller.abort(), 5000);
    try {
      const data = await request("ai-status", undefined, { signal: controller.signal, userId });
      if (controllerRef.current !== controller) return;
      setStatus(data);
      setError("");
    } catch (err) {
      if (controllerRef.current === controller) setError(friendlyError(err));
    } finally {
      window.clearTimeout(timeout);
      if (controllerRef.current === controller) {
        controllerRef.current = null;
        setChecking(false);
      }
    }
  }, [userId]);

  useEffect(() => {
    refresh();
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") refresh();
    }, 15000);
    return () => {
      window.clearInterval(timer);
      controllerRef.current?.abort();
      controllerRef.current = null;
    };
  }, [refresh]);

  return { status, checking, error, refresh };
}
