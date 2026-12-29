# -*- coding: utf-8 -*-
"""Round 146 文档更新：D10 心愿剩余（保底强制/539 三槽/330 intoLimit=2/赛季跨赛季/7003 货币）+ 历史句指针。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 146（2026-12-29）**：**D10 心愿剩余收口**——"
    "**保底强制路径实机**（539 芈月 50/50、373 曹操 25/25、330 沉默誓言/波澜攻势 60/60，均命中 `wishGuaranteed/wishFinished`）；"
    "**539 神策心愿三槽实机**（芈月/嬴政/陆逊，22 抽三心愿保底/提前完成，2205 领 20 档→7003×100）；"
    "**7003 为道具入包、使用 178 后转帝国币**（items 150→250→164、coins[15] 1000013746→1000013832，顶栏同步）；"
    "**赛季心愿 351/361/367/373/385 跨赛季规则实现+实机**（`wish_season.json` 10087→10088：373 清空 0/25、0/50、0/40；"
    "再选曹操 `WISH_SEASON_HERO_USED`；改选屋大维成功；`everObtained` 保留、每赛季上限 2；非赛季 539 保留）；"
    "**330 技能心愿 intoLimit=2 实机**（0/2→1/2→2/2、两轮保底 20012/20079、`action='reopen'`、2/2 后无许愿入口）；"
    "概率提升曲线复核仍不可还原（⚠️ 自建）、resWishVersion 未发；单测 176→177（`Round146WishSeasonTests`），图 598–628。"
    "R145 D13 属性点 +20/1031/244 入口复核保持。**D9 官方阈值仍 ⚠️（AOEPBIN）；下一批 D15/D16 天赋装备（先勘查可做项）→ 奖池推荐/复刻日历 → D17 剩余。**"
)

README_SEC = """
## 117. Round 146（2026-12-29）：D10 心愿剩余——保底强制/539 三槽/330 intoLimit=2 实机 + 赛季跨赛季规则（实现+实机）+ 7003 道具→货币核对（177 项测试）

- **目标**：收口 R144 心愿剩余高优项——① 保底强制路径实机；② 330 技能心愿 intoLimit=2 重开；③ 539 三槽；④ 赛季池（351/361/367/373/385）跨赛季清空/每赛季 2 英雄/每英雄 1 次；并核对 7003 道具→货币行为与顶栏、复核概率提升曲线未用字段。
- **服务端**：`server/wish_recruit.py` 新增 `SEASON_WISH_POOLS=(351,361,367,373,385)`、`SEASON_HEROES_MAX=2`、`current_season_id()`（env `CFDG_WISH_SEASON_ID` > `server/wish_season.json` > `"10087"`）、`ensure_wish_season(rec)`、`mark_wish_finished(rec,pool_id,reward_id)`；`get_wish_state` 先 ensure；`choose_wish` 赛季池校验 `everObtained → WISH_SEASON_HERO_USED`、`len(obtained)>=2 → WISH_SEASON_LIMIT`（既有 `WISH_CONVERT_MAX` 保持）。`server/hero_recruit.py` `_wish_draw_batch` 完成位调用 `mark_wish_finished`。`server/player_data.py` 552 `_hero_recruit_attr` 派生 extro 前先 ensure，首包即显示新赛季重置。`server/wish_season.json`（新）默认 `season_id=10087`（与 552 seasonData.seasonId 一致）；沙箱无官方赛季滚动协议，改文件/env 并重启即模拟下赛季（官方对照 ⚠️）。
- **单测（176→177 OK）**：`Round146WishSeasonTests.test_season_wish_cross_season_rules_round146`：367 两槽选曹操/张飞→打桩完成→`obtained/everObtained`；再选已得→`WISH_SEASON_HERO_USED`；选第三人→`WISH_SEASON_LIMIT`；非赛季 376 不受影响；env 10088 后 `build_user_attr` → 367 状态/extroByPool/poolDaily/poolTotal 清空、552 槽回默认、wishPoolRewardIdSet 重算、376 保留；新赛季 2000018 拒、2000040+2000083 完成→obtained 2 个、everObtained 累计；再选→`WISH_SEASON_LIMIT`；重登保持。
- **实机（12:48–13:11；图 598–628；`analysis/r146_wish_remaining_live_log.txt` 78 行；`_save_before_r146_wish.json` / `_save_after_r146_wish_live.json` / `_save_after_r146_season_10088.json`）**：
  - **539 三槽+保底强制**：面板 0/50、0/200、0/100、档位 20/40/80、招募 0/80（图 598）；2199 `body=27 089b04…` 选芈月 2000052/嬴政 2000079/陆逊 2000154（图 599）；注入 slot1 `beforeGua=49`→重登 49/50（图 600）→第 1 抽 50/50「下抽必得」、`pulls=[[(1162,1)]]`（图 601）→第 2 抽 `pulls=[[(19052,1)]]`、**`wishGuaranteed=[1] wishFinished=[1]`**、slot1 `beforeGua=50 intoCount=1 isFinishWish=true finishWishReward=2000052`（图 602/603）→4 个五连 22 抽：嬴政、陆逊分别提前完成（`wishFinished=[2]`、`[3]`），三心愿均 1/1、招募 22/80（图 604）。
  - **7003 行为**：2205 领 20 档 → `granted=[{'id': 7003, 'n': 100}]`（图 605）；`items[7003] 150→250`、`coins[15]` 仍 1000013746（顶栏不变，图 606）；背包 178 使用 86 个 → `UseItem id=7003 number=86 -> ok (coin)`、`items[7003] 250→164`、`coins[15] 1000013746→1000013832`、顶栏同步（图 607）→ **7003 是道具，使用后转帝国币**；领取不自动入账。
  - **373 跨赛季**：赛季心愿=pool 373：0/25、0/50、招募 0/40、档位 10/20/40（图 608）；选曹操 2000018+吕布 2000037（图 609）；注入 slot1=24→第 1 抽 25/25（图 610）→第 2 抽 `pulls=[[(19018,1)]]`、`wishGuaranteed=[1] wishFinished=[1]`、`wishSeason={10087, obtained:[2000018], everObtained:[2000018]}`（图 611）；`wish_season.json`→10088 重启重登 → 373 **0/25、0/50、0/40、两槽空**（图 612）；再选曹操 → `WISH_SEASON_HERO_USED`、客户端 `protoId: 2199 errorCode: 1`（图 613）；改选屋大维 2000034 成功、`wishSeason={10088, obtained:[], everObtained:[2000018]}`（图 614）；10088 快照中 539 `activeRewarded=[20]`/三槽完成/total 22/`7003=164`/`coins[15]=1000013832` 保留，373 旧状态清空；恢复 10087+干净档（图 615）。
  - **330 技能心愿 intoLimit=2**：面板 0/60、心愿实现次数 0/2、档位 40/80/120、招募 0/120（图 616）；选愿页 9 技能（图 617）；选沉默誓言 2020012（图 618）；注入 beforeGua=59→第 1 抽 60/60「下抽必得」（图 619/620）→第 2 抽 `pulls=[[(20012,1)]]`、`wishGuaranteed=[1]`、intoCount=1、1/2（图 621/622）；2199 选波澜攻势 2020079 → `action='reopen'`、beforeGua=0、intoCount=1、0/60（图 623）→注入 59→第 3 抽普通命中 20012、第 4 抽保底 `pulls=[[(20079,1)]]`、intoCount=2、2/2、招募 4/120（图 624/625）；2/2 后点已实现卡片客户端报 `Menu_ChooseWishHero.lua:1151 selectWishPoolCfg nil`、空选愿页未发 2199（图 626）；注入 `intoCount=2, rewardId=0` 显示「心愿已实现」无许愿入口（图 627）；恢复干净档 0/60、0/2（图 628）。**`WISH_CONVERT_MAX` 仍仅单测**。
- **概率曲线/未用字段复核（负结果）**：1004 的 26 池 `guaCntFluctuation` 全缺省/0；65535 `WishRecruitControlConfig` 81 行中非 0 仅 14 行（IDs 10004+，不含 319..549）；65535 `WishSelectPoolConfig` 72 行 `rareId` 分布 {3:38,2:1474,1:318}、`needRedDot` 全=1、我方仅用 wishPoolId {10,11,86,89,90,91,92}；mem23 字符串扫描 `guaCntFluctuation` 1 处、`rareId` 1 处、`needRedDot` 0 处（仅元数据/无 Lua 读取）→ 官方“概率逐步提升”曲线仍不可还原，候选等概率自建 ⚠️；`resWishVersion(39)` 仍未发（已加载 Lua 不读）。
- **边界（如实）**：官方对照 ⚠️（跨赛季协议未取得、wish_season.json/env 模拟；概率曲线自建；resWishVersion 未发；rareId/needRedDot/guaCntFluctuation 未用）；`WISH_CONVERT_MAX`、`WISH_SEASON_LIMIT` 兜底、2500285 的 228 档、高级招募(928)心愿池抽卡、其余 22 池仅配置/单测；实机覆盖 376/539/373/330；`beforeGua` 达标为注入态；330 实机点已实现卡片客户端 Lua 报错为客户端边界；重启时金币按沙盒 `NEAR_INFINITE_COIN=999999999` 补足。
- **证据**：`analysis/r146_wish_remaining_evidence.md`、`analysis/r146_wish_remaining_live_log.txt`、`_save_before_r146_wish.json`、`_save_after_r146_wish_live.json`、`_save_after_r146_season_10088.json`、图 598–628。
- **下一批**：D15/D16 天赋装备（先勘查 HeroTalentConfData/HeroTalentTraitConfData 可读性与入口，AOEPBIN 部分保持 ⚠️）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如版本确无入口则保持单测+⚠️）→ D17 剩余；心愿后续：其余 22 池抽查、高级招募路径、官方概率提升曲线（若后续能定位）。
"""

PLAN_SEC = """
## 142. Round 146（2026-12-29）：D10 心愿剩余——保底强制/539 三槽/330 intoLimit=2 实机 + 赛季跨赛季规则（实现+实机）+ 7003 道具→货币核对（177 项测试）

- 目标：收口 R144 心愿剩余高优项（保底强制实机、330 intoLimit=2 重开、539 三槽、赛季池跨赛季规则），核对 7003 道具→货币，复核概率曲线字段。
- 服务端：`wish_recruit.py` 新增赛季规则（`current_season_id/ensure_wish_season/mark_wish_finished`、2199 `WISH_SEASON_HERO_USED`/`WISH_SEASON_LIMIT`）；`hero_recruit.py` 每赛季 2 英雄记录；`player_data.py` 552 首包前 ensure；`server/wish_season.json`（默认 10087）；`tests` 新增 `Round146WishSeasonTests`（176→177 OK）。
- 实机（12:48–13:11；图 598–628；日志 78 行）：① 539 三槽（芈月 2000052/嬴政 2000079/陆逊 2000154）+保底强制（注入 49→50/50→`wishGuaranteed=[1] wishFinished=[1]`、`pulls=[[(19052,1)]]`）+4 五连 22 抽三心愿完成；2205 领 20 档→7003×100、items 150→250、顶栏帝国币不变；178 使用 86→items 164、coins[15] 1000013746→1000013832。② 373 赛季心愿：曹操 2000018+吕布 2000037、注入 24→第 2 抽保底 `pulls=[[(19018,1)]]`、wishSeason obtained/everObtained；切 10088 后 0/25、0/50、0/40；再选曹操 `WISH_SEASON_HERO_USED`（客户端 errorCode 1）；改选屋大维 2000034 成功；非赛季 539 保留（activeRewarded [20]/total 22/7003 164/coins15 1000013832）。③ 330 技能心愿：0/2、选沉默誓言、59→60/60→保底 `pulls=[[(20012,1)]]`（intoCount=1）；2199 选波澜攻势 `action='reopen'`（0/60、intoCount=1）；再保底 `pulls=[[(20079,1)]]`（intoCount=2、2/2、4/120）；2/2 后客户端无许愿入口；点已实现卡片客户端 Lua 报 `selectWishPoolCfg` nil 未发 2199 → `WISH_CONVERT_MAX` 仍仅单测。
- 概率曲线负结果：1004 26 池 guaCntFluctuation 全 0；65535 仅 14 行非 0 不含 26 池；rareId 分布 {3:38,2:1474,1:318}、needRedDot 全 1；mem23 无 Lua 读取 → 仍自建 ⚠️；resWishVersion 未发。
- 边界：官方对照 ⚠️（赛季协议/滚动模拟、概率曲线、resWishVersion、rareId/needRedDot/guaCntFluctuation 未用）；`WISH_CONVERT_MAX`/`WISH_SEASON_LIMIT` 兜底/2500285 228 档/高级招募/其余 22 池仅单测/配置；beforeGua 注入态；330 客户端 Lua 边界；干净档已恢复（15 英雄/22 道具/7003=150/coins[15]=1000013746/无 wishState/wishSeason=None）。
- 证据/文档：`analysis/r146_wish_remaining_evidence.md`、`r146_wish_remaining_live_log.txt`、三份存档快照、图 598–628；清单 D10/§CS Round 146、README §117、本 §142。
- 下一批：D15/D16 天赋装备（先勘查 HeroTalentConfData/HeroTalentTraitConfData 可读性与入口）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余；心愿后续：其余 22 池抽查、高级招募、概率提升曲线。
"""

CHECKLIST_SEC = """
## CS. Round 146（2026-12-29）：D10 心愿剩余——保底强制/539 三槽/330 intoLimit=2 实机 + 赛季跨赛季规则（实现+实机）+ 7003 道具→货币核对（177 项测试）

- **目标**：收口 R144 心愿剩余高优项：保底强制路径、330 技能心愿 intoLimit=2 重开、539 三槽、赛季池（351/361/367/373/385）跨赛季规则；核对 7003 道具→货币与顶栏；复核概率提升曲线未用字段。
- **服务端实现**：`server/wish_recruit.py`：`SEASON_WISH_POOLS=(351,361,367,373,385)`、`SEASON_HEROES_MAX=2`、`current_season_id()`（env > `server/wish_season.json` > `"10087"`）、`ensure_wish_season(rec)`、`mark_wish_finished`；进入新赛季清空 5 池 wishState/extroByPool/poolDaily/poolTotal、`obtained=[]`、保留 `everObtained`、重算 `wishPoolRewardIdSet`；`choose_wish` 赛季池 `WISH_SEASON_HERO_USED`/`WISH_SEASON_LIMIT`（`WISH_CONVERT_MAX` 保持）。`server/hero_recruit.py` 完成位记录 `wishSeason`。`server/player_data.py` 552 首包前 ensure。`server/wish_season.json` 默认 10087。官方对照 ⚠️（f39 文本依据；官方赛季切换协议/抓包未取得，赛季标识与滚动为自建）。
- **单测（176→177 OK）**：`Round146WishSeasonTests.test_season_wish_cross_season_rules_round146`（367 两槽完成→obtained/everObtained；everObtained 拒绝；每赛季 2 英雄 `WISH_SEASON_LIMIT`；非赛季 376 不受影响；env 10088 清空 5 池/保留 376/552 首包默认；新赛季再选/完成/上限/重登；`wishPoolRewardIdSet` 重算）。
- **实机（12:48–13:11；图 598–628；`analysis/r146_wish_remaining_live_log.txt` 78 行）**：
  - **539 三槽+保底强制（图 598–604）**：三槽 0/50、0/200、0/100；2199 选芈月 2000052/嬴政 2000079/陆逊 2000154；注入 slot1=49→第 1 抽 50/50「下抽必得」`pulls=[[(1162,1)]]`→第 2 抽 `pulls=[[(19052,1)]]`、`wishGuaranteed=[1] wishFinished=[1]`、beforeGua=50/intoCount=1/isFinishWish=true/finishWishReward=2000052；4 个五连共 22 抽：嬴政（`wishFinished=[2]`）、陆逊（`[3]`）提前完成，三心愿 1/1、招募 22/80。
  - **7003（图 605–607）**：2205 领 20 档→`granted=[{'id':7003,'n':100}]`、items[7003] 150→250、coins[15] 1000013746 不变；背包 178 使用 86 个→items 164、coins[15]→1000013832、顶栏同步 → **7003 道具入包、使用后转帝国币**。
  - **373 跨赛季（图 608–615）**：0/25、0/50、0/40；曹操 2000018+吕布 2000037；注入 24→第 1 抽 25/25→第 2 抽 `pulls=[[(19018,1)]]`、`wishGuaranteed=[1]`、finishWishReward=2000018；`wishSeason={10087, obtained:[2000018], everObtained:[2000018]}`；`wish_season.json`→10088 重启重登 → 373 0/25、0/50、0/40、两槽空；再选曹操→`WISH_SEASON_HERO_USED`（2200 46B，客户端 `protoId: 2199 errorCode: 1`）；改选屋大维 2000034 成功、`wishSeason={10088, obtained:[], everObtained:[2000018]}`；539 状态保留（activeRewarded [20]/三槽完成/total 22/7003 164/coins[15] 1000013832）；恢复 10087+干净档。
  - **330 技能心愿（图 616–628）**：0/60、心愿实现次数 0/2、档位 40/80/120、0/120；9 技能候选；选沉默誓言 2020012；注入 59→60/60「下抽必得」→第 2 抽 `pulls=[[(20012,1)]]`、`wishGuaranteed=[1]`、intoCount=1、1/2；2199 选波澜攻势 2020079→`action='reopen'`、beforeGua=0、intoCount=1、0/60；再注入 59→第 3 抽普通 20012、第 4 抽保底 `pulls=[[(20079,1)]]`、intoCount=2、2/2、4/120；2/2 后无「下抽必得」；点已实现卡片客户端 `Menu_ChooseWishHero.lua:1151 selectWishPoolCfg nil` 空选愿页未发 2199；注入 intoCount=2/rewardId=0 显示「心愿已实现」无许愿入口 → `WISH_CONVERT_MAX` 仍仅单测。
- **概率曲线/未用字段（负结果，⚠️ 自建）**：1004 26 池 `guaCntFluctuation` 全缺省/0；65535 `WishRecruitControlConfig` 81 行非 0 仅 14 行（IDs 10004+，不含 319..549）；65535 `WishSelectPoolConfig` 72 行 `rareId` {3:38,2:1474,1:318}、`needRedDot` 全=1、我方仅用 wishPoolId {10,11,86,89,90,91,92}；mem23 扫描仅元数据（guaCntFluctuation 1、rareId 1、needRedDot 0），无 Lua 读取 → 概率提升曲线仍不可还原；`resWishVersion(39)` 未发。
- **边界（如实）**：官方对照 ⚠️（赛季协议未取得/配置模拟、概率曲线自建、resWishVersion 未发、rareId/needRedDot/guaCntFluctuation 未用）；`WISH_CONVERT_MAX`、`WISH_SEASON_LIMIT` 兜底、2500285 228 档、高级招募(928)心愿池抽卡、其余 22 池仅配置/单测；实机覆盖 376/539/373/330；beforeGua 注入态已恢复；330 客户端卡片点击 Lua 边界；重启金币沙盒补足（999999999）。
- **证据/文档**：`analysis/r146_wish_remaining_evidence.md`、`analysis/r146_wish_remaining_live_log.txt`、`_save_before_r146_wish.json`、`_save_after_r146_wish_live.json`、`_save_after_r146_season_10088.json`、图 598–628；清单 D10/本 §CS Round 146、README §117、update-record §142。
- **下一批**：D15/D16 天赋装备（先勘查 HeroTalentConfData/HeroTalentTraitConfData 可读性与入口，AOEPBIN 部分保持 ⚠️）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如版本确无入口则保持单测+⚠️）→ D17 剩余；心愿后续：其余 22 池抽查、高级招募路径、官方概率提升曲线。
"""


def main() -> None:
    # 1) README
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    assert "## 117. Round 146" not in s
    old = "- **边界（官方对照 ⚠️）**：概率提升曲线未找到（候选等概率自建）；intoCount/isFinishWish/addTimeSec/finishWishReward 语义自建；赛季池跨赛季清空/每赛季 2 英雄/每英雄 1 次未实现；保底强制路径、330 intoLimit=2 重开、539 三槽、2500285 228 档仅单测/配置；实机仅 376；resWishVersion 未发；rareId/needRedDot/guaCntFluctuation 未用；wishPoolRewardIdSet 客户端不读；7003 是道具入包（未自动转货币）；Popup 仅处理槽 1/2；1379 到达时序导致首次进页仍旧池（重进刷新）。"
    assert old in s, "README R144 boundary line not found"
    new = old + "（**R146 更新**：保底强制/330 intoLimit=2/539 三槽已实机 ✅；赛季池跨赛季清空/每赛季 2 英雄/每英雄 1 次已实现并实机；7003 已核对为道具→178 使用转帝国币；概率曲线仍自建、resWishVersion 仍未发、2500285 228 档与高级招募心愿池仍仅配置/单测；详见 §117）"
    s = s.replace(old, new, 1)
    s = s.rstrip("\n") + "\n" + README_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("README updated, R117 at", s.split("\n").index("## 117. Round 146（2026-12-29）：D10 心愿剩余——保底强制/539 三槽/330 intoLimit=2 实机 + 赛季跨赛季规则（实现+实机）+ 7003 道具→货币核对（177 项测试）") + 1)

    # 2) plan
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    assert "## 142. Round 146" not in s
    old = "- 边界（官方对照 ⚠️）：概率提升曲线未找到→候选等概率自建；intoCount/isFinishWish/addTimeSec/finishWishReward 语义/时机自建；赛季池跨赛季清空/每赛季 2 英雄/每英雄 1 次未实现；保底强制、330 intoLimit=2 重开、539 三槽、2500285 228 档仅单测/配置；实机仅 376；resWishVersion 未发；rareId/needRedDot/guaCntFluctuation 未用；wishPoolRewardIdSet 客户端不读；7003 是道具入包；Popup 仅槽 1/2。"
    assert old in s, "plan R144 boundary line not found"
    new = old + "（**R146 更新**：保底强制/330/539 已实机；跨赛季已实现并实机；7003 已核对；概率曲线仍自建、resWishVersion 仍未发；见 §142）"
    s = s.replace(old, new, 1)
    s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("plan updated")

    # 3) checklist
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。"), L[4][:40]
    L[4] = HEADER
    s = "\n".join(L)

    # D10 row
    d10 = [l for l in L if l.startswith("| D10 |")][0]
    cells = d10.split(" | ")
    assert len(cells) == 5, len(cells)
    old_status = "**心愿（R144 实机 ✅ / 官方对照 ⚠️）："
    assert old_status in cells[2], "D10 status anchor missing"
    cells[2] = cells[2].replace(
        old_status,
        "**心愿（R144 实机 ✅；**R146**：保底强制/539 三槽/330 intoLimit=2 重开实机 ✅、赛季跨赛季规则实现+实机、7003 道具→使用转帝国币核对；概率曲线仍自建、官方对照 ⚠️）：",
        1,
    )
    assert cells[3].endswith("`analysis/e4b_auto_decompose_evidence.md`"), cells[3][-80:]
    cells[3] += " ｜ **R146 心愿剩余（实机）**：保底强制（539 50/50、373 25/25、330 60/60）、539 三槽 22 抽三心愿完成、7003 道具→178 使用转帝国币、373 跨赛季清空/everObtained 拒绝/再选屋大维、330 intoLimit=2 两轮保底+reopen；详见 §CS Round 146。"
    old_ev = "客户端 Popup 仅处理槽 1/2。"
    assert cells[4].count(old_ev) == 1
    cells[4] = cells[4].replace(
        old_ev,
        "客户端 Popup 仅处理槽 1/2。（R146 更新：保底强制/330/539 已实机；跨赛季规则已实现并实机；7003 已核对为道具→178 使用转帝国币；概率曲线仍自建；2500285 228 档、高级招募心愿池、resWishVersion 仍未实机/未发；见 §CS Round 146）R146 证据：`analysis/r146_wish_remaining_evidence.md`、`r146_wish_remaining_live_log.txt`、图 598–628。",
        1,
    )
    new_d10 = " | ".join(cells)
    assert d10 in s
    s = s.replace(d10, new_d10, 1)

    old = "- **边界（官方对照 ⚠️）**：① 官方“概率逐步提升”曲线未找到→候选等概率（自建）；② intoCount/isFinishWish/addTimeSec/finishWishReward 写入时机自建；③ 赛季池（351/361/367/373/385）跨赛季清空积分/每赛季 2 英雄/每英雄 1 次未实现；④ 保底强制路径（单测 beforeGua=158 第 3 抽强制）、330 intoLimit=2 重开、539 三槽、2500285 228 档仅单测/配置；⑤ 实机仅 376（其余 25 池配置+单测）；⑥ resWishVersion 未发；rareId/needRedDot/guaCntFluctuation 未用（rareId 实测非固有稀有度）；⑦ wishPoolRewardIdSet 客户端不读（按官方 552 样本语义）；⑧ 7003 为道具入包（未自动转货币）；⑨ 客户端 Popup 仅处理槽 1/2；⑩ 1379 热更在登录后到达：首次进招募页可能仍旧池列表，退出重进（再次 1287）后显示 26 心愿池（实机观察）。"
    assert old in s, "checklist R144 boundary line not found"
    new = old + "（**R146 更新**：保底强制/330 intoLimit=2/539 三槽已实机 ✅；③ 跨赛季已实现并实机（官方对照 ⚠️）；7003 已核对为道具→178 使用转帝国币；2500285 228 档、高级招募心愿池、resWishVersion 仍未实机/未发；概率曲线仍自建；详见 §CS Round 146）"
    s = s.replace(old, new, 1)
    assert "## CS. Round 146（2026-12-29）" not in s
    s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("checklist updated")


if __name__ == "__main__":
    main()
