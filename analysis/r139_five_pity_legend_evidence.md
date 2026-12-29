# Round 139（2026-12-29）：官方 f39「每 5 次招募必得传奇英雄」（池 600/15/16）实现 + 实机

## 1. 官方规则
- `HeroRecruitGeneralPool_replace.pbin` f39：池 600「1. 每5次招募必得传奇英雄。」；池 15/16「1. 潜龙出渊奖池开服持续5日；2. 每5次招募必得传奇英雄。」。
- 客户端万里江山页（图 555/r2083）底部：「每次普通招募必赠史诗或传奇 / 每5次普通招募必赠传奇」；并显示 next 提示「再普通招募 2 次必赠史诗或传奇 / 再普通招募 22 次必赠传奇」（注入 since/pity=4 时；客户端显示为 next+1 口径：nextPurple 1→2、nextOrange 21→22）。

## 2. 服务端实现（`server/hero_recruit.py`）
- 常量 `FIVE_PITY_LEGEND_POOLS = (600, 15, 16)`。
- `recruit_hero` 的 5 抽保底分支：
  - 对 `600/15/16`：按池 `pityOrange` **逐抽计数**，每满 5 抽（`_pity_run>=5`）把该抽替换为 `_ensure_card(p, _featured_hero(pool_id), allowed=_pool_hero_ids(pool_id))` → 必得 **5★ 英雄卡**（未拥有优先：featured→池内其它 5★；全部已拥有→featured 信物）；**不受本批是否已出其它英雄影响**；抽到后计数重置；记录 `_five_legend` 位置（info 返回 `five_legend`）。
  - 其余池沿用旧规则：整批未出新英雄且 `pity_before+count>=5` → 必得英雄卡（`pulls[-1]`）。
- 既有 10 连 featured 保底保留；5 抽/10 抽保底计数仍按池独立（R137/R139）。

## 3. 单测（167→168 项 OK）
新增 `test_five_pity_legend_round139`：
- **Case A（关键差异）**：池 600 五连，第 1 抽自然出英雄 1（`_apply_hero_card`），第 2–5 抽技能卡 → 第 5 抽仍强制 5★ 英雄（旧规则因“本批已出英雄”会跳过）；`pityOrange=0`、`gainedOrange>=2`、英雄数 +2（英雄 1 + 保底 5★ 新英雄）。
- **Case B**：池 600 单抽累计：前 4 抽无英雄（pity=4），第 5 抽必得 5★ 英雄、pity→0；第 6 抽不再强制（保持技能卡 20053、pity=1）。
- **Case C**：池 600 十连（全技能卡）→ 第 5、第 10 抽各必得传奇（2 张）+ 10 连 featured 保底（已拥有→信物）；pity=0。
- 既有 167 项全部保持通过（池 600 旧单抽用例因逐抽 `pity_run` 在 pity=0 时前 4 抽不触发、与旧行为一致）。

## 4. 实机（图 554–555；日志 `analysis/r139_pool600_live_log.txt` 10 行）
- 备份干净档 `analysis/_save_before_r139_pool600.json`；注入 `extroByPool["600"]={gainedOrange:0,totalRecruitCnt:4,sinceOrange:4,sincePurple:4,pityOrange:4,specialGranted:false}`、镜像 extro pool600、全局 total 46、pityOrange 4；11:14:28 重启重连（`Login_C2S`）。
- 万里江山页（图 555/r2083）：底部规则与 next 提示如 §1；11:16:02 单抽 `492 body=17 38004001100120001804480008d8045000`：
  - 日志：`RecruitHero pool=600 x1 free=False … spentItem={'item_id': 39002, 'amount': 1} newHeroes=[8] orange=1 pity=0 skillPoint+10 pulls=[[(1008, 1)]] continueReq=0 continueAct=1 continueStop=False limitStop=False specialHero=0 …` → **第 5 抽（pity 4+1）强制必得 5★ 英雄 8**（卡 1008，新英雄激活；原随机结果被替换为 `(1008,1)`）→ `493 (41 bytes)`。
  - 存档：`extroByPool["600"]={gainedOrange:1,totalRecruitCnt:5,sinceOrange:0,sincePurple:0,pityOrange:0,specialGranted:false}`；英雄 15→16（含 8）；552 池 600 `gained1 / idx5 / before0 / next25`；结果页（图 554/r2085）显示新英雄 8。
- 重登保持：11:16:39 重启重连后 `extroByPool["600"]` 同值、英雄 8 仍在；552 池 600 `gained1/idx5/before0/next25`。
- 恢复 `_save_before_r139_pool600.json` → 11:17:00 重连；干净档（14 技能/15 英雄/extroByPool 仅 201/无英雄 8）。
- 备注：11:15:00 曾出现一次客户端弹窗「protoId: 492 errorCode: 1」（为 R138 超上限 `RECRUIT_LIMIT` 遗留提示/重连前请求，服务器日志该时刻无新 492；点确定后回主城，重新进入招募页 11:15:44 起正常；非本轮 R139 逻辑错误；第一次点 11:15:44 命中按钮下方空白未触发，11:16:02 改点按钮中心 (961,872) 后成功）。

## 5. 边界与下一批
- 「每5次必得传奇」按池 `pityOrange` 逐抽计数（5 连/10 连/连续/单抽均生效）；抽到任何英雄（含自然出英雄）后计数重置（`pity_after=0 if new_heroes`），与官方循环未必完全一致（自建近似）。
- 10 连另保留自建 featured 保底（池 600/15/16 十连可能多于官方 2 张传奇）；池 19 的 10 连当时仍给 featured 英雄 12（非 5 特选）——**R140 已修复**：池 19 改为累计每 10 抽必得史诗/传奇并移出通用 10 连 featured，见 `analysis/r140_pool_rules_and_ten_pity_evidence.md`。
- 官方「每次普通招募必赠史诗或传奇」「10 次必赠史诗或传奇」未逐抽限制（本服抽卡仍可出技能卡/信物）；候选顺序/未拥有优先/已有→信物为自建。
- 下一批：按官方「每次必赠史诗或传奇 / 10次必赠史诗或传奇」核对抽卡内容保底 → D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。
