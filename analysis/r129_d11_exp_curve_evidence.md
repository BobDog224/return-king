# D11 Round 129（2026-12-29）：英雄经验曲线迁移到 story-1004 合并 HeroLvConfigData + 客户端 exp 语义修复（实机经验条 0/220000、0/6000）

> 接 R126 审计（HeroLvConfigData 合并基线 `server/hero_lv.json` 固化但服务端未消费）与 R128（D13 一键进阶 4739 实机）。
> 本轮完成 D11：服务端英雄经验从自建 flat 300/级、上限 30 → **HeroLvConfigData 合并累计曲线（Lv1–50，expNeed）**，并修正 `proto_Hero.exp` 语义（累计总经验），旧档自动迁移。

## 1. 客户端经验条真实逻辑（反汇编证据，mem22）

- `Menu_HeroListN.lua` L1947 Proto（`RefreshUI` 大函数）：
  - 1714-1721：`mgr.hero.Data:GetHeroLevel(heroId, data.exp)` → 返回 4 值 R21..R24；
  - 1726-1728：等级文字 `m_LabLv` 用 **`data.level`**（proto_Hero.level）；
  - 1785-1827：R24=isMax → 满级显示文案/进度；否则 `m_LabExp` 用 R22（当前级内经验）/R23（升级需求），`m_ProgBarEXP:SetProgress(R22 / R23)`；
  - 1830：`cfg:GetHeroLvConfigDataById(data.level).marchSoliderLimitUp` 显示领兵上限（如 Lv10=4000、Lv30=12000）。
- `HeroDataCtrl.lua` L2064-2087（`GetHeroLevel(heroId, exp)`）：
  - 取 `cfg.expId` → `GetHeroLvConfigData(expId)` 行按 `expNeed` 迭代：`if exp < row.expNeed then return prevLevel, exp - prevExpNeed, row.expNeed - prevExpNeed, false`；
  - 超出所有行 → 返回 `level=50, cur=exp-expNeed[50], need=-1, isMax=true`；
  - **即 `proto_Hero.exp` = 累计总经验**，等级由 expNeed 推出（等级文字另用 proto.level）。
- **旧实现根因**：服务端 `hero["exp"]` 存“当前级内经验（0..300）”，发 0 → 客户端 `GetHeroLevel(id, 0)` 得 level=1/cur=0/need=300 → 英雄面板在 15/20/30 级都显示 **0/300**；同时服务端用 flat 300 升级，与官方曲线（Lv15→16 需 10,000、Lv20→21 需 30,000、Lv30→31 需 220,000）不一致。
- 合并表关键值（`server/hero_lv.json`，expId1/2 相同共 100 行）：Lv2=300、Lv3=900、Lv10=27,900、Lv15=64,400、Lv16=74,400、Lv20=137,400、Lv21=167,400、Lv30=1,047,400、Lv31=1,267,400、Lv50=28,697,400；`property_point` 在 Lv10/20/30/40/50=10；`march_solider_limit_up` 400→20000、`power` 0→1000（领兵/战力字段本轮未重算，见残留）。

## 2. 服务端实现（Round 129）

- `player_data.py`：
  - 载入 `server/hero_lv.json` → `HERO_LV_EXP{level: expNeed}`；`HERO_LEVEL_MAX=max(level)=50`；`HERO_EXP_CURVE_VERSION=1`；`HERO_EXP_PER_LEVEL=300` 保留为“材料/打野每单位经验（自建；官方无经验道具表）”；
  - `hero_exp_need(level)` / `hero_level_from_exp(exp)`；
  - `migrate_hero_exp(p)`：旧 `hero.exp`（级内经验）→ `expNeed[level] + old_exp`（上限 `expNeed[50]`），写 `player.hero_exp_version=1`，幂等，并用 `cfdg.data` logger 记录 `hero_exp_migration ...`；
  - `Player.__post_init__` 末尾调用迁移（在默认英雄播种/属性点初始化之后）；`PlayerStore.get_or_create/reload` 亦调用；
  - `_apply_hero_level_ups`：`exp` 为累计总经验；`while lv<50 and exp>=expNeed[lv+1]: lv+=1; if lv%10==0: attr_point+=10`；满级 `exp=min(exp, expNeed[50])`；返回 levelFrom/levelTo/exp(累计)/gainedExp；
  - `add_hero_exp` / `hero_level_up` 保持入口；材料每单位 300 exp（自建）；`HERO_LEVEL_MAX` 50。
- 迁移日志（本次实机捕获）：`2026-12-29 09:14:05,012 INFO cfdg.data: hero_exp_migration uid=7116277387 heroes=15 -> HeroLvConfigData cumulative exp (v1, cap Lv50, Lv30 expNeed=1047400)`。

## 3. 实机证据（2026-12-29，09:11–09:14，服务端重启+重连）

1. **09:11:29** 服务端重启（新曲线）；客户端点「重试」重连（`[login.reconn] OnBtn_TryReconnect`），登录 `Login_C2S uid=7116277387` → 552 下发。
2. **09:12:14** 重开英雄列表（`Menu_HeroListN`），默认选中曹操：**30级 经验条 0/220000**（= Lv31 expNeed 1,267,400 − Lv30 1,047,400；旧为 0/300）——图 488/r1890；领兵 12000 与合并表 Lv30 一致。
3. **09:12:23** 选艳后（1478 heroId=4）：**10级 经验条 0/6000**（= Lv11 33,900 − Lv10 27,900；旧为 0/300）——图 489/r1891；领兵 4000 与 Lv10 一致。
4. **09:13:26 / 09:14:05 旧档迁移实测**：停服把存档改为旧格式（移除 `hero_exp_version`、所有 hero.exp=0，保留 level 30/30/30/10…）→ 重启 → 客户端重连 → 日志出现 `hero_exp_migration uid=7116277387 heroes=15 -> ... (v1, cap Lv50, Lv30 expNeed=1047400)`；存档被重写为 `hero_exp_version=1`、`heroes 14/18/16 exp=1,047,400、4 exp=27,900、2/1/3… exp=0`；客户端重登后仍显示 **30级 0/220000 / 10级 0/6000**（图 490/r1893，重连保持）。
5. **09:14:26 手动升级入口探测**：点经验条/数值区（1650,350 / 1850,350）无任何 UI/网络请求（无 UIName、无 CSHeader）；结合 ItemConfData 扫描 `经验` 命中 **0 个道具**、无 HeroExp 类表 → 本版本无手动经验/材料升级入口（D11b 保持“仅单测/无入口”，附可复核证据）。

## 4. 测试（154 项全绿）

- 新增 `test_hero_exp_curve_migration_and_levelups`：新档迁移值（14/18 Lv20=137,400；16 Lv15=64,400；4 Lv10=27,900；version=1）；累计 +300 不升级/再 +10,000 升 Lv16（exp=74,700）；20→21→30 跨级与 attr_point +10；10→20 跨级；Lv50 上限 cap 28,697,400 与 `HERO_LEVEL_MAX` 拒绝；存档保持；旧档（version=0、Lv15 exp=250）→ `64,650` 迁移、幂等、迁移后可升级。
- 更新：`test_hero_recruit_and_growth`（248 材料×2 → Lv15 exp=65,000；2897 +300 → 65,300；再 +31×300 → Lv16 exp=74,600）；`test_story1004_override_alignment`（断言服务端已消费合并表：HERO_LEVEL_MAX=50、hero_exp_need 各值、hero_level_from_exp 边界）；`test_hero_hunt.py`（+300/600 exp 在 Lv20/15 只累计不升级；胜/负/连杀/到达结算断言更新为累计 exp；`test_loss...` (10, 27,900)）。
- 迁移说明：旧档/R69 实机中“打野 +600 exp 使 20→22 级、面板 0/300”属**旧自建 flat 300 曲线**；R129 起按官方合并曲线累计（打野每击杀 300 exp 不变），英雄升级节奏放慢（Lv15→16 需 10,000；Lv20→21 需 30,000；Lv30→31 需 220,000），与官方一致。

## 5. 截图/日志

| 图 | 内容 |
|---|---|
| 488（r1890） | 曹操 30级 经验条 **0/220000**（官方合并曲线；旧 0/300） |
| 489（r1891） | 艳后 10级 经验条 **0/6000**（Lv11 33,900 − Lv10 27,900） |
| 490（r1893） | 旧档迁移+重连后 艳后 10级 **0/6000** 保持（迁移已写盘 version=1） |

日志：`analysis/r129_d11_exp_curve_server_log.txt`（含 1478/Login/552 与 `hero_exp_migration`）。

## 6. 残留（如实）

- 新曲线下“打野/2897 触发的实际升级”未再做实时画面（需 10,000/30,000 exp；单测覆盖跨级/多级/上限）；实机已验证经验条数值=合并曲线且迁移/重连保持。
- `HeroLvConfigData.power` / `march_solider_limit_up` 未在升级时重算（沿用英雄模板/招募值；当前 Lv10=4000、Lv30=12000 恰与表一致）；`talentPoint/unlockSkill*` 未接（D15 天赋线）。
- 打野每击杀 300 exp、材料每单位 300 exp 仍为自建（ItemConf 无经验道具表→无官方值）；D11b 入口未找到，保持 ⚠️。
- `attr_point` 现由客户端面板同款规则 +10/10级（与合并 propertyPoint 一致），初始 Lv10/20 属性点由既有 __post_init__ 池化规则给 10/20。
