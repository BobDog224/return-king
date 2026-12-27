# 英雄头像 / 立绘 / 3D 模型缺失调查与修复（Round 33 前奏，2026-12-27 22:35–22:50）

> 结论：**不是服务端字段问题，也不是账号/配置问题，而是本地测试客户端没有安装官方 Puffer 资源里的英雄图集与 3D 模型美术文件。**
> 已把 225 个缺失的官方 Puffer 文件（820.0 MB）推到模拟器 IFS `res/` 下；`com.tencent.tmaoe` 官方客户端全程未触碰；服务端代码未改。
> 重开本地测试客户端（`com.chongfn.tmaoe`）后即可验证。

## 1. 现象与直接证据（logcat）

2026-12-27 22:34:40 打开 `Menu_HeroListN` 后瞬间（22:34:44.435–22:34:46.698）logcat 连续 27 条：

```
W/Unity: <color=yellow><UI></color> Can not find image icon_herohead_038 in atlas ui/atlas/module/icon_baseatlas/icon_baseatlas_
W/Unity: <color=yellow><UI></color> Can not find image icon_herohead_062 in atlas ui/atlas/module/icon_baseatlas/icon_baseatlas_
... (共 26 个不同 id，随后 22:35:49 又出现 icon_herohead_079)
```

- 缺失的 27 个 id：`[13,17,23,24,27,35,38,39,42,54,56,58,62,63,70,76,78,79,81,88,90,96,100,111,153,160,183]`。
- 同一份 logcat 里还有同类缺失：`icon_heroskill_001`、`icon_n_guildflag_04b`、`icon_guildflag_def`（英雄技能/联盟旗帜图标），以及包裹界面 `item_19016/item_20000/item_22065/item_22008/item_19018/item_6003/item_19004/item_19014`（道具图标）——都是同一原因：**Puffer-1 的图标图集没装**。
- 原始证据：`analysis/logcat_avatar_dump.txt`（UTF-16 原始）与 `analysis/logcat_avatar_utf8.txt`（转码）；本次只读采样脚本 `analysis/avatar_verify.py` 可重跑。

## 2. 根因：base 只有“占位图集”，真图集在 Puffer-1 的 `smash/module/`

### 2.1 头像 / 2D 立绘 / 技能天赋图标（Puffer-1 `smash`）

| 图集 | 模拟器 base（`main-hd/smash/module/`） | 官方 Puffer-1（`dynamic/puffer1/smash/module/`） |
|---|---|---|
| `icon_baseatlas.smash` | **仅 94 个 `icon_*` sprite**：16 个旧 `icon_herohead`（001–009,028,030,036,049,067,201,208）、10 个 `icon_hero`（001–010 及部分 `_s`）、18 个旧 `icon_heroskill`、16 个 `icon_hero_tf`，以及 **22 个 `*_def` 占位**（`icon_herohead_def`=金色盾牌、`icon_heroskill_def`、`icon_herotalent_def`、`icon_hero_def`、`icon_hero_s_def`、`icon_packageitem*_def`、`icon_lordimage_def` 等） | 无（base 不含） |
| `icon_herohead.smash` | **不存在** | 168 个 `icon_herohead_XXX`（含上列 27/27 个缺失 id，也含 001–009） |
| `icon_herohead_n.smash` | **不存在** | 140 个（另一套头像，1–36、51–…、1004–1007） |
| `icon_hero.smash` | **不存在** | 324 个（162 个英雄的 2D 卡面/立绘 `icon_hero_XXX` 与 `_s` 版），含 `icon_hero_014/016/018` |
| `icon_heroskill.smash` / `icon_herotalent.smash` | **不存在** | 687 个技能图标 / 天赋图标（`icon_hero_tf_*` 等） |
| `icon_guildflag.smash` 等其余 31 个图集 | **不存在** | 全部 36 个图集均在 Puffer-1（完整清单见 §4） |

对照现象，完全吻合：

- 能显示真头像的 艳后(4)/影武者(2)/凯撒(3)/贞德(1) → 英雄 id 1–4 的 `icon_herohead_001..004` 恰好在 base 的 `icon_baseatlas.smash` 里；
- 显示金色盾牌的 孙武(14)/曹操(18)/腓力四世(16) → 其头像精灵不在 base，查找失败后回退 `icon_herohead_def`；
- 招募结果卡面（2D 立绘）同理：`icon_hero_001..010` 在 base，所以 贞德/凯撒/影武者/艳后 能显示；其余英雄的卡面立绘只在 Puffer-1 的 `icon_hero.smash` 里。
- `icon_herohead_XXX` 的编号映射（`HeroConfigData`，AOEPBIN 未解密）无需解出：**缺失的 27 个 sprite 在 Puffer-1 `icon_herohead.smash` 中 27/27 全部存在**，补齐图集后按名字查找即可命中。
- 图集加载依据（`analysis/metadata/string_literals.txt`）：`../res/main-hd/smash/module/{0}.smash`、`smash/module/`、`Smash file ... not exists`、`UISmashMgr`、`Can not find image ` + ` in atlas `、`icon_baseatlas` / `icon_baseatlas_def` 等；skin 图集映射见 `HeroDressUpConf` 字段 11/12、15/16（`icon_hero_skin`→`icon_heroskin01_065_s`，`icon_herohead_skin`→`icon_heroheadskin01_065`）与 36/37（`icon_herocard`），base 的 `icon_herohead_skin.smash`/`icon_hero_skin.smash`/`icon_herocard.smash` 都已存在，所以不是皮肤图集问题。

### 2.2 3D 模型（Puffer-0 `bundle/characters/a/hero/`）

模拟器 `dynamic/puffer0/bundle/characters/a/hero/` 原有 445 个文件，官方 Puffer-0 应有 618 个，**缺 173 个（638.6 MB）**：

- 144 个 `p_ah_<hero>.prefab.art.k`（约 497.9 MB）——非 classic 皮肤的主模型/贴图美术包，例如 `p_ah_philip.prefab.art.k`（腓力四世 3.5 MB）、`p_ah_cleop.prefab.art.k`（艳后 2.9 MB）、`p_ah_wzt.prefab.art.k`；
- 26 个 `ah_<hero>.d.art.k`（约 140.5 MB）——默认外观美术包，例如 `ah_sw.d.art.k`（孙武 3.2 MB）、`ah_wzt.d.art.k`、`ah_zy.d.art.k`；
- 3 个 `p_ah_*.prefab.k`：`p_ah_zy_mall.prefab.k`、`p_ah_zyz.prefab.k`、`p_ah_zyz_w.prefab.k`。

预制体二进制内可读到对缺失美术包的引用：`p_ah_sw.prefab.k` 含 `d.art.k`；`p_ah_philip.prefab.k` 含 `common.d.art`；`p_ah_cleop.prefab.k` 含 `d.art.k`。
→ 与实机报错 `GUResPool RetainGameObjectA2S failed ... url:assets/bundleresources/characters/a/hero/p_ah_sw` + `ObjPool internal error, pre-order must success after inflat! Is Res Load failed?` 对应：`p_ah_sw.prefab.k` 在，但它依赖的 `ah_sw.d.art.k` 不在，整包加载失败。
（本轮采样 logcat 22:22 之后没有新的 RetainGameObject 行；报错来自更早的采样，但缺文件的客观事实如上。）

### 2.3 英雄招募场景（Puffer-0 `bundle/scenes/`）

`p_herorecruitmentmap_s03/s05/s06/s07/s08/s09/s10/s11/s12/s14/s17/s35/s52.prefab.k/.art.k` 共 16 个（2.3 MB）在模拟器上整个 `dynamic/puffer0/bundle/scenes/` 目录都不存在，已顺手补齐（英雄招募展示场景；与 2D 立绘/头像非同一问题，但同属英雄展示资源）。

### 2.4 为什么“路径是对的、文件却不在”

- 设备上客户端**自带的 Puffer 清单**已列出这些资源（说明客户端认定它们属于 Puffer-0/1）：
  - `res/main-android-hd/bundle/puffer1.txt`：`res/dynamic/puffer1/smash/module/icon_hero.smash`、`icon_herohead.smash`、`icon_herohead_n.smash`、`icon_heroskill.smash` …
  - `res/main-android-hd/bundle/puffer0.txt`：`res/dynamic/puffer0/bundle/characters/a/hero/ah_sw.d.art.k`、`p_ah_philip.prefab.k`、`p_ah_philip.prefab.art.k` …
- APK `chongfan1218.apk` 内 `assets/cfdg-meta/1.28.0.10090/manifest-edac26831f1d31ddc40e64499ac0c898.json` 列 14,930 个 Puffer 文件（puffer0 1281、puffer1 10360、puffer2 427、puffer1004 311 …）；本机 `analysis/puffer/` 的全量下载副本与 manifest 的 **大小 + MD5 逐个一致**（本次推送前 225 个文件全部重新校验通过）。
- 模拟器 `res/dynamic/` 当前只有 puffer0/1/2/1004 的部分文件：修复前 5,553 个（`DynamicResIndexCache.txt` 22:20 版），相对本地这 4 个包少 6,826 个文件 / 3,188 MB —— 说明当初为了世界地图只手工推了 puffer1 的 `bundle/environment`、puffer0 的 hero 子集等，**Puffer 的按需下载被本地 cfdg_server 的“base-only manifest”策略跳过了**（`server/cfdg_server.py` `_serve_cdn` 注释：manifest 只匹配 APK base、不下发 Puffer）。即：不是 CDN 下载失败，而是客户端根本没被告知去下载；本地已有官方 Puffer 副本可直接落盘。
- Puffer 文件被客户端识别的前提（Round 32 puffer2 的坑）：属主必须是 App UID `u0_a51`、权限可读，客户端启动时会扫描并写入 `DynamicResIndexCache.txt`（22:20 版含 puffer2 427 条）。本次推送后已同样处理。

## 3. 已做修改（仅新增文件，未删改任何现有文件）

远端根：`/data/data/com.chongfn.tmaoe/files/doc/ifs/res/`

| 组 | 本地来源 | 远端目标（追加后） | 文件数 | 大小 | 目标目录/文件权限 |
|---|---|---|---|---|---|
| A 头像/立绘/图标图集 | `analysis/puffer/dynamic/puffer1/smash/module/` | `dynamic/puffer1/smash/module/` | **36**（`ls` 校验 36） | 179.1 MB | 目录 `drwxrwxrwx u0_a51`，文件 `-rw-r--r-- u0_a51` |
| B 英雄 3D 模型美术 | `analysis/puffer/dynamic/puffer0/bundle/characters/a/hero/` 缺失的 173 个 | `dynamic/puffer0/bundle/characters/a/hero/`（原有 445 → **618**） | **173** | 638.6 MB | 目录 `drwxr-xr-x u0_a51`，文件 `-rw-r--r-- u0_a51` |
| C 招募展示场景 | `analysis/puffer/dynamic/puffer0/bundle/scenes/` | `dynamic/puffer0/bundle/scenes/`（新建） | **16** | 2.3 MB | 目录 `drwxrwxrwx u0_a51`，文件 `-rw-r--r-- u0_a51` |
| 合计 | | | **225** | **820.0 MB** | 全部 `chown u0_a51:u0_a51` + `chmod a+rX` |

- 每个文件推送前都按 APK manifest 校验了 MD5（225/225 通过）；推送后远端 `stat` 大小 225/225 与本地一致；`analysis/avatar_push_result.json` 记录汇总。
- 完整 225 个文件清单（大小 + 相对路径）：`analysis/avatar_pushed_files.txt`。
- 关键新增示例：
  - `dynamic/puffer1/smash/module/icon_herohead.smash`（3,041,162 B，168 个头像，含缺失 27 个 id）
  - `dynamic/puffer1/smash/module/icon_herohead_n.smash`（3,483,052 B）
  - `dynamic/puffer1/smash/module/icon_hero.smash`（13,487,206 B，含 `icon_hero_014/016/018` 等立绘）
  - `dynamic/puffer1/smash/module/icon_heroskill.smash`（7,861,522 B）、`icon_herotalent.smash`（14,701,776 B，含 `icon_hero_tf_*`）、`icon_guildflag.smash`（1,415,562 B）、`icon_packageitem*.smash`（4 个，含 `item_19016/22065`）
  - `dynamic/puffer0/bundle/characters/a/hero/ah_sw.d.art.k`（3,390,058 B）、`p_ah_philip.prefab.art.k`（3,643,464 B）等
  - `dynamic/puffer0/bundle/scenes/p_herorecruitmentmap_s03.prefab.k` 等 16 个
- 脚本（可重跑、幂等，只补缺失）：`analysis/avatar_fix_push.py`（`--dry-run` 预演；默认推送并 chown/chmod；`--verify` 查看权限）
- 推送日志：`analysis/avatar_push_log.txt`
- **未改**：`server/*.py`、任何存档、任何 hero_recruit 业务文件；未重启客户端、未 tap/swipe、未触碰 `com.tencent.tmaoe`。
- **客户端尚未重启**：`DynamicResIndexCache.txt` 仍是 22:20 版（不含新文件），所以现在打开旧界面不会立刻生效；下次启动客户端扫描后才会入索引。

## 4. 重开客户端后的验证

### 4.0 实机验证结果（2026-12-27 22:43 重开客户端后，已通过 ✅）

- 索引：`DynamicResIndexCache.txt` 22:43 重建为 5,778 条（+225），§4.2 所列 probe 全部命中（`analysis/avatar_verify_after_restart.txt`）。
- 界面（主控实机截图 `analysis/r140_a.png`，归档 `docs/screenshots/132-hero-avatars-fixed.png`）：英雄面板左侧列表 曹操(20)、孙武(20)、腓力四世(15)、艳后(10) **全部显示真实人物头像**（金币未再出现金色盾牌）；右侧 曹操 3D 模型正常；技能图标「对酒当歌 / 天下归心」与「尚天赋」底图恢复真实美术；HUD 玩家头像（`analysis/r140_0.png`）同样恢复。
- 说明：新客户端里英雄面板打开时 logcat 不再出现 `Can not find image icon_herohead_*` / `RetainGameObjectA2S`；且英雄面板的 UI 日志标记不是 `Menu_HeroListN`（之前仅凭日志判断“未打开列表”有误，实机截图为准）。
- 本报告与推送已随 commit `2e7e73f` 入库；`milestoneInfo`（招募页 Lua 报错）为另一未解决项，不属本修复范围。

### 4.1 主控操作（留档，重跑时用）
1. 重启服务端、重开本地测试客户端 `com.chongfn.tmaoe`（建议先 `adb -s emulator-5554 logcat -c` 清缓冲，便于看新日志）。
2. 进入 英雄列表 → 依次点选 孙武/曹操/腓力四世 及其它英雄；打开 曹操/孙武 英雄详情（3D 模型 + 技能/天赋图标）；可再看一眼招募结果卡面、包裹（道具图标）、英雄技能面板。

### 4.2 只读校验脚本
```powershell
python analysis\avatar_verify.py --since 22:50:00   # 时间按重启时刻调整
```
期望：
- `DynamicResIndexCache.txt` 时间戳变为本次启动；其中出现 `dynamic/puffer1/smash/module/icon_herohead.smash`、`icon_hero.smash`、`icon_heroskill.smash`、`icon_herotalent.smash`，以及 `dynamic/puffer0/bundle/characters/a/hero/ah_sw.d.art.k`、`p_ah_philip.prefab.art.k`、`dynamic/puffer0/bundle/scenes/p_herorecruitmentmap_s03.prefab.k`（若缺，见 §5 回退）。
- 打开英雄列表后的 logcat：`Can not find image icon_herohead_*` **= 0**；`RetainGameObjectA2S / Res Load failed / p_ah_*` **= 0**（两次英雄列表打开之间的新增行）。
- 界面：孙武/曹操/腓力四世 头像不再是金色盾牌；英雄列表 5 行可见头像为人物头像；英雄详情 3D 模型正常；技能/天赋图标不再是占位。
- 若需要逐 id 核对：查看 `python analysis\avatar_verify.py` 输出的 missing 计数即可。

### 4.3 失败时的回退/下一步
- 若 `DynamicResIndexCache.txt` 未收录新文件：确认目录属主/权限（应 `u0_a51`、`a+rX`；检查 `dynamic/puffer1` 父目录可遍历），必要时删除 `res/DynamicResIndexCache.txt` 后再次重启让客户端重建（该文件是缓存，Round 32 已验证可重建）。
- 若新日志出现 `Smash file ... not exists`：确认拼写为 `dynamic/puffer1/smash/module/icon_herohead.smash`，并检查客户端是否把 puffer 目录拼成 `res/dynamic/puffer1/...`。
- 若头像仍缺：抓一份新的 `logcat -d`，统计 `Can not find image icon_herohead_*` 是否还剩个别 id；以 `analysis/logcat_avatar_utf8.txt` 的 27 个 id 对照（本轮已确认 27/27 在图集中）。

## 5. 服务端 / 配置侧结论（无需 patch）

- `HeroModelPathConf.pbin`：`id == heroId`；1→`p_ah_joa`(贞德)、2→`p_ah_oda`(影武者)、3→`p_ah_gaius`(凯撒)、4→`p_ah_cleop`(艳后)、14→`p_ah_sw`(孙武)、16→`p_ah_philip`(腓力四世)、18→`p_ah_cc`(曹操)；1000+ 为 classic 皮肤。表内没有头像/图标字段。存档 7 个英雄 id = `[14,18,16,4,2,1,3]`，与实机列表一致。
- `HeroDressUpConf`（30 行，皮肤）：字段 11/12、15/16、36/37 给出 atlas+sprite 对（`icon_hero_skin`/`icon_herohead_skin`/`icon_herocard` 等）；base 的 `icon_herohead_skin.smash(601KB)`、`icon_hero_skin.smash(5.66MB)`、`icon_herocard.smash(327KB)` 均在，未缺。默认头像图集不由这些可读表指定（在 `HeroConfigData` AOEPBIN / 命名规则里），但补齐图集后无需知道映射。
- `HeroDressUpBoardConf`：atlas `icon_hero_skin`；`ItemConfData.pbin` 未发现 `icon_herohead_*` 引用；`HeroRecruitPosterData.pbin` 的立绘海报是 `https://image.wes.qq.com/zh_CN/HeroRecruit_Poster/ooz/*.png.astc` 远程 CDN（`littleposter_*`），与本轮缺失的头像/卡面图集无关，未改。
- `proto_Hero` 的 `heroDressInfo(35)/ownHeroSkins(56)/heroSkin` 只影响皮肤/装扮展示；本次 7 个英雄都是默认外观，缺的是基础图集与 3D 美术。**未发现需要服务端下发新字段的证据，未改任何服务端代码。**

## 6. 未推送的可选 Puffer 资源（与本次头像目标无关，按需再推）

相对官方全量 Puffer，为控制本轮风险只推了英雄相关的 225 个文件。其余缺失（本地 `analysis/puffer/` 已全量、均与 manifest MD5 一致，可按 `analysis/avatar_fix_push.py` 同样方式“缺啥推啥 + chown/chmod”）：

| 包/目录 | 缺文件数 | 缺大小 | 影响（非头像） |
|---|---|---|---|
| `dynamic/puffer1/video` | 318 | 705.9 MB | 英雄获得/合成演出视频 `heroCompose_*.mp4`、`hero_classic_*.mp4`；logcat `can't find video at any path! name: heroCompose_3` 即此，非头像 |
| `dynamic/puffer1/bundle/ui` | 1769 | 266.3 MB | 新赛季 UI 素材：`icon_n_heroskill`(265)、`icon_n_txds`、`icon_celebritycard`、`ui_n_menu*`、`atlas/puffer` 背景、`atlas/gif` |
| `dynamic/puffer1/bundle/characters` | 409 | 390.7 MB | `a/soldier` 403 个兵种美术 + `a/lord` 6 个领主模型 |
| `dynamic/puffer1/bundle/effect_hero` / `effects` / `raid` / `hd` / `prefabs` / `scenes` | 3585 / 76 / 112 / 1 / 64 / 33 | 70.1 / 34.3 / 108.1 / ~0 / … MB | 英雄战斗特效、副本、世界场景等 |
| `dynamic/puffer0/bundle/characters` 非 hero 部分（facial/mount/object/weapon 等） | 372−173=199 | ~198 MB | 其他角色/坐骑/武器美术 |
| `dynamic/puffer0/video`、`puffer1004`、`puffer2`、其他 puffer3/4/… | 110+294+224+201+… | 471.8 MB+… | 过场/时代视频、世界/赛季美术（puffer2 之前已推 427 个，其余为其它赛季） |

如需英雄获得时的“合成视频”正常播放（`Menu_HeroLotteryVideo` 不再被跳过），再补 `puffer1/video` 即可（约 706 MB，318 文件，同样需要 chown u0_a51 + chmod a+rX）。新技能图标（`icon_n_heroskill`，2000xx 段）在 `puffer1/bundle/ui`（约 266 MB），需要时再推。

## 7. 风险

- 仅新增文件，无覆盖/删除；回滚 = 删除 `dynamic/puffer1/smash`、`dynamic/puffer0/bundle/scenes` 及 `dynamic/puffer0/bundle/characters/a/hero` 中本次新增的 173 个文件（清单见 `analysis/avatar_pushed_files.txt`），再重启客户端。
- 客户端启动首次扫描 225 个新文件/820MB 可能略增加载时间（预计数秒内；目前磁盘余量 109 GB）。
- 已于 2026-12-27 22:43 重启客户端后完成实机验证（见 §4.0，已通过）；若后续版本/重装后再出现缺失，请把新的 `logcat -d` 与 `analysis/avatar_verify.py --since <时间>` 输出发回，按 §4.3 排查。
- 未处理 `puffer1/bundle/ui`、`puffer1/video` 等非头像资源；英雄面板中依赖这些的**视频/新技能图标**可能仍缺，但头像/立绘/3D 模型/旧技能天赋图标所需文件已齐。

## 8. 产物清单

- `analysis/avatar_fix_push.py` — 推送脚本（校验 manifest MD5、补缺失、chown/chmod、远端大小核对）
- `analysis/avatar_verify.py` — 重启后只读验证（索引、logcat 缺失计数、Retain 报错、权限）
- `analysis/avatar_push_result.json`、`analysis/avatar_push_log.txt`、`analysis/avatar_pushed_files.txt` — 推送结果与 225 文件清单
- `analysis/logcat_avatar_dump.txt` / `analysis/logcat_avatar_utf8.txt` — 本轮 logcat 证据
- `analysis/avatar_probe/` — 模拟器 base 图集、索引缓存等只读样本
