# -*- coding: utf-8 -*-
"""Round 157 文档更新：D10 奖池推荐海报——定位视频海报，补推 heroCompose_57.mp4 + 重建 MainResIndexCache → 视频播放实机成功。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 157（2026-12-29）**：**D10 奖池推荐海报视频修复——`PopupBox_LotteryPoster` 为视频海报，补推 `heroCompose_57.mp4` + 重建 `MainResIndexCache` → 实机视频播放成功**——"
    "点海报中央播放键 → `Menu_HeroLotteryVideo` 请求 `heroCompose_57.mp4`（logcat：`video GetFullUrl can't find , heroCompose_57.mp4`）；设备 `res/main/video/` 缺该视频 → 海报深色占位。"
    "从本地 `analysis/puffer/dynamic/puffer0/video/heroCompose_57.mp4`（2,712,105B）补推到设备 `res/main/video/`（chown u0_a51/chmod 644），备份并删除设备 `MainResIndexCache.txt` 后**冷启动**（索引重建 2,453,342B，含 heroCompose_57）→ 再点播放：**白发角色 CG 视频正常播放**（r2453，底部“点击屏幕继续”），结束后回海报轮播（r2454）。"
    "边界：设备侧资源修复（不在仓库镜像；换设备需重做）；`heroLottery_new_low.mp4`（招募页背景 low）本地无仍缺；第 2/3 页视频未逐一核对；复刻日历卡片本体仍不可点（无选池/抽卡入口）。存档未改（干净）。测试保持 **194 OK**。"
    "**下一批：D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 第 2/3 页海报视频核对 → D13 入口线索 → D17 实机入口 → D16 仅线索明确时。**"
)

README_SEC = """
## 128. Round 157（2026-12-29）：D10 奖池推荐海报——定位为视频海报，补推 `heroCompose_57.mp4` + 重建 `MainResIndexCache` → 实机视频播放成功（194 项测试保持）

- **目标**：续 R155 遗留——定位 `PopupBox_LotteryPoster` 深色模糊原因。
- **根因**：`PopupBox_LotteryPoster` 是**视频海报**（每页 `pan_lotterypostercell*` 含 `btn_n__bofang_001` 播放键）；点中央播放键 → 客户端开 `Menu_HeroLotteryVideo` 并请求 **`heroCompose_57.mp4`**（及 `_low.mp4`；并依次尝试 `story_16001/…`、`story_15001/…`、`story_10002/…` 等子目录）。设备 `res/main/video/` 无该视频 → 多行 `video GetFullUrl can't find , heroCompose_57.mp4`；海报页只能显示深色占位（无资源报错栈，故此前未捕获）。
- **修复（仅设备 IFS；同 R148 资源补推模式，不改仓库 APK/Puffer 源）**：
  1. 从本地 `analysis/puffer/dynamic/puffer0/video/heroCompose_57.mp4`（2,712,105B；本地 puffer0/video 共 110 个 heroCompose 视频）`adb push` → 设备 `.../doc/ifs/res/main/video/heroCompose_57.mp4`，`chown u0_a51:u0_a51`、`chmod 644`。
  2. 设备 `res/MainResIndexCache.txt` 不含新文件 → `adb pull` 备份 `analysis/_r157_MainResIndexCache.bak`，删除设备 `MainResIndexCache.txt` → **冷启动**（17:35:59 登录）→ 索引重建（17:37:13：2,453,342B，`grep -c heroCompose_57 = 1`）。
- **实机（图 711–714）**：
  - 修复前（17:34:31–17:35:24）：招募页背景 `heroLottery_new_low.mp4` 仍缺；点奖池推荐 → 海报深色（r2448）；点播放 → `Open stack UI Menu_HeroLotteryVideo` + `video GetFullUrl can't find , heroCompose_57.mp4`（`_low`、各 story_* 子目录）。
  - 冷启动后（17:38:05 招募页背景视频 HEVC 解码正常；17:38:27 复刻日历→奖池推荐→点播放）：**视频播放成功**（r2453：白发角色 CG 过场 + “点击屏幕继续”）；点击继续/播放结束回海报轮播（r2454）。
  - 关闭顺序：`Menu_HeroSkillDetail`（误触）→ `PopupBox_LotteryPoster`（17:39:23）→ `PopupBox_ReplicaCalendar`（17:39:25）→ `Menu_HeroLotteryMain_UGUI`（17:39:28）→ 主城（r2456）。
- **边界 ⚠️**：设备侧资源修复不在仓库镜像内（视频/缓存设备侧；换设备/重置模拟器需重做补推+删索引+冷启动）；`heroLottery_new_low.mp4`（招募页背景 low）本地 puffer 未见仍缺；第 2/3 页视频未逐一核对（方法同：抓缺失名→从 puffer0/video 补推）；`heroCompose_57` 具体归属英雄未核对（来自本地官方 puffer 资源）；复刻日历卡片本体仍不可点（R155：无选池/抽卡入口）。
- **存档**：未改，保持干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063/200060 Lv1 阶1；wish_season=10087）；客户端回主城（r2456）；测试保持 **194 OK**（无代码改动）。
- **证据/文档**：`analysis/r157_lottery_poster_video_evidence.md`、`r157_lottery_poster_live_log.txt`（4 行）、`r157_lottery_poster_live_logcat.txt`（4 行；缺失/播放关键行以当时工具输出为准）、`_r157_MainResIndexCache.bak`（仅本地）、图 711–714；清单 复刻日历/§CS Round 157、README §128、update-record §153。
- **下一批**：D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 第 2/3 页海报视频核对、复刻选池线索 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。
"""

PLAN_SEC = """
## 153. Round 157（2026-12-29）：D10 奖池推荐海报视频修复（补推 heroCompose_57.mp4 + 重建 MainResIndexCache；194 项测试保持）

- 根因：PopupBox_LotteryPoster 为视频海报；点播放 → Menu_HeroLotteryVideo 请求 heroCompose_57.mp4；设备 res/main/video 缺 → `video GetFullUrl can't find`，海报深色占位。
- 修复（设备 IFS）：push 本地 puffer0/video/heroCompose_57.mp4（2,712,105B）→ 设备 res/main/video/（chown u0_a51/chmod 644）；备份并删设备 MainResIndexCache.txt → 冷启动重建（2,453,342B 含 heroCompose_57）。
- 实机：修复前 r2448 深色海报 + 缺失日志；冷启动后 17:38:27 复刻日历→奖池推荐→点播放 → **视频播放成功**（r2453 白发角色 CG + 点击屏幕继续）→ 回海报（r2454）→ 主城（r2456）。
- 边界：设备侧修复不入镜像；heroLottery_new_low.mp4 仍缺；第 2/3 页视频未逐一核对；复刻日历卡片仍不可点（无选池/抽卡）。
- 存档未改（干净）；测试 194 OK；证据 `analysis/r157_lottery_poster_video_evidence.md`、`r157_lottery_poster_live_log*.txt`、图 711–714；文档 清单 复刻日历/§CS Round 157、README §128、本 §153。
- 下一批：D15 第二装配槽判定源/839/觉醒 → D10 第 2/3 页海报视频 → D13 入口线索 → D17 实机入口 → D16 仅线索明确时。
"""

CHECKLIST_SEC = """
## CS. Round 157（2026-12-29）：D10 奖池推荐海报视频修复——补推 `heroCompose_57.mp4` + 重建 `MainResIndexCache` → 实机视频播放成功（194 项测试保持）

- **目标**：定位 R155 遗留 `PopupBox_LotteryPoster` 深色模糊原因。
- **根因**：海报为**视频海报**（`pan_lotterypostercell*` 含 `btn_n__bofang_001` 播放键）；点播放 → `Menu_HeroLotteryVideo` 请求 `heroCompose_57.mp4`（logcat `video GetFullUrl can't find , heroCompose_57.mp4`；并试 `_low` 与 story_16001/15001/10002/… 子目录）；设备 `res/main/video/` 缺该视频 → 深色占位。
- **修复（设备 IFS，同 R148 补推模式）**：push 本地 `analysis/puffer/dynamic/puffer0/video/heroCompose_57.mp4`（2,712,105B；puffer0/video 共 110 个 heroCompose）→ 设备 `res/main/video/`（chown u0_a51/chmod 644）；备份 `analysis/_r157_MainResIndexCache.bak` 后删除设备 `MainResIndexCache.txt` → **冷启动**（17:35:59 登录；17:37:13 索引重建 2,453,342B、含 heroCompose_57）。
- **实机（图 711–714）**：修复前 17:34:31–17:35:24 海报深色（r2448）+ 点击播放 `Menu_HeroLotteryVideo` 缺失日志；冷启动后 17:38:27 复刻日历→奖池推荐→点播放 → **视频播放成功**（r2453：白发角色 CG + “点击屏幕继续”）；播放结束回海报（r2454）；关闭顺序 LotteryPoster→ReplicaCalendar→HeroLotteryMain（17:39:23/25/28）→ 主城（r2456）。
- **边界 ⚠️**：设备侧修复不在仓库镜像（换设备需重做）；`heroLottery_new_low.mp4`（招募页背景 low）本地无仍缺；第 2/3 页视频未逐一核对；`heroCompose_57` 归属英雄未核对；复刻日历卡片本体仍不可点（无选池/抽卡入口）。
- **存档/测试**：存档未改（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；wish_season=10087）；无代码改动，测试保持 **194 OK**。
- **证据/文档**：`analysis/r157_lottery_poster_video_evidence.md`、`r157_lottery_poster_live_log.txt`（4 行）、`r157_lottery_poster_live_logcat.txt`（4 行）、图 711–714；清单 复刻日历/本 §CS Round 157、README §128、update-record §153。
- **下一批**：D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 第 2/3 页海报视频核对 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 128. Round 157" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 153. Round 157" not in s:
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
    cells[2] = cells[2].rstrip("）") + "；R157：奖池推荐为视频海报，补推 heroCompose_57.mp4+重建索引后视频播放成功）"
    cells[3] = cells[3].rstrip() + "；R157：PopupBox_LotteryPoster 为视频海报（点播放→Menu_HeroLotteryVideo 请求 heroCompose_57.mp4）；补推 puffer0/video/heroCompose_57.mp4 到设备 res/main/video + 删 MainResIndexCache 冷启动 → 视频播放成功（r2453）"
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 157（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
