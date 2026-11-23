import { useEffect, useRef, useState } from "react";
import { EvidenceGrid } from "./EvidenceCard.jsx";

export function SearchPanel({ state, locked, action, onConfront }) {
  const [result, setResult] = useState(null);
  const resultRef = useRef(null);
  const followup = state.phaseKind === "discussion" && state.allowedActions.includes("search");
  const canSearch = state.allowedActions.includes("search");
  const availableCount = state.locations.filter((location) => location.available && !location.searched).length;
  const actualLeft = Math.min(state.searchesLeft, availableCount);

  useEffect(() => {
    if (result) {
      resultRef.current?.focus({ preventScroll: true });
      resultRef.current?.scrollIntoView({ block: "nearest" });
    }
  }, [result]);

  function search(location) {
    const heldIds = new Set(state.hand.map((item) => item.id));
    action("search", { locationId: location.id }, (data) => {
      const outcome = data.searchResult;
      const items = outcome?.evidence || data.hand.filter((item) => !heldIds.has(item.id));
      const knownCount = outcome ? outcome.alreadyHeldIds.length : null;
      setResult({
        locationName: location.name, items, knownCount,
        newCount: items.length - (knownCount || 0), cost: outcome?.cost ?? 1,
      });
    });
  }

  return <div>
    <span className="eyebrow">{state.case.locationLabel}{followup ? "补查" : "搜证"}</span>
    <h2>{followup ? "补查尚未搜索的地点" : "去哪里看看？"}</h2>
    <p className="muted">{canSearch ? `每搜索一个地点消耗 1 次配额，即使线索已持有也会消耗次数。本阶段剩余配额 ${state.searchesLeft} 次，其中还能搜索 ${actualLeft} 个已开放地点。发现先只放入你的手牌。`
      : `本局共可搜索 ${state.case.searchLimit} 个地点，开放阶段以剧本流程为准；发现保留在私人剧本中。`}</p>
    {result && <section className="search-result" ref={resultRef} tabIndex={-1} aria-label="本次搜索结果">
      <div role="status"><span className="eyebrow">本次发现 · 仅你可见，除非此前已公开</span>
        <h3>已搜索{result.locationName} · 新增 {result.newCount} 条线索</h3>
        <p>本次消耗 {result.cost} 次搜索配额。{result.knownCount > 0
          ? `其中 ${result.knownCount} 条线索此前已持有，不重复加入手牌，但搜索仍消耗次数。` : ""}
          {canSearch ? `本阶段剩余 ${state.searchesLeft} 次配额，可搜索 ${actualLeft} 个地点。`
          : "当前阶段不开放继续搜索。"}</p></div>
      {result.items.length > 0 ? <EvidenceGrid items={result.items} state={state} locked={locked} action={action}
        onConfront={onConfront} expanded share />
        : <p>这次没有新增到手牌的线索；已知线索也会消耗搜索次数。已持有的线索仍保留在下方，不重复算作新发现。</p>}
      <p className="muted">{actualLeft > 0 ? "下一步：读清原文，再选择继续搜索，或拿一条线索找 NPC 核对。"
        : "下一步：读清已有线索，选择 NPC 编辑对质问题，或回到桌上决定是否公开。"}
        {!state.allowedActions.includes("private") && "当前阶段未开放私聊，可先选择对方并保留问题草稿，待开放后发送。"}</p>
    </section>}
    <div className="location-grid">{state.locations.map((location, index) => <button className="location" key={location.id}
      disabled={locked || !location.available || location.searched || !state.searchesLeft}
      onClick={() => search(location)}>
      <span className="eyebrow">地点 / {String(index + 1).padStart(2, "0")}</span>
      <h3>{location.name}</h3><p>{location.description}</p>
      <span className="take-role">{location.searched ? "已搜过 ✓" : !location.available ? "本阶段未开放"
        : !state.searchesLeft ? "本阶段次数已用完" : "搜索这里 ↗"}</span>
    </button>)}</div>
    <div className="section-title"><h3>你的线索 · {state.hand.length}</h3><span>公聊时由你决定是否公开</span></div>
    <EvidenceGrid items={state.hand} state={state} locked={locked} action={action} onConfront={onConfront} share />
  </div>;
}
