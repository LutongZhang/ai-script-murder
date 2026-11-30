import { useEffect, useState } from "react";

export function AccountForm({ auth, promoting = false }) {
  const [mode, setMode] = useState(promoting ? "register" : "login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState("");
  const registering = mode === "register";
  return <section className="account-card" aria-labelledby="account-title">
        {!promoting && <div className="account-tabs">
          <button disabled={auth.busy} aria-pressed={!registering} onClick={() => {
            setMode("login"); setError(""); setPassword(""); setConfirmation("");
          }}>登录</button>
          <button disabled={auth.busy} aria-pressed={registering} onClick={() => {
            setMode("register"); setError(""); setPassword(""); setConfirmation("");
          }}>注册账号</button>
        </div>}
        <h2 id="account-title">{promoting ? "保留这段故事" : registering ? "领取你的入局身份" : "欢迎回到故事里"}</h2>
        <p className="muted">{promoting ? "注册后保留全部游客进度，以后可以在其他设备登录继续。"
          : registering ? "创建账号后即可选本入局。" : "登录后继续自己的进度，也可以开启新的故事。"}</p>
        <form onSubmit={(event) => {
          event.preventDefault();
          if (registering && password !== confirmation) { setError("两次输入的密码不一致。"); return; }
          setError("");
          auth.submit(mode, username, password);
        }}>
          <label htmlFor="account-username">用户名</label>
          <input id="account-username" name="username" autoComplete="username" required minLength={3} maxLength={24}
            pattern="[A-Za-z0-9_]{3,24}" value={username} disabled={auth.busy}
            onChange={(event) => setUsername(event.target.value)} placeholder="3–24 位字母、数字或下划线" />
          <label htmlFor="account-password">密码</label>
          <input id="account-password" name="password" type="password" required minLength={8} maxLength={128}
            autoComplete={registering ? "new-password" : "current-password"} value={password} disabled={auth.busy}
            onChange={(event) => setPassword(event.target.value)} placeholder="至少 8 个字符" />
          {registering && <><label htmlFor="account-confirmation">确认密码</label>
            <input id="account-confirmation" name="confirmation" type="password" autoComplete="new-password"
              required minLength={8} maxLength={128} value={confirmation} disabled={auth.busy}
              onChange={(event) => setConfirmation(event.target.value)} /></>}
          {(error || auth.error) && <p className="account-error" role="alert">{error || auth.error}</p>}
          <button className="primary" disabled={auth.busy}>
            {auth.busy ? "正在连接…" : promoting ? "注册并保留进度 →" : registering ? "注册并入局 →" : "登录并继续 →"}
          </button>
        </form>
        {!promoting && <div className="guest-entry">
          <button disabled={auth.busy} onClick={auth.guest}>游客入局 · 免注册 →</button>
          <p>游客也有独立存档，之后可以注册账号保留进度。</p>
        </div>}
        <p className="account-note">{promoting ? "不会重开游戏，也不会改变你当前的角色。" : "游戏进度会自动保存；退出账号不会清空故事。"}</p>
      </section>;
}

export function AccountGate({ auth }) {
  useEffect(() => { document.title = "登录 | 局中人"; }, []);
  return <div className="app theme-library">
    <div className="ambient" aria-hidden="true" />
    <header className="topbar"><span className="brand">局中人<span>AI 陪玩剧本杀</span></span></header>
    <main className="account-page">
      <div className="account-intro"><span className="eyebrow">每个人，都有自己的故事</span>
        <h1>入局，<br />成为故事里的人。</h1>
        <p>选择身份，与 AI 同桌。<br />登录继续故事，也可以先以游客身份体验。</p>
      </div>
      <AccountForm auth={auth} />
    </main>
    <footer className="site-footer">每个人说的话，都只是故事的一部分。</footer>
  </div>;
}
