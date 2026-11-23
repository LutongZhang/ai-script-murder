import { useEffect, useState } from "react";
import { BookPanel } from "./BookPanel.jsx";
import { PrivateChat } from "./PrivateChat.jsx";
import { SearchPanel } from "./SearchPanel.jsx";
import { TablePanel } from "./TablePanel.jsx";
import { PrivateInvitations } from "./PrivateInvitations.jsx";
import { AccusationReminder } from "./AccusationReminder.jsx";
import { AiServiceStatus } from "./AiServiceStatus.jsx";
import { PreparationPanel } from "./PreparationPanel.jsx";
import { challengeLabel, getLevelNumber } from "../catalog.js";

function phaseTab(state) {
  if (state.phaseKind === "preparation" && state.playMode === "killer" && state.storyVariant === "challenge") return "preparation";
  return ({ reading: "book", exchange: "private", search: "search" })[state.phaseKind] || "table";
}

export function GameWorkspace({ game, narration }) {
  const { state, busy, action, privateErrors, resumeTurns } = game;
  const [tab, setTab] = useState(phaseTab(state));
  const [selectedNpc, setSelectedNpc] = useState(state.npcs[0]?.id);
  const [confirmAccusation, setConfirmAccusation] = useState(false);
  const [confrontation, setConfrontation] = useState(null);
  const pending = state.pendingSpeakers.length > 0;
  const nextSpeaker = state.roles.find((person) => person.id === state.pendingSpeakers[0]);
  const locked = Boolean(busy || pending);
  const investigationLocked = Boolean(busy || (pending && state.phaseKind !== "discussion"));
  const hasPreparation = state.playMode === "killer" && state.storyVariant === "challenge"
    && Boolean(state.preparation || state.phaseKind === "preparation");
  const needsPreparation = state.phaseKind === "preparation" && state.preparation?.chosenId == null;
  const level = getLevelNumber(state.case);
  const modeLabel = state.playMode === "killer"
    ? state.storyVariant === "challenge" ? challengeLabel(state.case) : level ? "忠实原作 · 凶手视角" : "凶手练习"
    : level ? "忠实原作" : "";
  useEffect(() => {
    setTab(phaseTab(state));
  }, [state.phaseKind, state.storyVariant]);
  function confront(item) {
    if (busy || !state.hand.some((clue) => clue.id === item.id)) return;
    setConfrontation({ evidenceId: item.id, npcId: "" });
    setTab("private");
    game.aiService.refresh();
  }
  const props = { state, busy, locked, action, privateErrors, narration, selectedNpc, setSelectedNpc,
    investigationLocked, privateDrafts: game.privateDrafts, updatePrivateDraft: game.updatePrivateDraft, onConfront: confront };
  const tabs = [
    ...(hasPreparation ? [["preparation", "我的筹备", state.preparation?.chosenId == null ? "有限方案 · 核对后确认" : "本局已采用的方案"]] : []),
    ["book", "我的剧本", "身份 · 经历 · 个人目标"],
    ["private", "单独聊聊", `${state.npcs.length} 位角色，独立对话`],
    ["search", state.phaseKind === "discussion" && state.allowedActions.includes("search") ? "去补查" : "去搜证",
      state.allowedActions.includes("search") ? `本阶段剩余 ${state.searchesLeft} 次` : "本阶段未开放"],
    ["table", state.phaseKind === "reveal" ? "投票与复盘" : "回到桌上", "公共讨论 · 公开线索"],
  ];
  return <main className="game">
    <section className="round-header"><div>
      <span className="eyebrow">{level ? `第 ${level} 关 / ` : ""}{state.case.title} / {modeLabel ? `${modeLabel} / ` : ""}你是 {state.player.name} · {state.player.role}</span>
      <h1>{state.phaseLabel}<span>第 {state.phase} 幕</span></h1><p>{state.objective}</p></div>
      {state.nextPhase && <button className="primary" disabled={locked || needsPreparation}
        onClick={() => {
          if (state.nextPhase.kind === "accusation") setConfirmAccusation(true);
          else action("advance", {}, (data) => setTab(phaseTab(data)));
        }}>
        进入{state.nextPhase.label} →</button>}
    </section>
    <ol className="phase-track">{state.phases.map((label, index) => <li key={`${index}:${label}`}
      className={index + 1 === state.phase ? "current" : index + 1 < state.phase ? "complete" : ""}
      aria-current={index + 1 === state.phase ? "step" : undefined}>
      <span>{index + 1 < state.phase ? "✓" : `0${index + 1}`}</span>{label}</li>)}</ol>
    <div className="workspace">
      <aside className="sidebar">
        <div className="your-seat"><span className="eyebrow">你的席位</span><h2>{state.player.name}</h2><p>{state.player.role} · 由你扮演</p></div>
        <nav aria-label="游戏区域">{tabs.map(([id, title, subtitle]) => <button key={id} className={tab === id ? "active" : ""}
          aria-current={tab === id ? "page" : undefined} onClick={() => {
            setTab(id);
            if (id === "private") game.aiService.refresh();
          }}>{title}<span>{subtitle}</span></button>)}</nav>
        <div className="seated"><span className="eyebrow">与你同桌</span>{state.npcs.map((person, index) => <div className="seated-person" key={person.id}>
          <span className={`mini-avatar seat-${index % 4}`}>{person.name[0]}</span>
          <span>{person.name}<small>{person.role}</small></span><span className="ai-badge">AI</span>
        </div>)}</div>
      </aside>
      <section className="main-panel">
        <AiServiceStatus service={game.aiService} />
        {busy && <div className="status" role="status"><span className="spinner" />{busy}</div>}
        {pending && !busy && <div className="resume"><p>
          {state.phaseKind === "accusation"
            ? `还有 ${state.pendingSpeakers.length} 位角色尚未完成秘密指认；继续后收齐所有票，再一起揭晓。`
            : `下一位是${nextSpeaker?.name || "同桌"}，本轮还剩 ${state.pendingSpeakers.length} 位。每次只接一位；你可以先插话、私聊、出示线索或使用已开放的搜证。进入下一幕仍需完成本轮发言。`}</p>
          <button className="primary" onClick={resumeTurns}>{state.phaseKind === "accusation"
            ? "继续秘密指认" : `听${nextSpeaker?.name || "下一位"}发言`}</button></div>}
        {game.initiativeError && state.allowedActions.includes("initiative") && <div className="resume" role="alert">
          <p>主动私聊暂未完成：{game.initiativeError}</p>
          <button disabled={investigationLocked} onClick={game.assessInitiative}>重试邀约判断</button>
        </div>}
        <PrivateInvitations invitations={state.privateInvitations}
          disabled={investigationLocked || !state.allowedActions.includes("private")}
          onRespond={(invitation, decision) => action("invitation-response", { invitationId: invitation.id, decision }, () => {
            if (decision === "accept") { setSelectedNpc(invitation.npcId); setTab("private"); }
          })} />
        {hasPreparation && <div hidden={tab !== "preparation"}><PreparationPanel
          key={state.case.id} state={state} locked={locked} action={action} onReadBook={() => setTab("book")} /></div>}
        <div hidden={tab !== "book"}><BookPanel {...props} locked={investigationLocked} /></div>
        <div hidden={tab !== "private"}><PrivateChat {...props} locked={investigationLocked} confrontation={confrontation}
          setConfrontation={setConfrontation} /></div>
        <div hidden={tab !== "search"}><SearchPanel {...props} locked={investigationLocked} /></div>
        <div hidden={tab !== "table"}><TablePanel {...props} onSearch={() => setTab("search")} /></div>
      </section>
    </div>
    {confirmAccusation && state.nextPhase?.kind === "accusation" && <AccusationReminder
      readiness={state.accusationReadiness} nextLabel={state.nextPhase.label} locked={locked}
      onContinue={() => setConfirmAccusation(false)}
      onConfirm={(finalStatement) => action("advance", { confirmAccusation: true, finalStatement }, (data) => {
        setConfirmAccusation(false); setTab(phaseTab(data));
      })} />}
  </main>;
}
