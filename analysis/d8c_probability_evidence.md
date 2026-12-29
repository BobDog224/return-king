# D8c「概率详情」调查与热更补数据（Round 105；未闭环，仅数据/根因推进）

## 1. 现象（实机）

- 招募页「奖池预览」→ `Menu_HeroLotteryReward` 正常打开（英杰池 500（R141 前 700）：英雄/技能页签、10 位英杰卡、图 352）；
  点击左上「概率详情」按钮（约 316,326 处，另试 260/370/316,310 多次）：**无任何弹窗、无 Lua 报错、无 C2S 请求**
  （logcat 无 UIName/attempt to index；server 无新包）。
- 对照：D8a/D8b 仍正常（奖池预览可开、列表真实渲染）。

## 2. 客户端脚本（mem19，base 0x41a38000000；另 mem20 base 0x25462000000 复核）

- `./Module/HeroLottery/UI/Menu_HeroLotteryReward.lua.bytes`：
  - 两个 handler（0x41a3b687700 L83-86、0x41a3b687780 L92-95）完全一致：
    `row = mgr.cfg:GetHeroRecruitGeneralPoolById(lotteryId)`；`UIUtil.ShowYes(row.probabilityDesc, true)`。
  - `OnCreate`（0x41a3b687480 L29-77）未直接绑定「概率详情」按钮；按钮点击由 cell 回调链进入。
- `./Module/HeroLottery/UI/Pan_HeroLotteryRewardCell.lua.bytes`：
  - `OnCreate`（0x41a3b68bb00 L59-99）：`AddBtnListener(m_BtnProbability, OnClickProBtn)`；
  - `OnClickProBtn`（0x41a3b68dd80 L191-193）：调用 upvalue `clickProCall`；
  - 另有 `0x41a3b68eb80 L464-469`：`UIUtil.OpenDropRatePage()`（无参，疑为另一种「掉率/概率」入口）。
- 结论：当前预览页「概率详情」的预期路径为 cell `m_BtnProbability → clickProCall → MenuReward handler → ShowYes(probabilityDesc)`；
  `probabilityDesc` 为 nil 时 `ShowYes` 静默无弹窗（与 D8c 旧结论一致）。

## 3. 配置字段定位（ResHero.pb）

- 从设备拉取 `res/main/protobuf/cfg/pb/ResHero.pb`（70733B，`analysis/ResHero.pb`），其中含 `probabilityDesc`：
  位于 `HeroRecruitGeneralPool` 消息（约 offset 16162 起）的字段描述：
  `probabilityDesc`（field 21，optional string；json_name 亦为 probabilityDesc），紧随 tagAtlas(19)/tagSprite(20) 之后，
  后接 guaranteedOrange(22)/guaranteedPurple(23)。
- 原 `HeroRecruitGeneralPool` 各行（story-1004 replace 119 行）**均无 field 21**；600 行有 f39（“1. 每5次招募必得传奇英雄。”）但那是另一字段，不用于概率详情。

## 4. 本轮热更数据改动

- 脚本 `analysis/patch_s1004_probdesc.py`：读取 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（XOR encrypt），
  为 **119 行**逐行写入 field 21 `probabilityDesc`（原 f21 若有则替换），重新 XOR 加密写回（89082B）。
- 文案——按 `server/hero_recruit.py` 的**自建规则**如实描述并标注「【本服自建规则】」（官方概率表未解密，不冒充官方）：
  - **池 500 传奇英杰（R141 前自建 700；官方 500 行 type=8/2055 券 1/5/featured 26/57 英杰/每日上限 200 已服务端强制 R142）**：2055×1（五连×5，客户端未开放入口）；必得未拥有传奇英杰（5★、激活英杰状态 +10 自由属性点）；
    全拥有转信物；每次 +10 技能点。
  - 池 1 精锐招募：12% 英雄 / 50% 英雄信物 / 38% 技能信物；+0 技能点。
  - 缺组活动池（201-203、600、19 等）：10% 当期 UP；其余按奖池预览清单权重（英雄重复转信物、技能包发技能道具）；
    连续 5 次未出新英雄必得未拥有英雄（优先 UP）；10 连必得 UP 本体；201-203 每次 +20 技能点、其余 +10。
  - 其它普通池：10% UP / 22% 随机英雄 / 36% 英雄信物 / 32% 技能信物；5 抽保底；+10 技能点。
- 设备侧验证：登录 1379 `ActivityConfigureUpdateNtf(hotfix HeroRecruitGeneralPool_replace.pbin)` 73975B；
  设备 overlay `/data/data/com.chongfn.tmaoe/files/doc/ifs/res/cfg/protobuf/cfg/pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`
  = 89082B（18:36 更新），解密后含「本服自建规则」119 处；重启后客户端内存（mem20）中亦见 119 份文案。
  即 **f21 数据已成功下发并被客户端载入**。

## 5. 仍未闭环

- 2026-12-28 18:36 / 18:46 两次（其中 18:46 为补数据后冷启动重登）点击「概率详情」：
  **仍无弹窗、无报错、无 C2S**。因此问题不只在 `probabilityDesc` 缺数据，可能还有：
  - 当前预览页左上「概率详情」按钮未绑定到 `OnClickProBtn`（`OnCreate` 中未见 m_BtnProbability；可能由父级 LoadTemplateBox 传入
    `SetClickProCall` 回调，但父脚本 `Menu_HeroLotteryReward` 内未见 `SetClickProCall` 字符串）；
  - 或按钮被上层 `m_BtnBlankPress`/遮罩拦截，或 `UIUtil.ShowYes` 实现需要不同的参数/文本键（`UIUtil` 主 chunk 未在已扫描源码中
    找到 ShowYes 定义，疑 C#/XLua 或主 chunk 未抓取到）；
  - 或 `GetHeroRecruitGeneralPoolById(lotteryId)` 的 `lotteryId` 在预览上下文中为 nil/非 700。
- 下一轮继续：在 mem20 中追踪 `m_BtnProbability`/`OnClickProBtn` 的绑定关系与 `SetClickProCall` 调用方；
  或从其他池/入口（如奖池预览内的“概率”按钮 `OpenDropRatePage`）定位可触发路径；同时确认 `UIUtil.ShowYes` 的实现与入参。
- D8 状态保持：**功能（预览/列表）✅ / 内容准确性（官方概率）⚠️**；D8c「概率详情」仍未实机弹出，不得记闭环。

## 6. 测试与文件

- 无 Python 逻辑/测试改动；`python -m unittest discover -s server\tests` 仍 **135 项 OK**。
- 新增：`analysis/patch_s1004_probdesc.py`、`server/hotfix/HeroRecruitGeneralPool_replace.pbin`（更新，119 行 f21）；
  证据本文档；截图 352（预览页概率详情按钮，点击无弹窗）、353（补数据后招募页）。

## 7. Round 106（2026-12-28）：真正根因——「概率详情」是官方外链，不是游戏内弹窗

在 mem20（base 0x25462000000，预览页打开时抓取）继续追 `Pan_HeroLotteryRewardCell` 的子 proto：

- 类 proto（0x254653b5480，L0-0）的 children 数组（ptrs[2]=0x254694d3720，索引 1..18）中：
  - child[15] = **0x254653b6580（L464-469）**：`UIUtil.OpenDropRatePage()`（无参）；
  - 类 proto `SETFIELD ... key='OnClickProBtn'`（instr 118）绑定的是 children[15]（CLOSURE instr 117, Bx=15）→
    **OnClickProBtn → UIUtil.OpenDropRatePage()**。之前的 `clickProCall` 回调（MenuReward L83-86/L92-95 读 `probabilityDesc`）
    并非本按钮路径（应为其它入口/遗留回调）；R105 补的 f21 `probabilityDesc` 数据对当前按钮不起作用（保留无损，后续可支持其它回调）。
- `UIUtil.OpenDropRatePage`（`./Util/UI/UIUtil_Other.lua.bytes` 0x254628e6480 L141-155）：
  - `if SysUtil.IsGlobal() then UIUtil.ShowMsg('Text_ProvinceSelect_NotOpen_Des'); return end`
    （Text_ProvinceSelect_NotOpen_Des = “此处暂不开放，请领主大人换一处试试吧。”）；
  - 否则 `local row = mgr.cfg:GetMiscConfById(1)`；`url = 'https://dg.qq.com/webplat/info/news_version3/58876/58877/m22333/202109/900062.shtml'`；
    若 `row.platformJumpConf.urlDropRatePage` 存在则用它；
  - `OpenWebUrl(url)`（C#/SDK 外部浏览器/Jump 能力；其它 PlatformAbility 工具同用）。
- 配置核对：`MiscConf.pbin` 行 1 的 field **36**（platformJumpConf）内即含
  `urlDropRatePage = https://dg.qq.com/webplat/info/news_version3/58876/58877/m22333/202109/900062.shtml`
  （官方概率公示页）。
- 实机（18:51）：点「概率详情」后**立即截屏**（r1382）无“此处暂不开放”toast → `SysUtil.IsGlobal()==false`；
  logcat 无浏览器/Intent/URL 相关记录、`topResumedActivity` 仍为游戏 → `OpenWebUrl` 在模拟器（无默认浏览器/无外网）静默失败；
  全程无 Lua 报错、无 C2S。

### 结论（D8c 定性）

- 「概率详情」在官方客户端就是**跳转官方概率公示网页的外链**，客户端内不渲染概率文本/弹窗；
  离线私服/模拟器无法打开展示属**环境边界**，不是缺少 `probabilityDesc` 数据、也不是服务端可修复的弹窗。
- 因此 D8c 不再按“补弹窗数据”推进；若未来要提供概率说明，只能在客户端内自建界面（属新增自建 UI，需另立项并标注），
  或保持外链边界。D8 状态：**功能（预览/列表/已有数量）✅ / 内容准确性（官方概率为外链不可达 + 自建映射）⚠️**。
- R105 的 f21 热更数据保留（对当前按钮无效但无害，供其它 `probabilityDesc` 回调/后续使用）。
