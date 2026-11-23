import { AiServiceStatus } from "./AiServiceStatus.jsx";
import { challengeLabel, getLevelNumber, isChallengeAvailable, isVerified } from "../catalog.js";

export function RoleLobby({ state, busy, aiService, onStart, onStartKiller, onBack }) {
  const script = state.case;
  const playable = script.availability?.status === "ready";
  const level = getLevelNumber(script);
  const challengeAvailable = isChallengeAvailable(script);
  const killerEntryAvailable = playable && script.gameType !== "dungeon";
  return <main className="lobby">
    <button className="back-link" disabled={Boolean(busy)} onClick={onBack}>← 返回剧本库</button>
    <div className="lobby-intro">
      <span className="eyebrow">{script.playerCount} 人本 / {script.tags.join(" · ")} / {script.duration}</span>
      {level && <div className="level-meta"><strong>正式第 {level} 关</strong>
        <span className={`verification-badge${isVerified(script) ? " verified" : ""}`}>
          {isVerified(script) ? "已体验通过" : "待验证"}</span></div>}
      <h1>{script.title}<span className="lobby-title-note">{playable ? "选择你的身份" : "原作资料待补齐"}</span></h1>
      <p>{script.summary}</p>{playable && <p className="muted">领取一份私人剧本。其余 {script.playerCount - 1} 人由 AI 扮演，会隐瞒、交换线索、互相质疑，也会独立投票。</p>}
      {script.availability.note && <p className={playable ? "muted" : "material-note"}>{script.availability.note}</p>}
      {script.source && <details className="script-source"><summary>原作来源</summary>
        <p>{script.source.title} · {script.source.publisher}<br />{script.source.language}<br />{script.source.completeness}</p>
        {script.source.note && <p>{script.source.note}</p>}
        <a href={script.source.url} target="_blank" rel="noreferrer">打开官方{playable ? "来源" : "免费领取入口"} ↗</a>
      </details>}
    </div>
    <AiServiceStatus service={aiService} />
    <section className="killer-entry" aria-labelledby="killer-mode-title">
      <div><span className="eyebrow">{level ? "正式关卡 · 以凶手立场挑战" : "直接进入另一种立场"}</span><h2 id="killer-mode-title">{challengeLabel(script)}</h2>
        <p>{challengeAvailable ? "这是在原作基础上的凶手挑战改编。领取凶手私人剧本，在筹备阶段从有限方案中选择，承受线索后果，再与 AI 同桌博弈。选择和私聊承诺都不保证脱身。"
          : playable ? "直接领取本案凶手的私人剧本，掌握自己的作案经历。保护秘密、应对质疑，争取不被指认；其余角色由 AI 扮演。"
          : "完整凶手角色本与案情尚未取得，材料补齐后才能直接扮演凶手。"}</p></div>
      <button className="primary" disabled={Boolean(busy) || !killerEntryAvailable}
        onClick={() => onStartKiller(challengeAvailable ? "challenge" : "original")}>
        {killerEntryAvailable ? level ? "进入凶手挑战 →" : "直接扮演凶手 →" : playable ? "凶手挑战尚未开放" : "凶手角色本待补齐"}</button>
    </section>
    <h2>{level ? "忠实原作 · 自由选角" : "自由选择角色"}</h2>
    {level && <p className="catalog-note">按原作领取角色身份，体验原作案情；不进入凶手挑战的筹备改编。角色秘密仍只在领取私人剧本后可见。</p>}
    <div className="role-grid">{state.roles.map((role, index) => <button key={role.id}
      className={`role-card seat-${index % 4}`} disabled={Boolean(busy) || !playable} onClick={() => onStart(role.id)}>
      <span className="seat-number">席位 {String(index + 1).padStart(2, "0")}</span>
      <div className="portrait" aria-hidden="true"><span>{role.name[0]}</span></div>
      <span className="role-name">{role.name}</span><span className="role-title">{role.role}</span>
      <p>{role.publicProfile}</p><span className="take-role">{playable ? "领取剧本 ↗" : "私人角色本待补齐"}</span>
    </button>)}</div>
    <div className="lobby-footer">{playable ? state.phases.join(" → ") : "获取完整材料后才能入局"}<span>{script.mode.label}</span></div>
  </main>;
}
