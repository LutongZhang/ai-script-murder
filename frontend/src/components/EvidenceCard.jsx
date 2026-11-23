import { useState } from "react";

export function EvidenceCard({ item, isPublic, onPublish, onConfront, disabled, confrontDisabled, expanded = false }) {
  const [confirmPublish, setConfirmPublish] = useState(false);
  return <article className="evidence-card">
    <span className="eyebrow">{isPublic ? "全桌可见" : "你持有的线索"}{item.kind === "testimony" ? " · 记忆与证词" : ""}</span>
    <h3>{item.title}</h3><p>{item.summary}</p>
    <details open={expanded || undefined}><summary>查看线索原文</summary><p>{item.detail}</p></details>
    {isPublic && <p className="publish-result" role="status">已公开 · 所有同桌都能据此讨论和指认。</p>}
    <div className="evidence-actions">
      {onConfront && <button className="small-button" disabled={confrontDisabled}
        onClick={() => onConfront(item)}>拿这条线索对质 →</button>}
      {onPublish && !isPublic && !confirmPublish && <button className="small-button" disabled={disabled}
        onClick={() => setConfirmPublish(true)}>公开给全桌</button>}
    </div>
    {onPublish && !isPublic && confirmPublish && <section className="publish-confirm" aria-label={`确认公开${item.title}`}>
      <p>公开「{item.title}」及其原文后，所有同桌都会知道，也会知道你掌握了这条信息。他们可据此讨论和指认，公开后无法收回。</p>
      <div className="evidence-actions"><button className="small-button" disabled={disabled}
        onClick={() => setConfirmPublish(false)}>暂不公开</button>
        <button className="small-button primary" disabled={disabled}
          onClick={() => onPublish(item.id)}>确认公开给全桌</button></div>
    </section>}
  </article>;
}

export function EvidenceGrid({ items, state, locked, action, onConfront, share = false, expanded = false }) {
  const publicIds = new Set(state.publicEvidence.map((item) => item.id));
  return <div className="evidence-grid">{items.map((item) => <EvidenceCard key={item.id} item={item}
    isPublic={publicIds.has(item.id)} disabled={locked || !state.allowedActions.includes("publish")}
    onConfront={state.hand.some((clue) => clue.id === item.id) ? onConfront : undefined}
    confrontDisabled={locked} expanded={expanded}
    onPublish={share ? (evidenceId) => action("publish", { evidenceId }) : undefined} />)}</div>;
}
