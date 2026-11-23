import { EvidenceGrid } from "./EvidenceCard.jsx";
import { challengeLabel } from "../catalog.js";

export function BookPanel({ state, locked, action, onConfront }) {
  const player = state.player;
  const killerMode = state.playMode === "killer";
  const preparing = killerMode && state.storyVariant === "challenge" && state.preparation?.chosenId == null;
  return <div className="book-panel">
    {killerMode && <div className="secret"><h3>{preparing ? "案前读本 · 计划尚未执行"
      : state.storyVariant === "challenge" ? `${challengeLabel(state.case)} · 本局实际经历` : "凶手视角 · 你已知自己的罪行"}</h3>
      {preparing && <p>今晚的案件尚未发生。这里是你的身份、动机与筹备说明；确认方案后请重新阅读实际经历，不能把未执行的计划当作已经发生的线索。</p>}
      <p>核心目标是自保，避免自己被唯一指认。一人一票，你自己的票也计入；唯一最高票者被指认，最高票平票不形成唯一指认。</p>
      <p>可隐瞒行踪、试探别人知道什么、选择公开信息、争取盟友。搜证所得先由你持有；持有不等于独占，其他人可能独立知晓并公开。公开后他人可据此判断，私聊不自动向全桌公开。结盟或交换的口头承诺不等于系统执行。</p>
      {player.approach && <p><strong>你的个人应对：</strong>{player.approach}</p>}
    </div>}
    <section className="book-opening" aria-labelledby="opening-title">
      <span className="eyebrow">共同背景 · 所有人已知</span><h2 id="opening-title">开局之前，发生了什么</h2>
      <p>{state.case.opening || state.case.summary}</p>
      {state.case.timeline.length > 0 && <>
        <h3>公开的时间顺序</h3>
        <ol className="facts">{state.case.timeline.map((event) => <li key={`${event.time}:${event.title}`}>
          <strong>{event.time} · {event.title}</strong><p>{event.detail}</p>
        </li>)}</ol>
      </>}
    </section>
    <span className="eyebrow">私人剧本 · 只有你可见</span><h2>{player.name}的故事</h2>
    <p className="intro-text">{player.intro}</p>
    <div className="secret"><h3>你藏着的事</h3><p>{player.secret}</p></div>
    <h3>你记得的经过</h3><ul className="facts">{player.facts.map((fact) => <li key={fact}>{fact}</li>)}</ul>
    <h3>你想达成的目标</h3><ul className="goals">{player.goals.map((goal) => <li key={goal}>◇ {goal}</li>)}</ul>
    {!killerMode && player.approach && <><h3>被怀疑时如何应对</h3><p>{player.approach}</p></>}
    <h3>你与他们的关系</h3><div className="relations">{state.npcs.map((person) => <p key={person.id}>
      <strong>{person.name}</strong>{player.relationships[person.id]}</p>)}</div>
    <div className="section-title"><h3>你的线索 · {state.hand.length}</h3><span>私聊收到和搜到的线索 · 公聊时可选择公开</span></div>
    <EvidenceGrid items={state.hand} state={state} locked={locked} action={action} onConfront={onConfront} share />
  </div>;
}
