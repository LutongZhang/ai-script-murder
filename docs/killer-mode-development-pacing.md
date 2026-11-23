# 公聊单步节奏与插话

日期：2026-11-19。分支：`feat/animated-scenes`。保留既有未提交改动，不 commit / push。

## 已完成

- `backend/game.py`：discussion 的 `discuss` 可以在 pending 非空时追加玩家发言，只保留原队列，不重新调用 `queue_discussion`，不增加轮数，不重复已经发言的 NPC。空消息遇到 pending 直接返回原状态，不增加主持人消息或重排；pending 为空时，空消息和玩家发言均按原规则创建正常新轮。
- `private`、`respond_invitation`、`initiative` 的 pending 例外仅限 discussion，仍检查各剧本的阶段权限。搜证和公开沿用既有 discussion 例外；advance 和 vote 的 pending 限制不变。
- `useGame.js`：public 的 `completeTurns` 每次只请求 1 个 `ai-turn`，返回后由外层 finally 释放 busy。只有 advance / discuss / vote 自动调用它；question、search、publish、invitation-response 等不续跑公聊。显式 resume 在公聊只接 1 NPC；accusation 的提交与恢复仍收齐剩余秘密投票，直到后端进入 reveal，不跳票、不提前公开票因。
- `GameWorkspace.jsx`、`TablePanel.jsx`：推进与指认仍使用 busy 或 pending 的锁；discussion 的公开输入、私聊、出示和搜证仅在模型 busy 时锁写操作。继续区域与按钮显示当前队首和剩余人数，说明每次只接一位，进入下一幕仍需完成本轮。
- `PrivateChat.jsx`：保留草稿、对质内容核对与确认流程；提示公聊间隙可以私聊，私聊回复不自动推进桌上发言。已有邀约也可在间隙接受、婉拒或暂缓；自动邀约判断仍等待公聊队列清空后的空闲期，显式重试可在 discussion 的 pending 间隙进行。
- 未修改 `npc_ai.py`、AI prompt、剧本或 `docs/killer_playtest_runner.py`。未修改 `BookPanel.jsx`，保留 `TablePanel.jsx` 的凶手结局、投票、自保和完整复盘改动。

## 验证

- 已通过：`npm run build`（frontend），Vite 成功构建 51 个模块；`git diff --check` 无空白错误。
- 已通过：三个可玩剧本共 147 项真实 `Game` 规则检查。隔离的新 Game 使用主 agent 已生成的 NPC 公聊与私聊回复作只读回放；验证单 NPC 出队、玩家插话保留剩余顺序且不重复队列、空消息不改状态、下一位 context 包含玩家插话及新公开线索、私聊不写入公共 board、搜证不自动公开、advance / vote 受 pending 限制，以及非 discussion 不放宽 pending。
- 上述规则检查还覆盖空队列的新轮边界和模型失败不提交状态。空队列边界使用隔离的已结束轮次夹具；邀约判断捕获实际 context 后停止，不生成或写入邀约台词；邀约响应检查不存在 ID 能通过 discussion 的 pending 前置条件后被正常拒绝。未读写在线游戏，主 agent 的 checkpoint 只读。
- 已通过：23 项内存 hook 传输检查，验证 advance / discuss / resume 的公聊各 1 次模型请求、其他动作不触发公聊、7 NPC 秘密投票完整推进到 reveal、busy 拒绝各写操作及重复 resume、失败保留队列并允许单步重试。
- 已通过：7 项实际组件静态渲染检查，使用真实庄园 pending 快照核对公开输入开放、推进仍禁、队首和剩余人数提示、busy 锁定公开与私聊输入。未新增正式单测文件。
- 已通过：另 10 项 discussion pending 的私聊与邀约控件渲染检查。使用非空玩家草稿及无台词的邀约边界夹具，确认发送私聊、接受、婉拒、暂缓和邀约重试仅在无 busy 时开放。
- 以上是状态、传输与渲染验证，不是新的实时 NPC 实玩；没有为验证编写 NPC 台词，也不把回放结果当作模型的实时应答质量。

## 交给 Root

- 变更已可运行，root 可继续使用自己的真实 round1 checkpoint：先非空 `discuss` 插入自保发言，核对原 pending 完全保留，再逐次 `ai_turn` 从现有队首接续，检查剩余 NPC 是否真实承接玩家的新发言。
- 浏览器复测重点：进入 discussion 后 1 NPC 即 idle；中途公开发言后再接 1 NPC；私聊、对质、搜证和公开线索后仍 idle；继续一次只出 1 NPC；有 pending 不可进入下一幕；最后收齐所有秘密投票再同时揭晓。
- 本轮未重启已有后端服务，避免清空其内存局。独立 CLI 每次启动会加载新 `game.py`；已常驻的 Python 服务需由 root 按当前局的保存安排刷新后再做浏览器实测。
