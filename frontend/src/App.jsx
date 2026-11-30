import { useEffect, useState } from "react";
import { useGame } from "./hooks/useGame.js";
import { useNarration } from "./hooks/useNarration.js";
import { ScriptLibrary } from "./components/ScriptLibrary.jsx";
import { RoleLobby } from "./components/RoleLobby.jsx";
import { GameWorkspace } from "./components/GameWorkspace.jsx";
import { VoiceSettings } from "./components/VoiceSettings.jsx";
import { AnimatedScene } from "./components/AnimatedScene.jsx";
import { AccountForm, AccountGate } from "./components/AccountGate.jsx";
import { useAuth } from "./hooks/useAuth.js";

export default function App() {
  const auth = useAuth();
  if (auth.loading) return <div className="loading">正在确认入局身份…</div>;
  if (!auth.user) return <AccountGate auth={auth} />;
  return <AuthenticatedApp key={auth.user.id} auth={auth} />;
}

function AuthenticatedApp({ auth }) {
  const narration = useNarration();
  const game = useGame(narration.showReply, auth.user.id);
  const { state, screen, busy, error } = game;
  const [confirmReset, setConfirmReset] = useState(false);
  const [voiceSettings, setVoiceSettings] = useState(false);
  const [scenePaused, setScenePaused] = useState(false);
  const [registerGuest, setRegisterGuest] = useState(false);
  const [exitGuest, setExitGuest] = useState(false);
  const theme = screen === "library" ? "library" : state?.case.theme || "rain";

  useEffect(() => {
    document.title = screen === "library" ? "局中人 | AI 陪玩剧本杀" : `${state?.case.title || "局中人"} | AI 陪玩剧本杀`;
  }, [screen, state?.case.title]);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [screen, state?.case.id, state?.player?.id]);

  useEffect(() => {
    if (!auth.user.isGuest) { setRegisterGuest(false); setExitGuest(false); }
  }, [auth.user.isGuest]);

  function openLibrary() {
    narration.clear();
    game.openLibrary();
  }

  function selectScript(id) {
    narration.clear();
    game.selectScript(id);
  }

  return <div className={`app theme-${theme}${scenePaused ? " animation-paused" : ""}`}>
    {theme === "rain" && <div className="rain" aria-hidden="true" />}
    <div className="ambient" aria-hidden="true" />
    <header className="topbar">
      <button className="brand" disabled={Boolean(busy)} onClick={openLibrary}>局中人<span>AI 陪玩剧本杀</span></button>
      <div className="header-actions">
        <span className="account-name" aria-label="当前账号">{auth.user.username}</span>
        <button disabled={auth.busy} onClick={() => auth.user.isGuest ? setExitGuest(true) : auth.logout()}>
          {auth.user.isGuest ? "退出游客" : "退出登录"}</button>
        <span className="live-dot" /><span>一人入局 · AI 同桌</span>
        {screen === "library" && <button aria-pressed={scenePaused} onClick={() => setScenePaused((value) => !value)}>{scenePaused ? "播放场景" : "暂停场景"}</button>}
        {screen !== "library" && <button disabled={Boolean(busy)} onClick={openLibrary}>剧本库</button>}
        {narration.supported && <button aria-pressed={narration.voice} onClick={narration.toggleVoice}>语音{narration.voice ? "开" : "关"}</button>}
        {narration.supported && state && screen !== "library" && <button onClick={() => setVoiceSettings(true)}>人物声音</button>}
        {state?.player && screen === "game" && <button disabled={Boolean(busy)} onClick={() => setConfirmReset(true)}>重开本剧本</button>}
      </div>
    </header>
    {auth.user.isGuest && <div className="guest-notice" role="status">
      <p>游客体验 · 再次打开本浏览器可继续；退出游客、清除浏览器数据或身份到期后无法找回这份进度。</p>
      <button disabled={auth.busy} onClick={() => setRegisterGuest(true)}>注册并保留进度</button>
    </div>}

    {(error || auth.error) && <div className="error" role="alert">{error || auth.error}
      {!state && <button onClick={() => window.location.reload()}>重新连接</button>}
    </div>}
    {!state && <div className="loading">{error ? "暂时无法连接剧本库。" : "正在打开故事陈列室…"}</div>}
    {state && screen !== "library" && <AnimatedScene state={state} paused={scenePaused} onToggle={() => setScenePaused((value) => !value)} />}
    {state && screen === "library" && <>
      {busy && <div className="library-status status" role="status"><span className="spinner" />{busy}</div>}
      <ScriptLibrary scripts={game.scripts} busy={busy} onSelect={selectScript} paused={scenePaused} />
    </>}
    {state && screen === "lobby" && <RoleLobby state={state} busy={busy}
      aiService={game.aiService}
      onBack={openLibrary} onStart={(roleId) => game.action("start", { roleId })}
      onStartKiller={(variant) => game.action("start-killer", { variant })} />}
    {state?.player && screen === "game" && <GameWorkspace key={`${state.case.id}:${state.player.id}`} game={game} narration={narration} />}

    {voiceSettings && state && <VoiceSettings state={state} narration={narration} onClose={() => setVoiceSettings(false)} />}
    {registerGuest && auth.user.isGuest && <div className="dialog-backdrop" onClick={() => {
      if (!auth.busy) setRegisterGuest(false);
    }}>
      <div className="guest-register" role="dialog" aria-modal="true" aria-labelledby="account-title"
        onClick={(event) => event.stopPropagation()} onKeyDown={(event) => {
          if (event.key === "Escape" && !auth.busy) setRegisterGuest(false);
        }}>
        <button className="back-link" disabled={auth.busy} onClick={() => setRegisterGuest(false)}>← 继续游客体验</button>
        <AccountForm auth={auth} promoting />
      </div>
    </div>}
    {exitGuest && <div className="dialog-backdrop">
      <section className="confirm-dialog" role="dialog" aria-modal="true" aria-labelledby="exit-guest-title">
        <h2 id="exit-guest-title">退出游客体验？</h2>
        <p>退出后无法再找回这个游客的进度。可以先注册账号，把当前故事保存下来。</p>
        <div><button disabled={auth.busy} onClick={() => setExitGuest(false)}>继续游玩</button>
          <button disabled={auth.busy} onClick={() => { setExitGuest(false); setRegisterGuest(true); }}>注册并保留</button>
          <button disabled={auth.busy} onClick={auth.logout}>确认退出游客</button></div>
      </section>
    </div>}
    {confirmReset && <div className="dialog-backdrop" onClick={() => setConfirmReset(false)}>
      <section className="confirm-dialog" role="dialog" aria-modal="true" aria-labelledby="reset-title"
        onClick={(event) => event.stopPropagation()} onKeyDown={(event) => {
          if (event.key === "Escape") setConfirmReset(false);
        }}>
        <span className="eyebrow">重新入局</span><h2 id="reset-title">重开《{state.case.title}》？</h2>
        <p>本剧本的进度、聊天和线索会清空。其他剧本的进度继续保留。</p>
        <div><button autoFocus onClick={() => setConfirmReset(false)}>继续当前局</button>
          <button className="primary" onClick={() => {
            setConfirmReset(false); narration.clear(); game.action("reset");
          }}>确认重开</button></div>
      </section>
    </div>}
    <footer className="site-footer">每个人说的话，都只是故事的一部分。</footer>
  </div>;
}
