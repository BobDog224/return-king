# -*- coding: utf-8 -*-
"""Round 158 文档更新：D10 奖池推荐海报第 2/3 页视频补齐（story_05/heroCompose_59/60）并实机验证三页均可播。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 158（2026-12-29）**：**D10 奖池推荐海报第 2/3 页视频补齐——补推 `story_05/heroCompose_59/60.mp4` + 重建 `MainResIndexCache` → 三页视频均可实机播放**——"
    "第 2 页（“运昌隆!”，播放键 ≈(1245,594)）请求 `story_05/heroCompose_59.mp4`；第 3 页（“欢迎来到重返帝国测试服！”，播放键 ≈(1108,562)）请求 `story_05/heroCompose_60.mp4`；设备缺 `res/main/video/story_05/` → 海报页无视频。"
    "从本地 `analysis/puffer/dynamic/puffer0/video/story_05/` 补推 3 个视频（58/59/60，共 9,276,701B）到设备 `res/main/video/story_05/`（chown u0_a51/chmod 644），删设备 `MainResIndexCache.txt` 后**冷启动**（索引重建 2,453,471B，含 3 条 story_05/heroCompose）→ "
    "第 2 页 17:44:29 点播放：`Menu_HeroLotteryVideo` 视频播放成功（r2463：男角色 CG +“点击屏幕继续”），仅 `_low.mp4` 缺失；第 3 页 17:47:32 点播放：视频播放成功（r2470：角色举剑 CG +“点击屏幕继续”），仅 `_low.mp4` 缺失；第 3 页继续 → 秦良玉英雄详情 `Menu_HeroListN`（r2471a），第 2 页继续亦打开 `Menu_HeroListN`（r2466a 见廉颇）。"
    "边界：设备侧资源修复（不在仓库镜像；换设备需重做：push `res/main/video/story_05/` + R157 的 `heroCompose_57.mp4` → 删 `MainResIndexCache.txt` → 冷启动）；`_low.mp4` 版本本地无仍缺（高码率正常播放）；`heroLottery_new_low.mp4`（招募页背景 low）仍缺；复刻日历卡片本体仍不可点（无选池/抽卡入口）。存档未改（干净）。无代码改动，测试保持 **194 OK**。"
    "**下一批：D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 复刻选池线索 → D13 入口线索 → D17 实机入口 → D16 仅线索明确时。**"
)

README_SEC = """
## 129. Round 158（2026-12-29）：D10 奖池推荐海报第 2/3 页视频补齐——补推 `story_05/heroCompose_59/60.mp4` + 重建 `MainResIndexCache` → 三页视频均可播（194 项测试保持）

- **目标**：续 R157——海报第 1 页 `heroCompose_57.mp4` 已可播；补齐第 2/3 页并验证全部可播。
- **第 2 页**（右箭头 (1798,545) 切页；第 2 个页码点高亮；标题“运昌隆!”）：**播放键 ≈(1245,594)**（page1 为 (1157,758)）；点击 → `Menu_HeroLotteryVideo` 请求 **`story_05/heroCompose_59.mp4`**（logcat：`video GetFullUrl can't find , story_05/heroCompose_59.mp4` 等；17:41:38）。本地 `puffer0/video/story_05/heroCompose_59.mp4`（3,493,578B）存在。
- **第 3 页**（再切；第 3 个页码点高亮；标题“欢迎来到重返帝国测试服！祝各位领主武运昌隆”）：**播放键 ≈(1108,562)**；点击 → 请求 **`story_05/heroCompose_60.mp4`**（17:42:12）。本地 `story_05/heroCompose_60.mp4`（2,419,329B）存在。
- **修复（仅设备 IFS；同 R148/R157 补推模式）**：
  1. 本地 `puffer0/video/story_05/` 3 个视频（`heroCompose_58.mp4` 3,363,794B、`59` 3,493,578B、`60` 2,419,329B，共 9,276,701B）`adb push` → 设备 `.../doc/ifs/res/main/video/story_05/`，`chown -R u0_a51:u0_a51`、`chmod -R a+rX`。
  2. 删除设备 `MainResIndexCache.txt` → **冷启动**（17:42:37 起）→ 17:43:52 核对索引重建 **2,453,471B**、`grep -c 'story_05/heroCompose' = 3`。
- **实机（图 715–719）**：
  - 第 2 页：17:44:29 点播放 → `Open stack UI Menu_HeroLotteryVideo`；缺失日志**仅 `story_05/heroCompose_59_low.mp4`** → **视频播放成功**（r2463：男角色 CG +“点击屏幕继续”）；点继续 (960,540) 后 17:44:44 `Open stack UI Menu_HeroListN`（英雄详情，后见廉颇 r2466a）。
  - 第 3 页：17:47:27 切页（r2469）→ 17:47:32 点播放 → `Open stack UI Menu_HeroLotteryVideo`；缺失日志**仅 `story_05/heroCompose_60_low.mp4`（×3）**、**无 `story_05/heroCompose_60.mp4` 缺失** → **视频播放成功**（r2470：角色举剑 CG +“点击屏幕继续”）；17:47:44 点继续 → `Open stack UI Menu_HeroListN` 显示 **秦良玉**英雄详情（r2471a）。
  - 关闭：`Menu_HeroListN`（17:47:55）→ `PopupBox_LotteryPoster`（17:47:58）→ `PopupBox_ReplicaCalendar`（17:48:01）→ `Menu_HeroLotteryMain_UGUI`（17:48:05）→ 干净主城（r2471）。
- **边界 ⚠️**：设备侧资源修复不在仓库镜像内（换设备/重置模拟器需重做：push `story_05/` + R157 的 `heroCompose_57.mp4` → 删 `MainResIndexCache.txt` → 冷启动）；`_low.mp4` 低码率版本地 puffer 无仍缺（高码率正常播放）；`heroCompose_58.mp4` 已推但本轮未触发；`heroLottery_new_low.mp4` 仍缺；复刻日历卡片本体仍不可点（R155：无选池/抽卡入口）。
- **存档/测试**：存档未改（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063/200060 Lv1 阶1；wish_season=10087）；无代码改动，测试保持 **194 OK**。
- **证据/文档**：`analysis/r158_poster_pages_evidence.md`、`r158_poster_pages_live_log.txt`（51 行）、`r158_poster_pages_live_logcat.txt`（4 行；缺失/播放关键行以当时工具输出为准，见证据 §2）、图 715–719；清单 复刻日历/§CS Round 158、README §129、update-record §154。
- **下一批**：D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 复刻选池线索 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。
"""

PLAN_SEC = """
## 154. Round 158（2026-12-29）：D10 奖池推荐海报第 2/3 页视频补齐（story_05/heroCompose_59/60 + 重建索引；194 项测试保持）

- 定位：第 2 页（“运昌隆!”，播放键 ≈(1245,594)）请求 `story_05/heroCompose_59.mp4`；第 3 页（“欢迎来到重返帝国测试服！”，播放键 ≈(1108,562)）请求 `story_05/heroCompose_60.mp4`；设备缺 `res/main/video/story_05/`。
- 修复（设备 IFS）：push 本地 `puffer0/video/story_05/`（58/59/60，共 9,276,701B）→ 设备 `res/main/video/story_05/`（chown u0_a51/chmod 644）；删 `MainResIndexCache.txt` → 冷启动（17:42:37 起）→ 索引 2,453,471B、含 3 条 story_05/heroCompose。
- 实机：第 2 页 17:44:29 点播放 → `Menu_HeroLotteryVideo` 视频播放成功（r2463，仅 `_low` 缺）；第 3 页 17:47:32 点播放 → 视频播放成功（r2470，仅 `_low` 缺×3）→ 17:47:44 继续 → 秦良玉英雄详情 `Menu_HeroListN`（r2471a）→ 17:47:55–17:48:05 逐层退栈 → 干净主城（r2471）。
- 边界：设备侧修复不入镜像；`_low.mp4` 本地无仍缺（高码率可播）；`heroCompose_58` 已推未触发；`heroLottery_new_low.mp4` 仍缺；复刻日历卡片仍不可点（无选池/抽卡）。
- 存档未改（干净）；测试 194 OK；证据 `analysis/r158_poster_pages_evidence.md`、`r158_poster_pages_live_log*.txt`、图 715–719；文档 清单 复刻日历/§CS Round 158、README §129、本 §154。
- 下一批：D15 第二装配槽判定源/839/觉醒 → D10 复刻选池线索 → D13 入口线索 → D17 实机入口 → D16 仅线索明确时。
"""

CHECKLIST_SEC = """
## CS. Round 158（2026-12-29）：D10 奖池推荐海报第 2/3 页视频补齐——补推 `story_05/heroCompose_59/60.mp4` + 重建 `MainResIndexCache` → 三页视频均可播（194 项测试保持）

- **目标**：续 R157——第 1 页 `heroCompose_57.mp4` 已可播；补齐第 2/3 页并验证全部可播。
- **第 2 页**：右箭头 (1798,545) 切页（第 2 点高亮、标题“运昌隆!”）；播放键 ≈(1245,594)（page1 为 (1157,758)）→ `Menu_HeroLotteryVideo` 请求 **`story_05/heroCompose_59.mp4`**（logcat `video GetFullUrl can't find , story_05/heroCompose_59.mp4` 等；17:41:38）；本地 `puffer0/video/story_05/heroCompose_59.mp4` 3,493,578B。
- **第 3 页**：再切（第 3 点高亮、标题“欢迎来到重返帝国测试服！祝各位领主武运昌隆”）；播放键 ≈(1108,562) → 请求 **`story_05/heroCompose_60.mp4`**（17:42:12）；本地 `heroCompose_60.mp4` 2,419,329B。
- **修复（设备 IFS，同 R148/R157 补推模式）**：push 本地 `puffer0/video/story_05/` 3 个视频（58/59/60，共 9,276,701B）→ 设备 `res/main/video/story_05/`（chown -R u0_a51、chmod -R a+rX）；删设备 `MainResIndexCache.txt` → **冷启动**（17:42:37 起；17:43:52 索引重建 2,453,471B，`grep -c story_05/heroCompose = 3`）。
- **实机（图 715–719）**：第 2 页 17:44:29 点播放 → `Menu_HeroLotteryVideo`；仅 `story_05/heroCompose_59_low.mp4` 缺失 → **视频播放成功**（r2463：男角色 CG +“点击屏幕继续”）；继续 → `Menu_HeroListN`（17:44:44；后见廉颇 r2466a）。第 3 页 17:47:27 切页（r2469）→ 17:47:32 点播放 → 仅 `story_05/heroCompose_60_low.mp4` 缺失（×3）、无 `heroCompose_60.mp4` 缺失 → **视频播放成功**（r2470：角色举剑 CG +“点击屏幕继续”）；17:47:44 继续 → `Menu_HeroListN` 秦良玉详情（r2471a）。关闭顺序 HeroListN→LotteryPoster→ReplicaCalendar→HeroLotteryMain（17:47:55/58、17:48:01/05）→ 干净主城（r2471）。
- **边界 ⚠️**：设备侧修复不在仓库镜像（换设备需重做：push `story_05/` + R157 `heroCompose_57.mp4` → 删索引 → 冷启动）；`_low.mp4` 本地无仍缺（高码率正常播放）；`heroCompose_58.mp4` 已推未触发；`heroLottery_new_low.mp4` 仍缺；复刻日历卡片本体仍不可点（无选池/抽卡入口）。
- **存档/测试**：存档未改（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063/200060 Lv1 阶1；wish_season=10087）；无代码改动，测试保持 **194 OK**。
- **证据/文档**：`analysis/r158_poster_pages_evidence.md`、`r158_poster_pages_live_log.txt`（51 行）、`r158_poster_pages_live_logcat.txt`（4 行）、图 715–719；清单 复刻日历/本 §CS Round 158、README §129、update-record §154。
- **下一批**：D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 复刻选池线索 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 129. Round 158" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 154. Round 158" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    j = next(k for k, l in enumerate(L) if l.startswith("| 复刻日历 |"))
    cells = L[j].split(" | ")
    assert len(cells) in (4, 5), (len(cells), L[j][:80])
    cells[2] = cells[2].rstrip("）") + "；R158：第2/3页视频 story_05/heroCompose_59/60 补推+重建索引后均可实机播放）"
    cells[3] = cells[3].rstrip() + "；R158：第2页（运昌隆!，播放键 (1245,594)）请求 story_05/heroCompose_59.mp4、第3页（欢迎来到重返帝国测试服!，播放键 (1108,562)）请求 story_05/heroCompose_60.mp4；补推 puffer0/video/story_05（58/59/60）+删 MainResIndexCache 冷启动 → 两页视频均播放成功（r2463/r2470），第3页继续→秦良玉英雄详情（r2471a）"
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 158（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
