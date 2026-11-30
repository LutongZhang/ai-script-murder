export async function request(path, body, options = {}) {
  const { userId, ...fetchOptions } = options;
  const response = await fetch(`/api/${path}`, {
    ...fetchOptions,
    credentials: "same-origin",
    headers: {
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      ...(userId ? { "X-Player-Id": userId } : {}),
      ...fetchOptions.headers,
    },
    ...(body === undefined ? {} : { method: "POST", body: JSON.stringify(body) }),
  });
  let data;
  try { data = await response.json(); }
  catch { throw new Error("无法读取服务响应，请确认后端已启动并加载最新代码。"); }
  if (!response.ok) {
    const error = new Error(data.error || "本轮请求失败，请重试。");
    error.status = response.status;
    error.code = data.code;
    if (["LOGIN_REQUIRED", "ACCOUNT_CHANGED"].includes(data.code)) {
      window.dispatchEvent(new Event("npc-session-changed"));
    }
    throw error;
  }
  return data;
}

export function friendlyError(error) {
  const message = error?.message || String(error || "");
  if (/permission denied|operation not permitted|权限|not authenticated|unauthorized|login|登录/i.test(message)) {
    return "同桌暂时无法回应。你可以先整理线索，稍后重试连接。";
  }
  if (/timeout|timed out|超时/i.test(message) || error?.status === 504) {
    return "对方这次没有及时回应。你可以保留问题，稍后重试。";
  }
  if (error?.status >= 500 || /traex|app-server|json|schema|模型|生成|格式|响应/i.test(message)) {
    return "这次没能收到完整回应。请保留问题，稍后重试。";
  }
  if (error?.status >= 400 && error.status < 500) return message;
  return "暂时无法确认服务回应。请检查连接后重试。";
}

export function getState(scriptId, options) {
  return request(`state?${new URLSearchParams({ scriptId })}`, undefined, options);
}
