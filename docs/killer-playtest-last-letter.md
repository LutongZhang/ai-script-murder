# 末班来信凶手模式测评

日期：2026-11-19。单局证据，趣味 **3/5**、沉浸 **3/5**、策略 **3/5**。已有值得尝试的角色博弈，尚不能判定稳定好玩；失利本身不扣分。本范围未见P0。

## 方法边界

独立只读主agent提供的真实 `Game`＋本机traex前台日志及最终快照，对照当前产品代码、UI与节奏改动文档；未运行game/runner、生成NPC、修改产品代码或commit/push。只采纳25条 `ok=true` 动作：3次私聊、6次公聊、3张NPC独立票；14次权限失败及2次严格50秒预算超时不算回复。六阶段走完，但私聊成功发生在搜证阶段，唐梨私聊未成功。不是浏览器全流程验证，也不代表其他剧本。

## 策略与反馈

玩家先以“借钥匙不等于杀人”争取顾鸣，获得调度记录；追问又换得借用簿。顾鸣答“我答应你先核实证据再下判断”，但继续追问包厢行踪，合作不是无条件包庇。陆行舟给出餐车不在场证据，反问“你去那儿做什么？”两人立场有区别。

搜备餐区、古董箱、办公室后，玩家只公开赝品收据，保留责任书、围巾、镇纸。顾鸣将赝品限定为动机，陆行舟承认赔偿纠纷而否认杀人，转移嫌疑得到真实回应但未奏效。持有不等于独占：陆行舟也能公开镇纸。玩家中途插入“没有承认用镇纸杀人”，队列仍为陆行舟、顾鸣，后续承接围巾与文件争议，插话确有参与价值。

最终三人投许知遥，玩家投陆行舟，3:1被识破；责任书隐藏目标达成，口头提及不等于公开原件。票因以死亡区间、钥匙、背影、备餐区及纤维串联，不靠责任书定罪。顾鸣明确“这些还是间接证据”，唐梨保留没看清脸，陆行舟否认目击动手，结局可解释；未证明结盟能改变投票。

## 改动与必修项

当前代码已明确凶手自保与平票规则、公聊逐人暂停、间隙操作及全票揭晓，补齐参与和复盘反馈；这是静态核对，不冒称UI实测通过。

首轮陆行舟只谈不在场，却在 `evidenceIds` 填入镇纸，提前暴露玩家保留的物证，影响公平性。现有完整title提示及校验已针对它修复；旧局不回改，修复后完整新局仍待实玩。

1. **P1：预设口供污染。** 唐梨说“这跟你说一直在办公室对不上”，成功对话中玩家从未如此声称；`service_note.detail` 却预写此矛盾。最小修复：删除该后半句，prompt补“证据描述、角色策略不是实际口供；只能引用可见对话中说过的话”。验收需保留质疑行踪，但不能凭空指控前后矛盾。
2. **P1：全证据链复述拖慢博弈。** 第二轮三人共696字符、模型等待119.05秒，虽有新服务记录和借用簿，仍反复串同一链。公聊prompt最小补“每次聚焦最新争议，通常80–160字，最多一个主要追问；除新出示或被质疑所需，不复述整条证据链”，保留完整title规则与票因。

## 证据索引

- [真实日志](file:///tmp/killer-foreground-last_letter-round1.jsonl)：L5/7/9私聊，L21沉默分享，L26–33公聊与插话，L37/39/41独立票；[最终快照](file:///tmp/killer-foreground-last_letter-round1.state.json)交叉核对。
- [服务记录](file:///Users/bytedance/Desktop/code/ai-npc-detective-demo/backend/scripts/last_letter.json#L28)、[公聊prompt](file:///Users/bytedance/Desktop/code/ai-npc-detective-demo/backend/game.py#L467-L507)、[分享校验](file:///Users/bytedance/Desktop/code/ai-npc-detective-demo/backend/npc_ai.py#L304-L313)。
- [UI改动](file:///Users/bytedance/Desktop/code/ai-npc-detective-demo/docs/killer-mode-development-ui.md)、[节奏改动](file:///Users/bytedance/Desktop/code/ai-npc-detective-demo/docs/killer-mode-development-pacing.md)仅作变更说明，不替代真实对局。
