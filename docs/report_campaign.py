"""Build a reviewable campaign report from immutable playtest exports."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.scripts import SCRIPT_DIR, validate_script
from campaign_verify import story

DEST = ROOT / "docs/playtests/ten-levels"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def vote_count_text(entry):
    names = {vote["targetId"]: vote["targetName"] for vote in entry["votes"]}
    return "、".join(f"{names[target]} {count} 票"
                    for target, count in entry["voteCounts"].items())


def main():
    sources = read(DEST / "source_integrity.json")
    ledger = read(DEST / "manifest.json")
    lines = [
        "# 十关来源与真实通关验收",
        "",
        "每关要求当前发布故事至少一次真实凶手脱身。来源完整、构建成功、理论攻略或个人副目标均不计作通关。",
        "NPC 对话和独立指认使用本机 traex / Doubao-Seed-2.1-Turbo；成功动作、失败记录、原始票、完整复盘和冻结剧本一起保存。",
        "",
        f"来源：{sources['distinctCompleteStories']} 个不同的完整故事，{sources['checkedSourceFiles']} 份原始资产和文本校验通过。",
        "",
        "| 关卡 | 剧本 | 角色 | 当前版本验收 | 原始来源 |",
        "| --- | --- | --- | --- | --- |",
    ]
    verified = []
    details = []
    for level in sorted(sources["levels"], key=lambda item: item["levelNumber"]):
        script_id = level["scriptId"]
        published = read(SCRIPT_DIR / f"{script_id}.json")
        validate_script(published)
        entries = [entry for entry in ledger["runs"] if entry["scriptId"] == script_id]
        wins = []
        for entry in entries:
            for item in entry["files"].values():
                assert hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest() == item["sha256"]
            tested = read(ROOT / entry["files"]["script"]["path"])
            if entry["escaped"] and story(tested) == story(published):
                wins.append(entry)
        status = "待真实通关"
        if wins:
            verified.append(level["levelNumber"])
            winner = wins[-1]
            outcome = "平票脱身" if len(winner["leaders"]) > 1 else "脱身"
            status = f"已通过 · {outcome} · {winner['run']}"
            log_name = Path(winner["files"]["log"]["path"]).name
            events = [json.loads(line) for line in (DEST / log_name).read_text().splitlines()]
            route_name = f"{script_id}-successful-route.md"
            route = [
                f"# 第 {level['levelNumber']} 关：{published['title']} 的一次真实成功路线",
                "", "以下包含凶手身份与具体操作。它证明本版本曾通过，不保证每局 NPC 作相同选择。",
                "", f"局名：`{winner['run']}`；成功记录的真实模型响应：{winner['realModelCalls']}。",
                f"实际票数：{vote_count_text(winner)}。",
                f"本局结果：{outcome}。系统按唯一最高票指认；平票时无人被唯一指认，凶手同样脱身。",
                f"完整对话与票：[原始日志]({log_name})；[完整复盘]({Path(winner['files']['state']['path']).name})。",
                "", "按成功动作还原的操作：", "",
            ]
            for event in events:
                if not event["ok"] or event["action"] not in {
                    "prepare", "private", "search", "publish", "discuss", "advance", "vote",
                }:
                    continue
                if event["action"] == "advance" and not event["args"].get("final_statement"):
                    continue
                route += [
                    f"- `{event['action']}`：{json.dumps(event['args'], ensure_ascii=False)}",
                ]
            (DEST / route_name).write_text("\n".join(route) + "\n", encoding="utf-8")
            details += [
                f"## 第 {level['levelNumber']} 关 · {published['title']}", "",
                f"通过局：`{winner['run']}`（{outcome}）。票数：{vote_count_text(winner)}；"
                f"{winner['realModelCalls']} 条成功记录的真实模型响应；"
                f"[操作路线]({route_name})、[原始日志]({log_name})、"
                f"[全部人物与证据复盘]({Path(winner['files']['state']['path']).name})。",
                "",
            ]
        else:
            details += [
                f"## 第 {level['levelNumber']} 关 · {published['title']}", "",
                f"当前没有匹配发布故事的真实成功局，已导出 {len(entries)} 次完整体验记录。",
                "",
            ]
        source = published.get("source", {})
        url = source.get("url", "")
        source_name = cell(source.get("title", level["storyId"]))
        source_link = f"[{source_name}]({url})" if url else source_name
        lines.append(
            f"| {level['levelNumber']} | {cell(published['title'])} | {len(published['npcs'])} | {status} | {source_link} |"
        )
    lines[2:2] = [
        f"当前真实通过：**{len(verified)} / 10**；通过关卡：{', '.join(map(str, verified)) or '无'}。", "",
    ]
    lines += [
        "", "完整来源、人数变体、原作矛盾与未计入的候选："
        "[抓取说明](../../../research/script_sources/ten_levels/README.md)、"
        "[来源清单](../../../research/script_sources/ten_levels/manifest.json)、"
        "[155份材料校验](source_integrity.json)。",
        "",
        "角色私本、NPC 可见上下文、完整复盘与不可反悔筹备的机械检查："
        "[玩法检查记录](gameplay_integrity.json)。这项检查不生成对话或投票，真实通关另以完整对局验收。",
        "",
        "普通原作与案前挑战分别保留。挑战中的动作必须在筹备时选择，并统一改写当晚实际角色经历与证据；"
        "未取得的线索仍在完整复盘中出现。失败局也保留，只有当前故事匹配的胜局计入验收。",
        "",
    ] + details + [
        "## 完整验收台账", "",
        "[manifest.json](manifest.json) 保存全部导出局、逐人票理由、源版本和各导出文件 SHA256。"
        "旧故事版本的失败记录可保留；旧故事版本的胜利不计入当前关卡。",
        "",
        "冻结材料保留实测时的完整原值。当前故事比对仅忽略关号、系列、验收标签和验收进度说明；"
        "可玩状态、角色私本、筹备分支、证据、时间线、真相和计票规则仍必须一致。",
        "",
        "从已保存材料复核：`python3 docs/campaign_verify.py <script_id> <run> --saved`"
        "（不依赖临时目录，不调用模型）；"
        "十关整体复核：`python3 docs/check_campaign_wins.py`"
        "（任何一关缺少当前故事的真实胜局都会失败）；"
        "来源复核：`python3 docs/check_campaign_sources.py`；"
        "玩法隔离复核：`python3 docs/check_campaign_gameplay.py`；"
        "报告重建：`python3 docs/report_campaign.py`。",
    ]
    runtime_path = DEST / "runtime_integrity.json"
    if runtime_path.exists():
        runtime = read(runtime_path)
        browser = runtime.get("browser", {})
        lines += [
            "", "## 游玩入口检查", "",
            f"地址：{runtime['url']}；检查时间：{runtime['checkedAt']}。"
            f"HTTP 已核对 {len(runtime['levels'])} 个正式关卡、当前目录和选角前私本隔离。"
            "模型握手状态和真实对话验证分别记录在"
            "[运行验收](runtime_integrity.json)。",
            f"浏览器结果：{browser.get('status', 'pending')}。{browser.get('detail', '')}",
        ]
    (DEST / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"verifiedLevels": verified, "report": str(DEST / "report.md")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
