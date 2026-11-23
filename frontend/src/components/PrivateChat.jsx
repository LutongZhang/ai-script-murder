import { useEffect, useRef, useState } from "react";

export function PrivateChat({ state, busy, locked, action, privateErrors, narration, selectedNpc, setSelectedNpc,
  privateDrafts, updatePrivateDraft, confrontation, setConfrontation }) {
  const [review, setReview] = useState(null);
  const chatRef = useRef(null);
  const composerRef = useRef(null);
  const npc = state.npcs.find((person) => person.id === selectedNpc) || state.npcs[0];
  const chats = state.privateChats[npc.id] || [];
  const canPrivate = state.allowedActions.includes("private");
  const error = privateErrors[`${state.case.id}:${npc.id}`];
  const draft = privateDrafts[`${state.case.id}:${state.player.id}:${npc.id}`] || "";
  const clue = confrontation && state.hand.find((item) => item.id === confrontation.evidenceId);
  const targetChosen = !clue || confrontation.npcId === npc.id;
  const question = clue
    ? `我持有的线索「${clue.title}」：\n${clue.summary}\n${clue.detail}\n\n我的问题：\n${draft.trim()}`
    : draft.trim();
  const tooLong = question.length > 2000;
  const canSend = !locked && canPrivate && targetChosen && draft.trim() && !tooLong;

  function send(sentQuestion, sentDraft) {
    if (!canSend) return;
    const npcId = npc.id;
    action("question", { npcId, question: sentQuestion }, () => {
      updatePrivateDraft(npcId, "", sentDraft);
      setReview(null);
      if (clue) setConfrontation(null);
    });
  }

  useEffect(() => {
    setReview(null);
    if (confrontation) composerRef.current?.scrollIntoView({ block: "nearest" });
  }, [selectedNpc, confrontation]);

  useEffect(() => {
    if (chatRef.current) chatRef.current.scrollTop = chatRef.current.scrollHeight;
  }, [state, selectedNpc, narration.visibleLength, busy]);

  return <div className="conversation">
    <div className="chat-heading"><div><span className="eyebrow">私聊 · 只有你们两人听见</span>
      <h2>与{npc.name}单独聊聊</h2></div><span className="emotion">{npc.emotion}</span></div>
    <div className="npc-tabs">{state.npcs.map((person) => <button key={person.id} aria-pressed={npc.id === person.id}
      className={npc.id === person.id ? "active" : ""} disabled={Boolean(busy)} onClick={() => {
        setSelectedNpc(person.id);
        if (clue) {
          setConfrontation({ ...confrontation, npcId: person.id });
          composerRef.current?.focus();
        }
      }}>
      {person.name}<small>{person.role}</small></button>)}</div>
    {clue && <section className="confrontation" aria-label="线索对质">
      <span className="eyebrow">线索对质 · 尚未发送</span><h3>{clue.title}</h3>
      <p>{targetChosen ? `已选${npc.name}。编辑下方问题，再核对内容并确认发送。`
        : "先在上方选择一位 NPC，再编辑问题。选择线索不会自动发送或公开。"}</p>
      <details><summary>核对这条线索的原文</summary><p>{clue.summary}</p><p>{clue.detail}</p></details>
      <p className="muted">确认发送时，仅向所选 NPC 提供这一条线索和你的问题；不会附带其他手牌、角色秘密或公开给全桌。</p>
      <button type="button" className="small-button" disabled={Boolean(busy)} onClick={() => {
        setConfrontation(null); setReview(null);
      }}>取消对质，保留问题</button>
    </section>}
    <div className="messages" ref={chatRef} aria-live="polite">
      {!chats.length && <div className="empty-chat"><span>两个人，一场试探。</span>
        <p>可以交换经历、争取合作，也可以试探对方的秘密。</p><p>{npc.publicProfile}</p></div>}
      {chats.map((turn, index) => <div className="turn" key={`${npc.id}-${index}`}>
        {turn.question && <article className="message player-message"><span>{state.player.name} · 你</span><p>{turn.question}</p></article>}
        <article className="message"><span>{npc.name}{turn.initiator === "npc" ? " · 主动找你私聊" : ""}</span>
          <p>{narration.replyText(`${state.case.id}:private-${npc.id}-${index}`, turn.response)}</p>
          {turn.evidenceIds?.length > 0 && <div className="shared-clues">{turn.evidenceIds.map((id) => <span key={id}>
            私下交给你：{state.hand.find((item) => item.id === id)?.title || id} · 已放入我的剧本
          </span>)}</div>}
        </article>
      </div>)}
    </div>
    <form className="composer" onSubmit={(event) => {
      event.preventDefault();
      if (!canSend) return;
      if (clue) setReview({ npcId: npc.id, question, draft });
      else send(question, draft);
    }}>
      {error && <div className="private-error" role="alert"><strong>同桌暂时无法回应</strong>
        <p>{error.message}</p><p>尚未收到这轮的确认回复。你的问题仍在，可以编辑后明确重试，不会自动重发。</p>
        <details><summary>查看技术详情</summary><pre>{error.detail}</pre></details></div>}
      <textarea ref={composerRef} aria-label={`给${npc.name}的私聊`} maxLength={2000} value={draft}
        onChange={(event) => { updatePrivateDraft(npc.id, event.target.value); setReview(null); }}
        placeholder={!canPrivate ? "当前阶段未开放私聊；可以先保存问题。"
          : clue ? "围绕你选中的线索，写下想问对方的问题…" : "以你的角色开口，说些什么…"} disabled={Boolean(busy)} />
      {!canPrivate && <p className="composer-note">问题草稿仅自己可见，待开放私聊的阶段再发送。</p>}
      {canPrivate && state.pendingSpeakers.length > 0 && <p className="composer-note">
        {state.phaseKind === "discussion"
          ? "公聊暂歇时可以私聊或对质，不必等本轮结束；这里的回复不会自动接着推进桌上发言。"
          : "本轮还有同桌等待发言。可以先编辑并保留问题，待本轮结束后发送。"}</p>}
      {tooLong && <p className="composer-note" role="alert">线索原文与问题合计超过 2000 字，请缩短问题后再发送。</p>}
      <div><span>{clue ? "仅携带上面这一条线索；下一步仍需确认" : "这段话不会自动公开给其他人"}</span>
        <button className="primary" disabled={!canSend}>
          {clue ? "核对对质内容 →" : error ? "重试连接并发送 ↗" : "发送私聊 ↗"}</button></div>
      {review?.npcId === npc.id && clue && <section className="send-review" aria-label="确认对质内容">
        <h3>确认仅发送给{npc.name}？</h3><p>以下是将发送的完整内容。对方会知道这条线索的原文，但其他同桌不会自动知道。</p>
        <pre>{review.question}</pre>
        <div className="evidence-actions"><button type="button" disabled={Boolean(busy)} onClick={() => {
          setReview(null); composerRef.current?.focus();
        }}>返回修改</button>
          <button type="button" className="primary" disabled={!canSend || review.question !== question}
            onClick={() => send(review.question, review.draft)}>{error ? "确认重试连接并发送" : "确认发送对质"}</button></div>
      </section>}
    </form>
  </div>;
}
