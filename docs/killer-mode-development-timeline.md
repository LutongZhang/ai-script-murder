# 凶手模式开发：完整复盘时间线

日期：2026-11-19。分支：`feat/animated-scenes`。对应《雨夜封锁》评测 P1-3，并覆盖三个材料完整的可玩剧本。

## 实现与边界

- 三个 case 仅新增顶层 `revealTimeline`，每条为 `time`、`title`、`detail`。原有 `timeline`、公开标记及顺序不变，没有重排或重写整份 JSON。
- 当前后端复盘函数实际名为 `Game.result()`，不是 `build_result`。本任务只替换其中返回 `timeline` 的一行，优先使用 `case.revealTimeline`，缺省回退原 `case.timeline`。
- `scripts.load_scripts()` 原样保留新增字段，不需要修改 loader。既有结构校验通过；本次离线断言另检查新增列表非空、三字段均为非空字符串、展示键不重复。
- `script_summary()`、`Game.state().case.timeline`、`Game.context().caseBackground.publicTimeline` 不读取新增字段。玩家仍只领取自己的秘密，新增全知列表不进入大厅、读本、私聊或 NPC 上下文。
- 全票揭晓机制不变：`state()` 仅在 `kind == "reveal"` 时返回复盘；指认阶段禁止手动推进，`ai_turn()` 逐人保存独立票、清空待指认队列后才进入复盘。没有修改 `ai_turn` 或提示词。
- 前端 `frontend/src/components/TablePanel.jsx` 的 `ResultPanel` 已逐条渲染 `result.timeline` 的时间、标题、详情，外层已有“完整案情时间线 · 仅复盘揭晓”。不需要修改前端或样式。
- 未触碰其他 agent 负责的 `evidence.detail`、`SYSTEM_PROMPT`、聊天逻辑。工作区原有及并行修改不回退，本说明只归属上述时间线修改。
- 西部 `way_out_west` 仍为 `awaiting_materials`，未新增时间线、凶手或真相。

## 事实口径

时间线是作者固定案情的整理，不是模型临时生成的故事，也不是当局 NPC 口供的汇编。雨夜和末班以现有 JSON 中的角色亲历、私人秘密、固定真相、原始物证为作者材料，不声称它们有独立的外部原作验证。

庄园另逐段对照 `research/script_sources/ravenel_complete_kit.txt` 的八份角色本、主持人解答及 `Timeline of the evening`。配套 PDF 是同一发行方的同一材料，不算第二个独立来源；本次没有联网补写。

表内角色名对应 `npcs` 的 `id`，`facts[n]` 使用从零开始的 JSON 下标，证据 ID 对应 `evidence`。已有 AI 日志只验证历史流程，不用来新增作者未确认的行动、时间或不在场证明。

有明确时间的事件保留原文；只有“断电后”“后来”“晚宴时”等范围的事件保留范围，不替它们指定分钟。重叠范围与无具体时刻的条目放在相关叙事附近，不表示它们之间已经确定唯一先后。相同时刻的不同人物行动分列，庄园 `00:00` 至 `00:10` 接续当晚跨午夜经过。

### 雨夜封锁：18 条

来源文件：`backend/scripts/rain_lock.json`。

| 时间与事件 | 作者材料 |
| --- | --- |
| 案发前，孟秋得知财产转移计划 | `boss_wife.facts[1]`、`truth`、`inheritance_letter` |
| 准备夜宵时，林策拿刀后忘记归还登记 | `chef.private_secret`、`chef.facts[2]`、`kitchen_knife` |
| 21:48，苏曼联系旧案记者 | `guest.facts[0]`、`call_record` |
| 21:55，林策与陈绍安争吵 | `chef.facts[0]`、原 `timeline.argument` |
| 22:00至22:20，苏曼在房间通话 | `guest.facts[1]`，不是 `call_record` 的另一种解释 |
| 22:05，孟秋登记取走备用钥匙 | `boss_wife.facts[0]`、`truth`、`key_register` |
| 22:10后，林策主要留在后厨 | `chef.facts[1]` |
| 22:11，孟秋打开后门 | `boss_wife.facts[0]`、`door_log` |
| 22:14至22:32，断电与监控中断 | 原 `timeline.outage`、`camera_note`、`handyman.facts[2]` |
| 22:14断电后，孟秋离开前台去后区 | `boss_wife.facts[2]`、`truth` |
| 断电后，林策看见孟秋走向后门 | `chef.facts[3]` |
| 断电后，客人被聚到大堂 | `guest.facts[3]` |
| 22:18，孟秋提前重启发电机 | `boss_wife.facts[2]`、`generator_log`、`handyman.facts[0]` |
| 房间通话后，苏曼听脚步、目击雨衣身影 | `guest.facts[1]`、`guest.facts[2]` |
| 22:27，周峻到达机房 | `handyman.facts[0]`、`handyman.facts[1]`、`handyman.private_secret` |
| 22:27，孟秋穿雨衣从后门返回 | `boss_wife.facts[3]`、`truth`、`raincoat_mud`、`shoeprint` |
| 22:28至22:33，孟秋在会客室行凶 | `boss_wife.facts[3]`、`truth`、`autopsy`、`wine_glass` |
| 22:35，陈绍安尸体被发现 | 原 `timeline.body_found`、`wine_glass` |

关键限制：不沿用 AI 私聊估计的22:15给林策补出确定往返，也不增加第二次配电箱行程；不将苏曼的另一段通话写进现有通话物证；不将她未看清脸的目击改成认出孟秋。钥匙、发电机操作者身份由本人亲历与固定真相确认，不从钥匙记录、不完整指纹、伤口高度单独认定。断电操作者仍未由作者材料确认。

### 末班来信：19 条

来源文件：`backend/scripts/last_letter.json`。

| 时间与事件 | 作者材料 |
| --- | --- |
| 七年前，唐梨父亲被藏品旧案追责 | `reporter.private_secret`、`reporter.facts[0]`、`old_news` |
| 案发前，许知遥发现责任书 | `secretary.facts[1]`、`truth`、`responsibility_letter` |
| 案发前，陆行舟的赝品被识破 | `dealer.private_secret`、`forgery_receipt` |
| 22:40，列车因雪崩停车 | 原 `timeline.halt` |
| 22:45，陆行舟与沈怀川争吵 | `dealer.facts[0]`、原 `timeline.argument` |
| 22:50，顾鸣违规借出总钥匙 | `conductor.facts[0]`、`secretary.facts[0]`、`key_log` |
| 22:52至23:10，陆行舟留在餐车 | `dealer.facts[1]`、`dining_receipt` |
| 22:55至23:10，顾鸣在驾驶室值班 | `conductor.facts[1]`、`platform_order` |
| 22:58，许知遥进入包厢 | `secretary.facts[0]`、`truth` |
| 22:58，唐梨目击深蓝围巾背影 | `reporter.facts[1]`、`corridor_sighting` |
| 约22:55至23:05，许知遥用镇纸行凶 | `medical_note` 的死亡估计，结合 `secretary.facts[2]`、`truth` |
| 离开包厢前，许知遥带走责任书 | `secretary.private_secret`、`truth` |
| 23:06，许知遥离开并从外部锁门 | `secretary.private_secret`、`secretary.facts[2]`、`locked_door` |
| 23:06，唐梨听到锁门声 | `reporter.facts[2]`、`corridor_sighting` |
| 23:08，许知遥进入备餐区藏镇纸 | `secretary.private_secret`、`secretary.facts[3]`、`truth`、`brass_weight`、`blue_scarf`、`service_note` |
| 23:08，陆行舟看见许知遥进入备餐区 | `dealer.facts[2]` |
| 23:12，许知遥归还备用总钥匙 | `conductor.facts[0]`、`secretary.facts[0]`、`key_log` |
| 23:20，顾鸣开门发现死亡 | `conductor.facts[2]`、原 `timeline.found` |
| 案发后，许知遥伪造办公室说法 | `truth` 中的固定自保说法，不是本局玩家必定提交的口供 |

关键限制：22:55至23:05是死亡估计，行凶明确发生在22:58入内之后，不另造22:59等分钟。文件取走及镇纸擦拭不另定时刻；服务员停留“约两分钟”不硬写成精确离开时间。唐梨未看清脸，陆行舟未看见她手中物品，均不升级为直接目击杀人或藏凶器。旧报没有证明唐梨父亲已获平反。

### 拉文内尔庄园：33 条

来源文件：`backend/scripts/ravenel_manor.json`，并对照完整公开包。下表页码沿用仓库 `backend/scripts/README.md` 的 PDF 映射：角色本第3至10页，主持人解答第11页，晚间时间线第12页。

| 时间与事件 | 作者材料 |
| --- | --- |
| 二十年前，莱斯特拉德掩盖玛蒂尔德死因 | `lestrade.private_secret`、`lestrade.book.intro`、`gaspard.facts[0]`；原包第4、6、11页 |
| 两年来，巴西尔偷卖酒支付母亲医药费 | `basile.private_secret`、`basile.book.intro`；第7页 |
| 近一个月，奥雷利安追查亡妻旧事 | `gaspard.facts[1]`、`truth`；第4、6、11页 |
| 三周前，埃莱奥诺尔看过旧处方 | `eleonore.facts[0]`、`prescription`；第5页 |
| 上周，奥雷利安购买灵应板 | `victoire.facts[3]`；第8页 |
| 上周，奥雷利安威胁起诉奥菲莉 | `ophelie.private_secret`；第9页 |
| 昨日，主人发现巴西尔偷卖酒 | `basile.private_secret`、`wine_secret`；第7页 |
| 仪式准备期间，伊尔玛受雇按稿传话 | `irma.private_secret`、`irma.facts[0]`、`seance_script`；第3页 |
| 出走准备期间，埃莱奥诺尔安排离家 | `eleonore.private_secret`、`basile.facts[3]`、`departure`；第5、7页 |
| 当天早晨，箱子搬到门厅 | `gaspard.facts[3]`；第4页 |
| 当天早晨，主人威胁赶走园丁 | `lestrade.facts[6]`；第6页 |
| 当天下午，巴西尔与主人争执 | `gaspard.facts[2]`、`basile.private_secret`；第4、7页 |
| 20:00，假面宾客抵达 | 原 `timeline.arrival`、各角色装扮与医生手杖；第12页及角色本 |
| 21:00，莱斯特拉德采摘乌头 | `lestrade.facts[2]`、`truth`；第6、11、12页 |
| 约21:00，巴西尔看见花坛旁鸟嘴医生 | `basile.facts[1]`；第7、12页 |
| 后来经过花坛时，巴西尔发现乌头被剪 | `basile.facts[2]`、`aconite`；第7页 |
| 21:15，奥斯卡看见医生泥手套 | `oscar.facts[0]`、`muddy_gloves`；第10、12页 |
| 21:30，奥雷利安预告午夜宣告 | 原 `timeline.dinner`、`truth`；第2、11、12页 |
| 晚宴时，医生向奥菲莉打听仪式杯 | `ophelie.facts[0]`、`lestrade.facts[7]`；第9、12页 |
| 晚宴时，埃莱奥诺尔看到交换眼神 | `eleonore.facts[2]`；第5页 |
| 当晚，奥菲莉观察伊尔玛、打听藏品 | `ophelie.facts[1]`、`victoire.facts[4]`；第8、9页 |
| 未注明时刻，奥斯卡听到家事片段 | `oscar.facts[1]`、`oscar.facts[2]`；第10页 |
| 23:30，伊尔玛布置塔楼后离开 | `irma.facts[1]`；第3、12页 |
| 23:40，莱斯特拉德向仪式杯投毒 | `lestrade.facts[2]`、`truth`；第6、11、12页 |
| 约23:40，伊尔玛目击持杖者离开 | `irma.facts[2]`、`cane_sighting`；第3、12页 |
| 约23:40，加斯帕在橘园秘密售钟 | `gaspard.private_secret`、`victoire.private_secret`、`clock_deal`；第4、8页 |
| 约23:40，维克图瓦目击另一名持杖者 | `victoire.facts[1]`、`victoire.facts[2]`、`orangery_alibi`；第8、12页 |
| 00:00，奥雷利安独饮仪式杯 | 原 `timeline.cup`、`truth`；第2、11、12页 |
| 00:00，埃莱奥诺尔坐在丈夫右侧 | `eleonore.facts[3]`；第5页 |
| 00:05，奥斯卡拔保险丝恶作剧 | `oscar.private_secret`、`oscar.facts[3]`、`fuse_prank`；第10、11、12页 |
| 00:05，奥雷利安在黑暗中抽搐 | 原 `timeline.blackout`；第12页 |
| 00:10，灯光恢复后发现死亡 | 原 `timeline.found`、`opening`；第2、12页 |
| 00:10，医生草率宣布心脏病发 | `lestrade.facts[8]`、`eleonore.facts[4]`、`quick_diagnosis`、`truth`；第5、6、11、12页 |

关键限制：伊尔玛与巴西尔未认出脸，维克图瓦没有目击下毒；奥斯卡认出医生但只看到泥手套。原作不确定的会面、发现剪茎、电话等时刻不补成整点。妻子11月1日离家计划与奥斯卡所闻“后天”分别保留，未消除原作表面日期差异；11月2日律师预约也只是预约，不新增案后已执行剧情。断电与投毒分开，00:10是发现死亡而非另造的精确死亡分钟。

## 已执行验证

执行方式：`PYTHONDONTWRITEBYTECODE=1 python3` 内联断言，调用真实 `load_scripts()`、`Game.state()`、`Game.result()`、`Game.context()`，生成器设为一旦调用就报错。未运行 playtest runner、服务器、浏览器、`private()`、`ai_turn()` 或任何模型生成。

复盘输入只读以下历史真实样本，保留其中原有投票目标、票因、玩家手牌、公开集合及结局：

| 样本 | 原真实票数 | 原日志成功 NPC 独立票调用 | 新复盘条数 | 开局公开条数 |
| --- | --- | --- | --- | --- |
| `docs/playtests/rain-lock-round1.state.json` / `.jsonl` | 4 | 3 | 18 | 3 |
| `docs/playtests/last-letter-round1.state.json` / `.jsonl` | 4 | 3 | 19 | 3 |
| `docs/playtests/ravenel-round1.state.json` / `.jsonl` | 8 | 7 | 33 | 3 |

全部断言通过：

1. 三案原 `timeline` 与分支 `HEAD` 相同；新增列表结构完整、展示键唯一，所有出现的钟点均已有于原 case 材料。钟点集合检查只是防止新增分钟，语义归属另外按上表核对。
2. 大厅状态对照删除 `revealTimeline` 的同案实例完全相同。使用历史真实开局快照的进程内副本，从读本推进至私聊阶段后，同样对照相等；所有 NPC 私聊 context 也逐项相等。没有产生回复或票。
3. 将历史真实终局 JSON 的可见输入映射到进程内状态，只调用复盘投影，不读取或写入 pickle checkpoint。`result.timeline` 等于新增列表，公开 `case.timeline` 仍是原三条。
4. 新旧同案复盘除了 `timeline` 外所有字段相同。历史真实票、票因、被指认者、平票项、个人目标与真相保持一致；读取复盘没有改变状态或版本，也没有授予未发现证据、扩充手牌或公开集合。
5. 删除新增字段后，复盘回退时间线与历史快照相同。三案角色及完整原始证据列表仍正常返回，包括当局未取得的材料；这不代表材料在实玩中已被发现或公开。
6. 历史成功动作在复盘前均为 `result: null`；复盘动作均无待指认角色，并有全员真实票。原日志成功独立票调用为3、3、7次，仅作历史证据，不冒称本次重新调用。
7. 验证前后上述六份历史 JSON/JSONL 的 SHA-256 一致。西部字段及文件未变，仍等待完整原作材料。模型调用计数为零。

UI 只做源码核对：现有 `ResultPanel` 确实使用 `result.timeline.map(...)`，而非开局 `state.case.timeline`。未做浏览器、视觉、移动端或完整 HTTP 回归验收；本次也没有重跑真实 NPC 独立票流程。全票公开时机由既有源码路径与历史日志共同核对，不把进程内投影当成新实玩。

本次不 commit、不 push，不修改 checkpoint，不倒改旧日志或旧终局快照。新的时间线属于当前 case 的复盘投影，历史样本文件继续保留原评测版本。
