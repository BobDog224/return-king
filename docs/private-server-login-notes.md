# 私服账号与在线入口排查记录（2026-12-27 晚）

> 目标：用用户提供的私服账号/密码登录在线私服并获取资源包/真实回包。
> 本文只记录结论与方法，**不包含账号、密码或会话 Cookie**。

## 1. 玩家中心（可登录）

- 注册/玩家中心：`https://cfdg.ytxzty.cn/reg?ch=xg88888`
- 登录方式：手机号/账号 + 密码 + 图形验证码（`POST /reg/login?ch=xg88888`，表单带 `__token__`；
  验证码图片 `GET /reg/verify`）。已用用户提供的账号成功登录。
- 登录后页面列出角色：
  - 区服 `S1`，角色 `领主2098`，等级 `Lv.3`，`zoneId=1`
  - `roleId=1070368744181575`（提交 `step=pick` 后 302 到 `/pay/shop?sign=...`）
  - 商城隐藏字段：`serverId=1`、`uin=2351`
  - 商城标题“重返帝国商城”，有余额/代金券/礼包/充值档位/客服/改密；当前余额 ¥0。
- 结论：账号在玩家中心有效；在线服确实存在（S1 有角色）。玩家中心只承担注册/充值/客服，
  页面/接口里没有游戏服 host:port 或客户端下载地址；客服线程为空。
- 该服务（`cfdg.ytxzty.cn`，IP 64.81.30.51）仅开放 80/443；`/auth/box/*`、`/api/auth/box/login`
  等均 404；`/download`、`/server`、`/serverlist` 等 404。

## 2. “原版安装包”与 aiff 双端

- `D:\Downloads\chongfan1218.apk` 与工作区 `chongfan1218.apk` 的 MD5 完全相同：
  `BDF2DC441B8D45469067804BA0C04DE2`，字节数 `2,397,064,309`（2.23GiB）。
- `aiff.fun/qdxi` 的 Android 下载：页面经 `POST /api/issue` 签发 EOS 直链，文件名
  `chongfan1218.apk`、`Content-Length: 2397064309`；抽头/中/尾三段字节与本地 APK **完全一致**。
- `aiff.fun/qdxi` 的 iOS 包（`重返帝国已签名.ipa`，bundle `com.tencent.timiaoe`，1.28.0/66）
  已下载并检查：`Data/Raw/cfdg-meta`、`login.tba` 同样带 `CFDG_LOCAL_CONFIG`，默认
  `host=127.0.0.1:12101`、`httpBase=http://127.0.0.1:19282`、`cdnBase=http://box2.0h7cf7.com/cfdg/`，
  即同样是 CFDG **本地单机模式**构建。
- 实测：移除模拟器上的 `local-server.json` 后启动客户端，仍进入 `CFDG_LOCAL_LOADER`
  并连接 `127.0.0.1:19282`（本机服务）；把 `local-server.json` 弄坏（0 字节）时才会退回
  原版腾讯 SDK 的“微信/QQ好友玩”界面。
- 结论：aiff 双端下发的是**单机/本地模式**包，包内没有在线私服的盒子/游戏地址；
  用它在干净环境打开是“使用盒子账号登录”（本地登录），无法直接连到在线 S1。

## 3. CFDG 盒子线索

- `0h7cf7.com` 子域（CT/DNS）：`box.0h7cf7.com`、`api.0h7cf7.com`、`shop.0h7cf7.com`
  （同 IP 64.81.30.212，443 前面是雷池 WAF），`box1.0h7cf7.com`（CDN，POST 405），
  `box2.0h7cf7.com`（`/cfdg/` 资源 CDN，仍在线）。
- `64.81.30.212:8000` 开放，`/` 返回 `ok`，`/api` 301 到
  `http://box.0h7cf7.com:8000/api/`；`/api/*` 未匹配路由返回 JSON：
  `{"code":"RESOURCE_NOT_FOUND","message":"资源不存在","data":null,"requestId":"req_..."}`。
  对 `/api/auth/box/login`、`/api/box/login`、`/api/login`、`/api/v1/...` 及一批
  auth/user/game/player/server/zone 组合（342 条路径，GET+POST）探测均 404，登录路由未定位。
- WAF 页面（`https://box.0h7cf7.com/`、`shop.0h7cf7.com`）为长亭雷池人机验证；ego 浏览器能过
  “验证”，但放行 Cookie 未写入，未进入站点。

## 4. 结论与需要的帮助

- **已达成**：私服资源包（Puffer）已从 `box2.0h7cf7.com/cfdg/` 全量下载（14,930 文件 / 4.78GB，
  MD5 全过），本地客户端世界地图已打通（见 `docs/world-map-progress.md`）；玩家中心账号可登录。
- **未达成**：用该账号登录**在线私服游戏**（获取真实服务器的 `WorldEntityNtf`/`FogMapGetNtf`/
  `userAttr.worldInfo`/`cityQueueInfo` 等回包做对照）。
- 需要用户确认/提供其一：
  1. 平时在线玩时用的客户端（APK/IPA/PC 登录器）或它的登录界面截图；
  2. 在线服的服务器地址（host:port、盒子/HTTP 地址），或 `local-server.json`/登录器配置；
  3. 客户端来源（QQ 群文件/官网页面）——aiff 的 Android/iOS 版本经核实都是本地单机包。
