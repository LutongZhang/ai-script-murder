import { SceneArtwork } from "./AnimatedScene.jsx";
import { LEVEL_COUNT, challengeLabel, getLevelNumber, isVerified } from "../catalog.js";

function ScriptCards({ scripts, busy, onSelect, paused, materials = false }) {
  return <div className="script-grid">{scripts.map((script) => {
    const level = getLevelNumber(script);
    const playable = script.availability?.status === "ready";
    return <button
      className={`script-card theme-${script.theme}`} key={script.id} disabled={Boolean(busy)}
      data-level-number={level || undefined} onClick={() => onSelect(script.id)}>
      <div className="script-cover" aria-hidden="true">
        <SceneArtwork theme={script.theme} compact paused={paused} />
        <span className="cover-index">{level ? `LEVEL / ${String(level).padStart(2, "0")}` : materials ? "MATERIALS" : "PRACTICE"}</span>
        <span className="cover-caption">{script.locationLabel} · {script.playerCount} 人本</span>
      </div>
      <div className="script-body">
        {level && script.campaign?.title && <span className="campaign-title">{script.campaign.title}</span>}
        {level && <div className="level-meta"><strong>第 {level} 关 · {challengeLabel(script)}</strong>
          <span className={`verification-badge${isVerified(script) ? " verified" : ""}`}>
            {isVerified(script) ? "已体验通过" : "待验证"}</span></div>}
        <div className="script-meta"><span>{playable ? script.difficulty : "待补齐原作"}</span><span>{script.duration}</span></div>
        <h3>{script.title}</h3><p className="script-subtitle">{script.subtitle}</p>
        <p className="script-description">{script.summary}</p>
        <div className="script-tags">{(script.tags || []).map((tag) => <span key={tag}>{tag}</span>)}</div>
        <div className="script-bottom">
          <span>{script.progress?.started ? `${script.progress.playerName} · ${script.progress.phaseLabel}`
            : playable ? `${script.playerCount - 1} 位 AI 陪玩 · ${level ? challengeLabel(script) : script.mode.label}` : "资料待补齐 · 不计入正式关卡"}</span>
          <strong>{script.progress?.started ? "继续这一局" : playable ? level ? "查看关卡入口" : "选择剧本" : "查看资料"} ↗</strong>
        </div>
      </div>
    </button>;
  })}</div>;
}

export function ScriptLibrary({ scripts, busy, onSelect, paused }) {
  const levels = scripts.filter((script) => getLevelNumber(script) !== null)
    .sort((a, b) => getLevelNumber(a) - getLevelNumber(b));
  const materials = scripts.filter((script) => script.availability?.status === "awaiting_materials");
  const practices = scripts.filter((script) => getLevelNumber(script) === null && script.availability?.status !== "awaiting_materials");
  const verified = levels.filter(isVerified).length;
  const props = { busy, onSelect, paused };
  return <main className="library">
    <section className="library-intro">
      <div><span className="eyebrow">独自赴约 · 与 AI 同桌</span>
        <h1>挑一个故事，<br /><em>成为局中人。</em></h1>
        <p>正式关卡，从凶手的立场入局。选定有限的筹备方案，<br />面对真实线索和独立指认；也可以选择忠实原作的角色体验。</p>
      </div>
      <div className="library-note"><span>入局须知 / 01</span><p>私人剧本只属于你。<br />选择会留下后果。<br />同桌不会替你保证胜利。</p><small>角色对话由 AI 实时生成</small></div>
    </section>
    <section className="catalog-section" aria-labelledby="official-levels-title">
      <div className="library-heading"><h2 id="official-levels-title">正式关卡</h2><span>已收录 {levels.length} / {LEVEL_COUNT} 关</span></div>
      <p className="catalog-note">按第 1–10 关排列。已体验通过 {verified} 关，待验证 {levels.length - verified} 关。
        只有完成体验验收的关卡才标记通过；你的本局进度不等于关卡验收。</p>
      {levels.length ? <ScriptCards scripts={levels} {...props} /> : <p className="catalog-empty">
        正式关卡尚未收录。完整材料到位后会在这里展示，不用练习本凑数。
      </p>}
    </section>
    {practices.length > 0 && <section className="catalog-section" aria-labelledby="practice-title">
      <div className="library-heading"><h2 id="practice-title">原有练习与其他故事</h2><span>{practices.length} 个剧本 · 不计入正式 10 关</span></div>
      <ScriptCards scripts={practices} {...props} />
    </section>}
    {materials.length > 0 && <section className="catalog-section" aria-labelledby="materials-title">
      <div className="library-heading"><h2 id="materials-title">资料待补齐</h2><span>暂不能开局 · 不计入正式 10 关</span></div>
      <ScriptCards scripts={materials} materials {...props} />
    </section>}
    <p className="library-footnote">各剧本的进度自动保存在你的账号中。离开故事或退出登录，都可以回来继续。</p>
  </main>;
}
