import { useId } from "react";
import "./animated-scene.css";

const settings = {
  rain: { title: "雨夜旧宅", subtitle: "雨落在窗外，灯还亮着。", colors: ["#172c34", "#070f17"], place: "OLD HOUSE" },
  train: { title: "雪夜列车", subtitle: "列车停在雪夜，风雪仍在窗外流动。", colors: ["#23364d", "#080f1c"], place: "NIGHT EXPRESS" },
  manor: { title: "庄园夜色", subtitle: "薄雾漫过庭院，烛火轻轻摇曳。", colors: ["#322942", "#100d1c"], place: "RAVENEL MANOR" },
  western: { title: "西部酒馆", subtitle: "落日沉入荒原，风沙掠过街道。", colors: ["#a46444", "#322333"], place: "WAY OUT WEST" },
};

function House({ manor = false }) {
  return <g>
    <path fill="#0c131c" d={manor ? "M240 305V160L310 112L380 160V210H455V128L520 72L585 128V210H690V165L760 110L830 165V305Z" : "M250 310V186L385 97L520 186V222H740V163L805 121L870 163V310Z"} />
    <path fill="#18212b" d={manor ? "M310 112L380 160H240ZM520 72L600 132H440ZM760 110L844 171H676Z" : "M385 97L540 198H230ZM805 121L890 173H720Z"} />
    <g className="scene-windows" fill="#dfad70">
      {[300, 350, 435, 485, 710, 760, 810].map((x, i) => <rect key={x} x={x} y={i < 4 ? 224 : 212} width="18" height="38" rx={manor ? 9 : 1} />)}
      {manor && <rect x="505" y="145" width="29" height="47" rx="15" />}
    </g>
    <path d="M565 307V250Q585 219 605 250V307" fill="#050b13" />
    <path d="M585 307L710 380H440Z" fill="#667483" opacity=".17" />
    <path d="M0 315Q190 270 340 303T650 300T1200 302V380H0Z" fill="#070f16" />
    <g stroke="#151d26" fill="none" strokeWidth="12">
      <path d="M114 340L127 138M124 223L62 159M126 198L192 114M1021 348L1010 101M1015 220L1084 153M1013 175L948 121" />
    </g>
    <g stroke="#343940" strokeWidth="2" opacity=".65">
      <path d="M0 331H1200M0 344H1200" />
      {Array.from({ length: 31 }, (_, i) => <path key={i} d={`M${i * 40} 320v39`} />)}
    </g>
  </g>;
}

function Rain() {
  return <>
    <House />
    <g className="scene-rainfall" stroke="#a8ced7" strokeWidth="1" opacity=".4">
      {Array.from({ length: 65 }, (_, i) => {
        const x = (i * 137) % 1300;
        const y = (i * 79) % 470 - 90;
        return <path key={i} d={`M${x} ${y}l-13 43`} />;
      })}
    </g>
    <g className="scene-droplets" stroke="#b9d1d5" strokeWidth="2" opacity=".23">
      {[80, 208, 450, 630, 946, 1140].map((x, i) => <path key={x} d={`M${x} ${i * 41}q-8 22 0 38t-3 32`} />)}
    </g>
  </>;
}

function Train() {
  return <>
    <circle cx="850" cy="75" r="29" fill="#e1e7dc" opacity=".55" />
    <g className="scene-landscape">
      {[0, 1200].map((offset) => <g key={offset} transform={`translate(${offset} 0)`}>
        <path d="M0 260L130 146L248 215L380 132L530 242L740 167L990 238L1140 140L1200 210V380H0Z" fill="#253645" />
        <path d="M0 298L130 237L330 271L535 218L770 294L1040 231L1200 291V380H0Z" fill="#14232c" />
        {[100, 325, 615, 880, 1110].map((x) => <path key={x} d={`M${x} 285v-50l-18 38h36l-18-38`} stroke="#0b1921" strokeWidth="5" fill="#0b1921" />)}
      </g>)}
    </g>
    <g className="scene-snow" fill="#e6edf7" opacity=".6">
      {Array.from({ length: 60 }, (_, i) => <circle key={i} cx={(i * 137) % 1200} cy={(i * 53) % 350 - 40} r={i % 3 === 0 ? 2 : 1} />)}
    </g>
    <g className="scene-carriage">
      <path fill="#0a1019" fillRule="evenodd" d="M0 0H1200V380H0ZM85 42V280H546V42ZM580 42V280H1115V42Z" />
      <path fill="#35404b" d="M78 35H1122V45H78ZM78 279H1122V289H78ZM548 34H578V290H548Z" />
      <path d="M100 60L280 260M190 48L380 266M680 48L880 266" stroke="#bbd3e7" strokeWidth="35" opacity=".035" />
      <rect x="0" y="300" width="1200" height="80" fill="#191d28" />
      <path d="M0 374V322Q130 300 260 328V380M930 380V330Q1070 300 1200 320" fill="#332c32" stroke="#776354" strokeWidth="2" />
      <path d="M418 380L454 332H746L782 380Z" fill="#58463b" />
      <ellipse cx="600" cy="330" rx="150" ry="9" fill="#9b7a56" />
      <g className="scene-lamp">
        <ellipse cx="600" cy="26" rx="170" ry="44" fill="#e9bc71" opacity=".07" />
        <path d="M570 0H630L640 24H560Z" fill="#dbc49a" />
      </g>
    </g>
  </>;
}

function Manor() {
  return <>
    <circle cx="940" cy="82" r="35" fill="#c5c3de" opacity=".55" />
    <House manor />
    <g className="scene-fog" fill="#adb1cb" opacity=".1">
      <ellipse cx="250" cy="310" rx="410" ry="32" /><ellipse cx="840" cy="334" rx="520" ry="38" />
    </g>
    <g fill="#25202c"><path d="M0 0H64V380H0ZM1136 0H1200V380H1136Z" /><path d="M0 0H1200V26H0Z" /></g>
    {[108, 1092].map((x) => <g key={x}>
      <ellipse className="scene-glow" cx={x} cy="260" rx="65" ry="90" fill="#e5a35d" opacity=".08" />
      <path d={`M${x - 22} 380l8-47h28l8 47Z`} fill="#8a7253" />
      <rect x={x - 6} y="280" width="12" height="53" fill="#c6ad8b" />
      <path className="scene-flame" style={{ transformOrigin: `${x}px 280px` }} d={`M${x} 280q-16-15 0-35q16 20 0 35`} fill="#ffcb7b" />
    </g>)}
  </>;
}

function Western() {
  return <>
    <circle cx="930" cy="133" r="65" fill="#ecb475" opacity=".65" />
    <path d="M0 243L160 223L225 170H340L380 241L660 230L730 195H860L909 253L1200 222V380H0Z" fill="#603f42" />
    <path d="M0 297Q300 245 650 278T1200 260V380H0Z" fill="#a06c4c" />
    <g fill="#322b2b" stroke="#b1875c" strokeWidth="2">
      <path d="M310 330V151H360V110H610V151H662V330Z" />
      <path d="M90 314V201H240V314ZM765 322V202H1000V322Z" />
    </g>
    <g stroke="#b1875c" opacity=".22">
      {Array.from({ length: 12 }, (_, i) => <path key={i} d={`M310 ${165 + i * 13}h352`} />)}
    </g>
    <rect x="397" y="126" width="181" height="40" fill="#664937" stroke="#a98054" />
    <text x="487" y="153" textAnchor="middle" fill="#ddbc89" fontFamily="Georgia, serif" fontSize="22" letterSpacing="5">SALOON</text>
    <g className="scene-windows" fill="#edb36b"><rect x="345" y="213" width="50" height="65" /><rect x="577" y="213" width="50" height="65" /></g>
    <rect x="442" y="201" width="90" height="129" fill="#181a21" />
    <g className="scene-saloon-doors" fill="#866045" stroke="#bc8c5e"><path d="M445 235Q465 248 483 238V293H445Z" /><path d="M491 238Q510 248 529 235V293H491Z" /></g>
    <path d="M310 294H662M322 294V339M651 294V339" stroke="#b58c62" strokeWidth="7" />
    <path d="M1070 326V236Q1055 221 1055 243V277H1093V254Q1093 242 1101 254V288H1070" stroke="#303a32" strokeWidth="12" fill="none" />
    <g className="scene-dust" fill="#efcc91" opacity=".16"><ellipse cx="210" cy="338" rx="350" ry="15" /><ellipse cx="850" cy="355" rx="310" ry="19" /></g>
    <g className="scene-tumbleweed" stroke="#634b35" fill="none" strokeWidth="2">
      <circle cx="0" cy="0" r="20" /><ellipse cx="0" cy="0" rx="10" ry="21" /><path d="M-19-6L18 11M-16 15L13-17M-20 2H20" />
    </g>
  </>;
}

export function SceneArtwork({ theme, paused = false, phaseKind = "reading", compact = false }) {
  const id = useId().replace(/:/g, "");
  const config = settings[theme] || settings.rain;
  return <div className={`scene-art scene-${theme}${paused ? " scene-paused" : ""}${compact ? " scene-compact" : ""}`} data-phase={phaseKind} aria-hidden="true">
    <svg viewBox="0 0 1200 380" preserveAspectRatio="xMidYMid slice" focusable="false">
      <defs>
        <linearGradient id={`${id}-sky`} x2="0" y2="1"><stop stopColor={config.colors[0]} /><stop offset="1" stopColor={config.colors[1]} /></linearGradient>
        <radialGradient id={`${id}-vignette`}><stop offset=".3" stopColor="#000" stopOpacity="0" /><stop offset="1" stopColor="#000" stopOpacity=".55" /></radialGradient>
      </defs>
      <rect width="1200" height="380" fill={`url(#${id}-sky)`} />
      <g className="scene-world">
        {theme === "train" ? <Train /> : theme === "manor" ? <Manor /> : theme === "western" ? <Western /> : <Rain />}
      </g>
      <rect className="scene-lightning" width="1200" height="380" fill="#c5def5" />
      <rect width="1200" height="380" fill={`url(#${id}-vignette)`} />
    </svg>
  </div>;
}

export function AnimatedScene({ state, paused, onToggle }) {
  const theme = state.case.theme;
  const config = settings[theme] || settings.rain;
  return <section className="scene-banner" aria-label={`${config.title}动画场景`}>
    <SceneArtwork theme={theme} phaseKind={state.phaseKind} paused={paused} />
    <div className="scene-caption">
      <span className="scene-location" key={state.phaseKind}>{config.place} / {state.player ? `ACT ${String(state.phase).padStart(2, "0")}` : "PROLOGUE"}</span>
      <h2>{config.title}</h2><p>{config.subtitle}</p>
    </div>
    <div className="scene-toolbar"><span>{state.player ? state.phaseLabel : "故事即将开始"}</span>
      <button aria-pressed={paused} onClick={onToggle}>{paused ? "播放场景" : "暂停场景"}</button>
    </div>
  </section>;
}
