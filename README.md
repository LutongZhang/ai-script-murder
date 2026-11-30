# 局中人：多剧本 AI 陪玩剧本杀

先注册、登录或点击“游客入局”，在剧本库选择故事，再扮演其中一名角色，其余角色由 AI 陪玩。不同用户可以同时登录，各自拥有独立的游戏、角色、手牌、私聊和 NPC 记忆；每个账号仍是一人入局、AI 同桌。你也拥有秘密、人际关系、私人线索和个人目标，可以选择凶手角色，隐瞒经历、寻找盟友或引导讨论。角色私聊、公聊和投票理由通过 traex、Qwen Code 或 OpenAI 兼容接口调用真实模型实时生成，没有预设角色台词。

正式目录收录十个不同的完整公开剧本，每关保留普通原作角色体验，并提供凶手入口：

| 关卡 | 剧本 | 人数 |
| --- | --- | --- |
| 1 | 费迪南叔父的遗嘱 | 7 |
| 2 | 大酒店的最后一道服务 | 6 |
| 3 | 拉文内尔庄园：最后的降灵会 | 8 |
| 4 | 金订书机奖：致命的庆功茶 | 8 |
| 5 | 科尔班家的最后一场舞会 | 8 |
| 6 | 1999年12月31日 | 8 |
| 7 | 丑闻游戏：洛金汉订婚宴 | 5 |
| 8 | 弗罗斯特威克：雪景球谋杀案 | 6 |
| 9 | 安布罗斯酒店：最后的华尔兹 | 8 |
| 10 | 谋杀生意：第五号数据盘 | 7 |

完整来源及逐页材料保存在 [抓取目录](research/script_sources/ten_levels/README.md)。当前版本的真实通关验收、操作路线、逐人原始票和冻结剧本见 [十关验收报告](docs/playtests/ten-levels/report.md)。收录不等于验收通过，界面只按实际验证结果标记“已体验通过”；报告也保留失败局。真实 AI 使用本机 traex / Doubao-Seed-2.1-Turbo，每关必须取得当前故事版本至少一次凶手脱身，个人副目标不代替命案胜负。

设有筹备改编的关卡先读案前本，再选择一次有限方案。确认后案件才发生，角色经历、线索和复盘使用同一实际分支，不能在案后聊天中改写行动；原作路线仍单独保留。筹备不保证获胜，NPC 会依据自己知道的事实补查、交流并独立指认。

雨夜封锁和末班来信保留为练习本，不计入正式十关。西部往事 · Way out West 仍是待补齐资料，前后端都会阻止开局，不补造原作秘密或凶手。原作交易、战斗、中毒机制尚未实现。来源链接及适配说明在选角页面。

剧本库显示当前账号每个故事的角色与阶段，点击“继续这一局”接回进度。每个账号、每个剧本的游戏状态、手牌、投票、NPC 记忆和对话分别保存，切换剧本或退出登录不会清空另一局。“重开本剧本”只清空当前账号的当前故事。账号及游戏检查点保存在 `backend/runtime/accounts.sqlite3`，成功操作自动保存，重启后端后登录同一账号即可恢复。剧本内容变更导致旧存档指纹不匹配时会明确拒绝恢复，不会悄悄丢弃存档。

用户名为 3–24 位字母、数字或下划线，不区分大小写；密码为 8–128 个字符，以独立随机盐和 scrypt 哈希存储。登录状态使用有效期 30 天的 HttpOnly / SameSite Cookie，退出时服务端撤销该会话。顶栏显示当前账号并提供退出入口。同一浏览器的标签页共享登录身份；同时测试不同账号可使用不同浏览器或独立浏览器配置。前端会在切换账号时清空当前界面的私密内容，并拒绝旧账号界面继续操作新账号。当前未提供多人同房、找回密码或账号管理界面。

“游客入局”不需要用户名和密码。游客拥有独立的服务端身份，存档同样写入 SQLite；刷新页面、重启后端或在有效期内再次打开同一浏览器均可继续。顶栏“注册并保留进度”会将当前游客原地升级为正式账号，保留全部剧本、私聊、手牌和 NPC 记忆；重名或注册失败不会丢弃游客进度。游客身份也有 30 天有效期，退出游客、清除浏览器 Cookie 或身份到期后，虽然存档还在服务端，但没有账号密码可用于找回。退出前会提示注册保留。游客登录已有账号会切换到已有账号的进度，不自动合并两份存档。

前端使用 React 18 + Vite，页面拆为剧本库、选角、游戏布局、读本、私聊、搜证、公开讨论及线索组件。`useGame` 统一处理 HTTP 操作与 AI 等待队列，`useNarration` 管理逐字显示和语音。前端显示文案、席位数量和搜证次数从当前剧本状态读取。

语音使用设备提供的中文 `speechSynthesis` 音色，为三个可玩剧本配置人物音色偏好、语速与轻微音高区别，并结合角色当前情绪微调节奏。中文声音异步加载后自动更新，优先匹配人物及自然/增强音色；设备只有一种中文声音时，无法凭空生成不同音色。页面顶部“人物声音”可为各角色手动选声音、调整语速，设置按剧本与人物保存在当前浏览器；“试听最近发言”只重播该人物真实生成过的发言，无发言时禁用。开启语音后按句朗读并留停顿，公聊多人的语音按顺序播放，不会被下一位角色的新回答截断；关闭语音、停止朗读或返回剧本库会清空播放队列。对白提示要求自然口语，避免书面总结、舞台指示及重复套话。浏览器朗读的情绪表现有限，这些调节不等于真人配音，也没有接入需要额外 API Key 的语音服务。

## 怎么玩

1. **选本、选角与读本**：在剧本库打开故事，领取任一角色的私人剧本，阅读经历、秘密、关系和个人目标。
2. **双向私聊**：你可以找角色交换信息、试探或争取合作；角色也会根据自己的目标、关系和当前局势主动邀请你。接受后由对方先开口，可以婉拒或稍后回复。各自的对话记录和输入草稿独立保留。
3. **搜证**：地点、总次数、阶段配额及开放时机由剧本决定。旧四人本最多搜三个地点；庄园本首轮两个，公聊时补查两个。线索进入你的手牌，其他人也拥有各自的线索。
4. **公聊**：AI 轮流主动发言，后发言者会回应前面的讨论。你可以公开手牌、发言或听他们继续聊，也可以返回私聊。公开线索对全桌可见。
5. **秘密指认**：提交你的一票，AI 分别依据自己的经历、记忆和公开材料投票，不能读取其他人的票。
6. **复盘**：所有票同时揭晓；显示唯一最高票指认（平票则没有唯一指认）、固定案件真相、完整时间线及你的个人目标完成情况。增加全人物剧情复盘：逐人物或一键展开背景、秘密、个人经历、角色视角的人物关系、原始目标与角色本关联线索，明确标记凶手及玩家角色；还可展开全部线索，包括本局未发现的内容。复盘使用固定剧本资料，不把 AI 即兴口供或记忆当成既定事实；关联线索不代表本局实际取得，复盘展示不会改变手牌或公开线索。全部人物的私人资料与全线索详情仅在最终 `reveal` 阶段随 `result.characters`、`result.evidence` 返回，其他阶段仍保持隔离。表演与开放叙事目标标为“自行回顾”，不伪装成系统已经判定。

读本页先直接展示共同背景和已公开时间线，再展示个人经历与秘密。剧本可提供可选的公共 `opening` 正文，未提供时使用 `summary`；这份公共开场也进入 NPC 可见上下文。庄园本说明降灵会的目的、主持人与死者关系、饮杯—断电—发现死亡的经过以及命案后开始游戏的时点；奥斯卡个人本另外说明自己的恶作剧和私人目击。公共开场不揭露断电实施者、仪式骗局、毒物或凶手。

AI 调用失败时，已完成的发言保留，当前角色仍在等待队列中。点击“继续 AI 发言”或“继续指认”即可接上。首次公聊及每一轮追加公聊会依次调用同桌其余角色，8人本需要七次推理。

允许 `initiative` 的阶段，页面在交流间隙自动让本阶段待判断的 AI 同时判断是否主动私聊，每个角色每阶段最多成功判断一次；旧六幕模式是第二至第四幕。一批可以产生多条邀约，你可以分别接受、婉拒或稍后回复；有未回复邀约时暂停自动启动下一批。角色可以选择暂不联系，不保证每轮都有人找你；判断和开场都由真实模型生成。邀约本身不交付线索，接受并成功生成开场后才可能私下收到线索。婉拒、暂缓和邀约状态只提供给对应角色，不进入公聊；进入不允许私聊的阶段，未处理邀约过期。离开游戏页面会暂停自动启动判断，返回后接上；一批中成功的结果保留，失败角色仍在队列中，点击“重试邀约判断”只重试这些角色，不会自动无限重试。生成期间本局状态若发生变化，整批旧结果不写回。

## 配置与启动

后端使用 Python 3.10 以上及标准库 `sqlite3`、`hashlib.scrypt`，无须安装模型 SDK。默认调用本机 `traex`，使用其已登录身份及 `Doubao-Seed-2.1-Turbo` 模型。服务器的 systemd 部署、日志与数据备份命令见 [服务器部署说明](deploy/README.md)。

### traex（默认）

```sh
traex login status
traex models --json
npm --prefix frontend install
npm --prefix frontend run build
NPC_AI_PROVIDER=traex python3 -u backend/server.py
```

如果尚未登录，先执行 `traex login`。可以设置以下环境变量覆盖默认值：

```sh
export NPC_AI_PROVIDER=traex
export NPC_AI_TRAEX_COMMAND="/Users/bytedance/.local/bin/traex"
export NPC_AI_MODEL="Doubao-Seed-2.1-Turbo"
export NPC_AI_TIMEOUT=120
```

模型 ID 使用 `traex models --json` 中的 `config_name`（没有时使用 `name`）。后端启动时预热一个 `traex app-server --listen stdio://` 子进程，之后按剧本和角色分配独立的常驻子进程，通过各自的 JSON-RPC 连接通信。每个 AI 角色第一次发言时创建独立 `thread`，之后私聊、公聊和投票复用该线程，并以 JSON Schema 约束最终回答。其他角色的私聊不会进入这个线程。多角色并发会增加本机进程数和内存占用。

常驻会话自动保留已完成的对话，不需要每轮重新启动 CLI 或重复发送全部历史。后端仍保存角色的记忆摘要、私聊与公开讨论，作为游戏状态和恢复依据；每轮发送最新角色可见上下文。后端用唯一响应 ID 确认上一轮是否实际保存，拒绝复用含有未提交回答的线程。回答结构无效、超时或进程退出后会清理对应角色的服务状态；下一次请求根据后端已保存的记忆重建会话，不中断其他角色的连接。连接按账号、剧本和角色隔离；同一剧本重开后，角色下一次推理会根据新的游戏 ID 重建服务及线程。重启后端后，游戏从本地检查点恢复，CLI 线程在下次推理时按已保存记忆重新创建。

调用限定为纯角色对话，禁用工具、插件和项目说明加载，拒绝协议中的工具、权限和交互输入请求；不会自动授权模型操作文件或执行命令。CLI 的 SQLite 状态及日志写在本服务的临时目录，登录身份仍使用本机配置；关闭后端时清理子进程与临时目录。当前实现依赖 CLI 的实验性 app-server 协议，更换 CLI 版本后需要验证兼容性。

不需要单独设置 API Key；模型推理通常仍由 TRAE 的远端服务完成，需要网络及可用账号额度。

常驻进程省去了每轮启动 CLI 的成本，模型生成仍需等待网络服务。默认单轮超时为 120 秒，可以通过 `NPC_AI_TIMEOUT` 调整。不同角色的邀约判断并发执行，等待时间主要由本批最慢的角色决定；同一角色的生成、校验和格式重试仍串行，避免上下文交叉。公聊保持轮流发言，让后发言者能回应前面的讨论。

之前每轮启动 `traex exec` 的方案在受限后台环境报过 `failed to initialize in-process app-server client: Permission denied (os error 13)`。切换常驻服务不会放宽该环境的权限；启动失败时仍会明确报错。可以访问 `GET /api/ai-status` 检查 `running`、`ready`、进程列表 `pids`、创建过的进程数及角色会话数；`pid` 保留为首个运行进程，兼容旧接口。`ready=true` 仅代表至少一个连接协议握手成功，真实推理成功需另行验证。

最终回答优先取协议标记为 `final_answer` 的消息。解析兼容纯 JSON、BOM 和单个 JSON Markdown 代码块（可带说明文字）；截断或多代码块回答仍会拒绝保存。解析失败时，后端终端记录字符数、代码块数量及 JSON 错误行列，不打印角色秘密或模型思考内容；`/api/ai-status` 的 `lastError` 保留本次错误。修改后端代码后，需要在启动它的终端按 Ctrl+C，再执行启动命令加载修改。

JSON 或结构校验失败时，在同一个角色线程中最多让模型重新生成一次，仍须通过全部线索归属和投票校验才保存。两次调用共用 `NPC_AI_TIMEOUT` 时限，权限、网络和超时失败不触发格式重试。`/api/ai-status` 的 `formatRetries` 记录格式重试次数，`lastFormatError` 保存最近错误的角色 ID、阶段、字符数和解析位置，不包含回答原文；重试后成功时这些诊断仍保留。

### Qwen Code Agent：千问、DeepSeek、豆包等模型

Qwen Code 是 Agent 运行时，使用其 OpenAI 兼容 API 模式接入不同模型。需要 Node.js 22 或更新版本；当前接入验证版本为 `@qwen-code/qwen-code@0.29.1`：

```sh
npm install -g @qwen-code/qwen-code@0.29.1
export NPC_AI_PROVIDER=qwen
export NPC_AI_QWEN_COMMAND=qwen
export NPC_AI_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
export NPC_AI_MODEL="qwen-plus"
read -s "NPC_AI_API_KEY?请输入模型 API Key: "
export NPC_AI_API_KEY
python3 backend/server.py
```

切换服务只需修改基础地址、模型 ID 和 Key，后端共用同一套 Agent 适配：

| 服务 | `NPC_AI_BASE_URL` 示例 | `NPC_AI_MODEL` |
| --- | --- | --- |
| 阿里云百炼 / 千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | 如 `qwen-plus`，以账号可用模型为准 |
| DeepSeek | `https://api.deepseek.com/v1` | 如 `deepseek-chat`，以账号可用模型为准 |
| 火山方舟 / 豆包 | `https://ark.cn-beijing.volces.com/api/v3` | 账号开通的模型 ID 或推理接入点 ID |
| 自建兼容服务 | 服务提供的 API 基础地址 | 服务提供的模型 ID |

模型需要支持流式 Chat Completions 和工具调用；Qwen Code 通过 `structured_output` 提交 Schema 约束的回答。这里只使用 API Key 模式，不复用个人 Qwen OAuth 登录。真实服务的权限、兼容性、人物表现和延迟需用自己的 Key 验证。

不同 NPC 也可以选不同模型。可选的 `NPC_AI_AGENTS` 是 JSON 对象，以 `剧本ID/角色ID` 为键；角色 ID 见剧本 JSON 的 `characters`。例如同一千问服务下：

```sh
export NPC_AI_AGENTS='{"rain_lock/chef":{"model":"qwen-plus"},"rain_lock/guest":{"model":"qwen-flash"}}'
```

每项可覆盖 `provider`、`command`、`model`、`base_url`、`key`、`timeout`，值均为字符串；未覆盖的项继承全局配置。跨服务时一起覆盖地址、模型和 Key；Key 仅在服务端配置。`provider` 可选 `traex`、`qwen`、`openai`，因此也能混用不同运行时。配置不会写入游戏存档或 AI 状态接口。

Qwen Code 每轮启动进程，通过明确的 session ID 恢复该角色会话；它与 traex 的常驻连接共用角色池、上下文拼装、回答校验和一次格式修复。不同账号、剧本、角色使用独立临时工作目录和会话缓存。重开、更换模型/服务/Key、上一轮回答未保存时重建会话，并补入该角色已保存的最近20轮历史；后端重启也从游戏存档恢复上下文。每轮回答另有唯一响应 ID，避免把同一个 session ID 误当作已保存轮次。

运行时启用 safe mode、隔离用户配置并排除文件、Shell、MCP、子 Agent 等工具；普通工具调用预算为零，仅允许结构化回答。NPC 能看到的剧本信息仍由后端控制。失败和超时会丢弃该角色缓存，超时终止进程组；停止后端会清理临时目录。后端日志仅记录错误元信息，不输出回答、秘密或模型思考；Qwen 临时会话缓存包含该角色对话，随临时目录清理。`/api/ai-status` 的 `agents` 分别报告各运行时状态；Qwen 的 `running=false` 可以表示两轮之间的正常空闲，`ready=true` 表示配置检查通过，不能证明模型推理成功。

可运行不需要厂商 Key 的真实 CLI 集成检查（本地模拟模型 API，不评价模型质量）：

```sh
python3 scripts/check_qwen_agent.py --command qwen
```

### OpenAI 兼容 HTTP 服务

需要服务支持 Chat Completions，以及模型支持 `response_format: {"type": "json_object"}`。

在运行后端的终端中设置：

```sh
export NPC_AI_PROVIDER=openai
export NPC_AI_BASE_URL="https://api.openai.com/v1"
export NPC_AI_MODEL="你的模型 ID"
read -s "NPC_AI_API_KEY?请输入模型 API Key: "
export NPC_AI_API_KEY
python3 backend/server.py
```

以上输入 Key 的命令适用于 macOS 默认的 zsh。兼容服务请将地址替换为服务商的 API 基础地址（通常包含 `/v1`），模型 ID 使用账号实际可用的名称。也支持 `OPENAI_API_KEY`、`OPENAI_BASE_URL` 和 `OPENAI_MODEL`；`NPC_AI_*` 优先。`.env.example` 仅说明配置项，程序不会自动加载 `.env` 文件。

浏览器打开 `http://127.0.0.1:8000`，首次使用点击“注册账号”或“游客入局”，之后登录或继续游客进度。若修改了前端，在 `frontend` 目录执行 `npm install` 和 `npm run build`，然后刷新。

让同一局域网中的其他用户访问时，使用 `NPC_HOST=0.0.0.0 NPC_AI_PROVIDER=traex python3 -u backend/server.py`，其他设备打开 `http://这台电脑的局域网IP:8000` 并各自注册。账号和存档目录可用 `NPC_DATA_DIR` 指定；默认目录已加入 Git 忽略规则。通过 HTTPS 提供服务时设置 `NPC_SECURE_COOKIE=1`。旧匿名试玩局不会自动归属给新注册账号。

开发时可分开运行后端和 Vite，以启用 React 热更新：

```sh
# 一个终端
NPC_AI_PROVIDER=traex python3 -u backend/server.py
# 另一个终端
npm --prefix frontend run dev
```

打开 Vite 输出的地址（默认 `http://localhost:5173`），`/api` 自动代理到 `http://127.0.0.1:8000`。后端监听可用 `NPC_HOST` / `NPC_PORT` 配置；后端使用其他端口时，在启动 Vite 的终端设置 `NPC_BACKEND_URL`。`.env.example` 中的后端变量仍需要通过终端显式导出。

HTTP 模式的 API Key 仅由后端环境变量读取，不发送到前端。未登录、配置缺失、网络失败或模型返回无效结构时，界面显示错误，本轮不会增加对话、修改记忆或解锁证据。

## 角色与状态

- 每个 AI 角色仅收到公共背景、自己的私人剧本与手牌、全桌公开线索、公聊记录、自己与玩家的私聊及独立记忆。玩家的秘密和手牌、其他角色的私人档案和私聊、其他人的投票不会放入上下文。
- 凶手档案包含自己的作案过程；无辜角色只知道自己的行为与目击。模型应维持既有口供，并根据实际对质选择隐瞒、辩解或承认。
- 模型输出角色发言、情绪、更新记忆、愿意分享的证据 ID 和投票选择。后端校验证据归属；私聊分享仅将线索交给玩家，公聊分享才公开给全桌。主持流程、搜证材料和案件真相固定。
- 重复提及已经取得的物证不会重复解锁，也不会使整轮对话失败。适配器兼容纯 JSON 和完整的 Markdown JSON 代码块，其他无效输出仍拒绝保存。
- 每个账号与剧本拥有独立的游戏状态及持久化检查点。服务端从登录会话确定账号，不信任请求体中的用户 ID；所有游戏读写和剧本库进度均受登录校验。模型调用使用所属账号和剧本的状态快照，调用期间该局发生重置或另一轮对话提交时，旧回答返回 409，不覆盖新状态。操作请求始终携带 `scriptId`，避免切换界面后误操作另一剧本。

## 添加剧本

所有故事在 `backend/scripts/*.json` 中，启动时自动加载，不需要修改 React 页面或游戏流程代码。复制一个现有 JSON，修改唯一 `id`、公开简介、角色、线索、地点、时间线和真相，再重启后端即可出现在剧本库。完整字段说明见 [剧本配置说明](backend/scripts/README.md)。

`backend/rules.py` 定义通用玩法：阶段配置、允许的操作、进入阶段时发放的线索和组合目标条件。`Game` 按配置执行；前端读取 `allowedActions`、`phaseKind`、`nextPhase`，不再把搜证、公聊、投票绑定到固定幕数。未配置 `mode` 的旧本自动使用原六幕模式；同一种基础操作可以在多个阶段开放。新特殊机制须显式实现并通过校验，未知动作会拒绝加载，不能用模型对话假装执行。

加载时校验重复 ID、凶手角色、线索引用、角色关系、目标条件、阶段规则及搜证次数，配置错误会指出文件并阻止启动。剧本库接口只返回公开元数据与进度，阶段里的私人发牌配置不会返回前端；角色秘密只在选角后返回给对应玩家，固定真相和完整时间线只在 `reveal` 阶段返回。

事实一致性和线索透露的合理性依赖模型遵守角色指令，结构校验并不能保证每句话都符合案情。更换模型后应进行多轮试玩，评估角色性格、抗诱导能力及对质节奏。

## HTTP 接口

`POST /api/auth/register` 和 `POST /api/auth/login` 接受 `{"username":"alice","password":"至少八位密码"}`，成功后返回 `{user}` 并设置会话 Cookie；`GET /api/auth/me` 返回当前 `{user}`，未登录时为 `null`；`POST /api/auth/logout` 撤销当前会话并清除 Cookie。其他 API 均须有效的账号或游客会话，无身份时返回 401；跨站提交返回 403。

`POST /api/auth/guest` 接受 `{}`，创建独立游客并设置 Cookie；已有有效游客身份时复用当前游客，正式账号不会被自动切换成游客。`user.isGuest` 区分游客与正式账号。携带当前游客 Cookie 调用 `/api/auth/register` 时保留该游客的用户 ID 和存档，并撤销旧游客会话。现有账号数据库启动时自动添加游客标识，原账号及存档保持有效。

`GET /api/scripts` 返回当前账号的剧本库及进度；`GET /api/state?scriptId=last_letter` 读取该账号指定剧本的玩家可见状态；`GET /api/ai-status` 读取常驻 AI 服务状态，不返回角色秘密或对话。以下操作均使用 `POST` 和 JSON 请求体，所有请求可带 `scriptId`，省略时默认 `rain_lock`；调用方须保存登录返回的 Cookie：

| 接口 | 请求体 | 用途 |
| --- | --- | --- |
| `/api/start` | `{"scriptId":"last_letter","roleId":"secretary"}` | 选角入局 |
| `/api/start-killer` | `{"scriptId":"grand_hotel","variant":"challenge"}` | 领取凶手案前本；`variant:"original"` 进入普通原作凶手视角 |
| `/api/prepare` | `{"scriptId":"grand_hotel","optionId":"surrender_policy"}` | 筹备阶段确认一次方案，执行对应完整案件分支 |
| `/api/reset` | `{"scriptId":"last_letter"}` | 只清空指定剧本 |
| `/api/advance` | `{}` | 推进到剧本配置的下一阶段；秘密投票结束后自动进入复盘 |
| `/api/question` | `{"npcId":"guest","question":"…"}` | 独立私聊 |
| `/api/initiative` | `{"scriptId":"last_letter"}` | 并发判断当前阶段全部待判断角色的邀约 |
| `/api/invitation-response` | `{"scriptId":"last_letter","invitationId":"…","decision":"accept"}` | 接受、婉拒（`decline`）或暂缓（`later`）邀约 |
| `/api/search` | `{"locationId":"machine"}` | 搜索地点 |
| `/api/publish` | `{"evidenceId":"ledger"}` | 公开自己的手牌 |
| `/api/discuss` | `{"message":"…"}` | 玩家公聊并排下一轮 AI；空内容让 AI 继续 |
| `/api/ai-turn` | `{}` | 完成队列中一名角色的公聊或秘密投票 |
| `/api/vote` | `{"targetId":"boss_wife"}` | 提交玩家的秘密指认 |

`question`、`ai-turn` 及接受邀约返回 `{reply, state}`；`initiative` 返回 `{invitations, errors, invitation, state}`，`invitations` 是本批新邀约，`errors` 包含失败角色的 `npcId`、`npcName` 和 `message`；兼容字段 `invitation` 是第一条新邀约，无则为 `null`。婉拒、暂缓和其他接口直接返回状态。NPC 开场记录包含 `initiator: "npc"`，`question` 为空，前端不会伪造玩家发言。秘密投票期间 `reply` 为 `null`，投票详情只在复盘的 `result` 中返回。状态还包含 `phaseId`、`phaseKind`、`allowedActions` 和公开的 `nextPhase`；按钮和接口都服从该剧本的规则。当前支持多个账号同时独立游玩，真人同房的联机流程尚未开放。

凶手案前入口返回的 `preparation.choices` 是本关可用方案。先推进到 `preparation` 阶段，再用其中的 ID 确认；未确认不能进入调查，确认后不能改选。普通原作入口不执行筹备改编。每关已验证的一次具体操作见 [成功路线与原始记录](docs/playtests/ten-levels/report.md)，模型的下一局投票仍可能不同。
# ai-script-murder
