import { useState } from "react";

export function PreparationPanel({ state, locked, action, onReadBook }) {
  const [selectedId, setSelectedId] = useState("");
  if (state.playMode !== "killer" || state.storyVariant !== "challenge") return null;
  const { choices = [], chosenId } = state.preparation || {};
  const confirmed = chosenId !== null && chosenId !== undefined;
  const active = state.phaseKind === "preparation";
  const selected = choices.find((choice) => choice.id === (confirmed ? chosenId : selectedId));

  return <section className="preparation-panel" aria-labelledby="preparation-title">
    <span className="eyebrow">凶手私人筹备 · 只有你可见</span>
    <h2 id="preparation-title">在入局前，选定你的方案</h2>
    <p>你只能从本关提供的有限方案中选择。每个方案都有取舍，会影响本局之后可被搜到或核对的线索；具体影响见方案说明。</p>
    <p className="muted">选择不保证脱身。同桌仍会搜证、质疑并独立投票，私聊中的合作承诺也不等于替你锁定指认。</p>
    <button className="small-button" onClick={onReadBook}>{confirmed ? "阅读执行后的私人剧本 →" : "先读我的私人剧本 →"}</button>

    {!choices.length && <div className="material-note" role="status">
      筹备方案暂未就绪。可以先阅读私人剧本；没有方案时不会替你选择。
    </div>}
    {choices.length > 0 && <fieldset className="preparation-options" disabled={locked || confirmed || !active}>
      <legend>{confirmed ? "本局已确认的方案" : "选择一个方案，核对后再确认"}</legend>
      {choices.map((choice, index) => <label key={choice.id}
        className={`preparation-choice${selected?.id === choice.id ? " selected" : ""}`}>
        <input type="radio" name="preparation-option" value={choice.id}
          checked={selected?.id === choice.id} onChange={() => setSelectedId(choice.id)} />
        <span><small>方案 {String(index + 1).padStart(2, "0")}</small>
          <strong>{choice.title}</strong><span className="preparation-summary">{choice.summary}</span></span>
      </label>)}
    </fieldset>}
    {confirmed ? <div className="preparation-confirmed" role="status">
      <strong>本局方案已确认{selected ? `：${selected.title}` : ""}</strong>
      <p>{active ? "方案已执行，案件已经发生。先重新阅读实际经历，再使用上方阶段按钮进入调查。" : "这是本局已采用的筹备方案。继续按当前阶段调查与交流。"}确认方案不是通关，结局在所有指认完成后揭晓。</p>
    </div> : active ? <div className="preparation-submit">
      <p>{selected ? `待确认：${selected.title}。尚未影响本局线索。` : "先选择并读清一个方案，再确认采用。"}</p>
      <button className="primary" disabled={locked || !selected}
        onClick={() => action("prepare", { optionId: selected.id })}>确认采用此方案</button>
    </div> : <p className="composer-note">当前是案前读本，可以先核对身份与方案。进入案前筹备后才能确认采用。</p>}
  </section>;
}
