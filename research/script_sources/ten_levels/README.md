# 十份公开剧本来源与适配入口

## 核验范围

`manifest.json` 的 `levels` 是最终十个不同故事。`complete=true` 表示已取得并核验原作完整游戏包，而不是所有原作都使用同一种五段式角色表。`materials` 记录各项材料的位置；`nativeFormatGaps` 如实记录原作未设置的材料类型；`sourceIssues` 记录矛盾，不将补写内容伪称为原作。

十本均包含真实谋杀，不计旧原创练习、宣传简介、不同语言的同一 Ravenel 或免费试玩不完整材料。每个故事的事实来自其发布者原始材料；这类作品没有独立的多来源“真相”，完整性核验以原始材料为依据。

## 逐本入口

以下路径相对于本目录。最终编号沿用父窗口分工。

| 关卡 | 故事 | 推荐角色数 | 完整文本入口 |
| --- | --- | --- | --- |
| 1 | Le testament de l'oncle Ferdinand | 7 | `levels/01_ferdinand.txt` |
| 2 | Dernier service au Grand Hôtel | 6 | `levels/02_grand_hotel.txt` |
| 3 | La dernière séance du manoir Ravenel | 8，也允许 6/7 | `levels/03_ravenel.txt` |
| 4 | The Golden Stapler Awards | 6，也允许 7/8 | `levels/04_golden_stapler.txt` |
| 5 | Le dernier bal des Corbin | 8，也允许 6/7 | `additional_sources/corbin_ball/game.txt` |
| 6 | 31 décembre 1999 | 8，也允许 6/7 | `additional_sources/new_year_1999/game.txt` |
| 7 | Game of Scandal: Lockingham Manor | 8，原作允许 5–13 | `additional_sources/game_of_scandal/game.txt` |
| 8 | The Snowglobe Murder at Frostwick Toys | 6 或 8；7 人规则有矛盾 | `levels/08_snowglobe.txt` |
| 9 | The Last Waltz at the Hotel Ambrose | 8 必需嫌疑人 | `levels/09_ambrose.txt` |
| 10 | The Business of Murder | 7 | `business_of_murder/original.txt` |

法国三本的完整合装 PDF 是 `your_scenario_fr/kit.pdf`，开场、所有角色本、主持页分别位于第 2–10、11–18、19–29 页。第一页是共用印发说明。完整 PDF 文本是 `kit.pdf.txt`，逐页原文在 `kit/pages/`。三个独立文本入口由官方 HTML 按故事边界截取，`textViews` 保留精确原始文本行范围和摘要校验值。

KraftyLab 三本的 HTML 就是完整游戏包，其“打印完整包”按钮为网页打印，不依赖未抓取的外部 PDF。角色卡、全部九条线索、主持流程、答案、评分、人数变体均在已保存 HTML 中。

Business of Murder 原始包 `business_of_murder/original.zip` 包含 21 个文件，全部展开在 `original/members/business/`：7 份背景与 7 份近期事件私密角色本，开场、邀请、主持说明、4 份证据。完整真相在凶手的 `tim.invite.txt`、`tim.start.txt`，原作主持说明要求最后由凶手讲述，不存在独立主持答案文件。

父窗口负责的 `additional_sources/` 仅作只读导入，本爬虫没有改写其中的原文件、爬虫或清单。导入时核对其 PDF 原始 SHA256，补充全量文本及每页文本 SHA256，并保留原 `retrievedAt`、URL、Content-Type。

## 必须保留的规则与缺口

- Golden Stapler 的 Margaret 仅在少于半数指认她时直接获胜；原指认步骤排除凶手写票。6 人删 June/Sam，7 人删 Sam，不能静默改成另一票数规则。
- Ravenel 的 7 人版去 Ophélie，6 人再去 Oscar；无 Oscar 时原作另给保险丝纸条、已离场背景。必须保留该替代材料。
- Frostwick 是 Nick 遭 Snowglobe Award 杀害的圣诞谋杀案，不是圣诞失窃。6 人去 Ivy/Wren；7 人的设置段与 Ivy 卡相矛盾，所以推荐用无歧义的 6 或 8 人版。
- Hotel Ambrose 的 8 嫌疑人必须全部保留。12 个证人全部已取得，但原作明确允许不使用证人，不属于自行删角色。
- Game of Scandal 原包有 12 嫌疑人加 Mrs Finch。抽签选唯一凶手，各嫌疑人均有 guilty/innocent 回答及对应真相结局；只算一个故事。原作允许删嫌疑人形成 5–13 人局，但 Mrs Finch 必须存在且不能为凶手。
- Game of Scandal 没有独立实体证据卡、精确钟点表或个人副目标段落；线索来自人物回答差异，时间线仅是晚宴、发现尸体、询问、投票、揭晓、供述的事件顺序。转为固定凶手、自由 AI 对话或新增搜证内容必须注明适配，不得声称这些是原作材料。
- Ferdinand 的 Renaud 目标说账页仍在图书室，但凶手自述及主持答案都说藏在夹克里。1999 的 Sandrine 电话结束时刻在证据和答案中差一分钟。原始文件未被修改。

## 重复运行与校验

本次实际运行环境：`/tmp/ten-levels-venv/bin/python`。正式爬虫仅需 `pypdf`；额外安装过的 `pdfplumber` 未用于生成这十本的正式文本。

已有资产的幂等重建与导入：

```bash
/tmp/ten-levels-venv/bin/python research/script_sources/ten_levels/crawl_ten_levels.py
```

重新请求本爬虫负责的公开来源：

```bash
/tmp/ten-levels-venv/bin/python research/script_sources/ten_levels/crawl_ten_levels.py --refresh
```

父窗口三份来源的下载由其独立 `additional_sources/crawl.py` 提供；主爬虫读取其清单并校验，不覆盖所有者文件。全新环境需先具备该目录的原始文件及清单，再运行主爬虫。失败不会被标记成完整，原始哈希不一致也会阻止合并。

`manifest.json` 中：

- `assets`：正式十个故事引用的真实 HTTP 资产，含 exact URL、最终 URL、取回时刻、Content-Type、原始 SHA256、完整文本映射及逐页映射。
- `levels`：十个故事、角色数及原作人数变体、完整性证据、来源缺口、版权注意事项。
- `textViews`：不改原文的逐本截取映射与 SHA256。
- `candidateAssets`、`excluded`：真实取得的候选、失败记录与不计入原因。

## 未计入来源

Sour Grapes of Wrath 的 69 页原 PDF 已保存，但内嵌字体编码造成 `pypdf`、`pdfplumber` 抽取乱码；未将乱码文本标为可用完整本。为 OCR 安装 Tesseract 时 Homebrew 在沙箱内更新与清理失败，因此停止系统依赖操作，未继续尝试绕过限制。

Ruth Ware 历史页面中的角色包和主持包链接，在真实下载时全部返回 HTTP 404，没有以 WebFetch 历史页面代替下载。Jazz Age Jeopardy 和 Malachai Stout 公开页提供 $0 checkout，但没有取得完整包；没有绕登录、提交个人资料或支付流程。teambuilding 内嵌案件缺私密角色本，Way Out West 仅取得简介和背景，均未计数。

Meurtre au MoonShine 原始 DOCX 及全部内部资产保留为候补，没有混入正式十关。其新娘姓名 Elizabeth/Eleonore 不一致，且缺精确案发钟点。

## 来源

1. [Your Scenario 法国完整三本](https://www.your-scenario.com/scenario-murder-party/kit)；[29 页 PDF](https://www.your-scenario.com/kits/kit-murder-party-your-scenario.pdf)。
2. [KraftyLab Golden Stapler](https://www.kraftylab.com/blog/murder-mystery-game)。
3. [Idées de Jeux Corbin PDF](https://www.idees-de-jeux.fr/imprimer/murder-party/murder-party-halloween.pdf)。
4. [Idées de Jeux 1999 PDF](https://www.idees-de-jeux.fr/imprimer/murder-party/murder-party-nouvel-an.pdf)。
5. [Game of Scandal 完整公开 PDF](https://d3ddkgxe55ca6c.cloudfront.net/assets/t1738751666/a/8f/7b/murder-mystery-pack-game-of-scandal-2325629.pdf)。
6. [KraftyLab Frostwick](https://www.kraftylab.com/blog/christmas-murder-mystery)。
7. [KraftyLab Hotel Ambrose](https://www.kraftylab.com/blog/1920s-murder-mystery)。
8. [J. Hanju Kim / Darkshire](https://www.darkshire.net/jhkim/rpg/murder/business.html)；[完整原版 ZIP](https://www.darkshire.net/jhkim/rpg/murder/bmurder_txt.zip)。

公开可下载不等于允许商业改编或再分发。尤其 Game of Scandal 的 PDF 有 Scholastic 2024 版权说明；FédéGN 的说明也将剧本使用限定于私人活动。应用中的翻译、玩法改编与发布权须分开处理。
