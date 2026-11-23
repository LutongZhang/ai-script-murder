export function AiServiceStatus({ service }) {
  const { status, checking, error, refresh } = service;
  const recentError = status?.lastError;
  let title = "同桌正在准备";
  let description = "你可以先读本、搜证或整理问题；确认连接不会自动发送草稿。";
  if (error) {
    title = "同桌连接暂未确认";
    description = "可以重新确认连接，或在私聊中尝试发送。你仍可先读本、搜证和保留问题草稿。";
  } else if (recentError) {
    title = "同桌暂时无法回应";
    description = "你可以先读本、搜证或保留问题，稍后在私聊中重试连接并发送；不会自动重发草稿。";
  } else if (status?.ready) {
    title = "同桌连接已就绪";
    description = "可以尝试交谈，收到对方回复后才算完成这轮对话；暂时没有回复时，可保留问题重试。";
  } else if (status?.running) {
    title = "同桌正在准备";
    description = "你可以先读本、搜证和编辑问题；连接尚待就绪，也可以在私聊中尝试发送。";
  } else if (status) {
    title = "同桌正在准备";
    description = "首次交谈时会尝试连接。现在可以先读本、搜证或编辑并保留问题。";
  }
  return <section className={`ai-service-status${error || recentError ? " service-warning" : ""}`}
    aria-label="同桌连接状态">
    <div role="status"><strong>{title}</strong><p>{description}</p></div>
    <button type="button" className="small-button" disabled={checking} onClick={refresh}>
      {checking ? "正在确认…" : "重新确认连接"}</button>
    {recentError && !error && <details><summary>查看技术详情</summary><pre>{recentError}</pre></details>}
  </section>;
}
