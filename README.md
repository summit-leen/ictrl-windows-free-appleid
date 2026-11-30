# 在 Windows 上用免费 Apple ID 装 iCTRL（实测走通版）

> iPhone 14 Pro · iOS 17.4.1 · Windows 11 · **没有付费开发者账号** · 不越狱 · 不用 Mac
>
> 目标：把 [OpenMinis/iCTRL](https://github.com/OpenMinis/iCTRL) 的 `iCTRLUITests-Runner` 装进 iPhone，让手机上的 App（例如自己写的客户端）通过 `ictrl://` + `127.0.0.1:8200` 控制本机。

English version: [README.en.md](README.en.md)

本文是 2026-11-30 一次**从零到成功**的完整记录：走过的三条死路、最终走通的路径、以及途中出现的**每一条报错原文与解法**。所有结论都在真机上验证过，未验证的地方会明确标注。

---

## TL;DR

```text
免费 Apple ID + Windows 的正确路线 = iloader ≥ 2.4.0（不是 Sideloadly，不是 SideStore，不是 Apparition）
两个必须知道的坑：
  ① anisette 服务器：默认 mac-ani.jkcoxson.com 在很多网络里不可达 → 必须切成 ani.iloader.app
  ② 官方 IPA 自带 bug：嵌套 .xctest 的 bundle id 和主 App 相同 → 必须改名重打包
```

成功的三个动作：

1. 用 **iloader 2.4.3** 登录 Apple ID（Settings → Anisette Server 改成 `iloader`）。
2. 用 [`scripts/patch_xctest_bundle_id.py`](scripts/patch_xctest_bundle_id.py) 修掉官方 IPA 的嵌套 bundle id，得到 `iCTRLUITests-Runner-patched.ipa`。
3. iloader → Import IPA → 装上；从主屏图标（或 iCTRL app 的 Start Server）启动 runner，通知出现 `🟢 iCTRL Server Ready` 即成功。

---

## 环境（本次实测）

| 项目 | 值 |
| --- | --- |
| 手机 | iPhone 14 Pro（`iPhone15,2`），iOS **17.4.1 (21E236)** |
| 锁屏密码 | 有（这会让 `enable-developer-mode` 命令行方式失效，见下文） |
| 开发者模式 | 已开启（设置 → 隐私与安全性 → 开发者模式） |
| Apple ID | 免费个人账号（付费开发者账号**不需要**） |
| PC | Windows 11；默认 shell 非提权，但 `ConsentPromptBehaviorAdmin=0`（`Start-Process -Verb RunAs` 可静默自提权） |
| 工具 | [iloader](https://github.com/nab138/iloader) **2.4.3**（Windows x64 安装包） |

前置条件（缺一不可）：

- iPhone 已用 USB 连接并被 PC 识别（`Apple Mobile Device Service` 在跑，`127.0.0.1:27015` 监听，`usbmux` 能看到设备）。
- **开发者模式已打开**。iOS 重启后**首次解锁之前** USB 数据通道是关闭的，此时任何工具都会报 "device not found"，解锁即可。
- 手机上出现「要信任此电脑吗？」要点信任。

---

## 三个失败路线（别浪费时间重走）

### ① Sideloadly：anisette 三条通道全断 + Apple 503

```text
Sideloading failed!
Fake2 Anisette not available; iTunes Anisette not available;
Remote Anisette is not available for you; Cannot continue!
```

- **Remote Anisette** = Patreon 付费专属，用不了。
- **iTunes Anisette** 需要 `AOSKit.dll`。2026 年的 iTunes 12.13.9 安装包**已经不再随附** AOS（`iTunes64Setup.exe` 里只有 `iTunes64.msi` / `AppleMobileDeviceSupport64.msi` / `SetupAdmin.exe`）。补装新版 iCloud 能拿到 `AOSKit.dll`（`C:\Program Files (x86)\Common Files\Apple\Internet Services\`），但 Sideloadly 仍然判定不可用。
- **Local Anisette** 连官方自己都在弹窗里写「this method will likely NOT work at the moment: it reports a Windows device identity, which Apple currently rejects」。
- 靠 Fake2 勉强过了 anisette 后，登录仍被 Apple 拒：

```text
Install failed: Apple's login server refused the request (HTTP 503).
Please wait at least 10 minutes before retrying.
```

原因（第三方已定位）：2026-10-22 起 Apple 边缘节点按 `Content-Type` 拦签名工具——`text/x-xml-plist` 在 `gsd.apple.com` 返 403、在 `gsa.apple.com` 返 503，改成 `text/xml` 就通（另有一个 `-80046` 是免费账号请求 Xcode token 未声明 Mac 导致）。**Sideloadly / SideStore / AltStore 当时都没有修复版**，反复重试还有锁号风险。

### ② Apparition：Windows 上免费账号必须配一台 Mac

官方 README 的登录方式表格里，"Sign in with a free Apple ID" 在 Windows/Linux 一栏是「🔧 Pair with a Mac running Apparition」；`docs/ANISETTE.md` 说明 1.x 已移除内置 Android anisette，只剩 macOS / macOS 虚拟机 / 第三方 anisette 服务器。Docker 方案（`selfhost/anisette`，监听 `localhost:6970`）本机没有 docker，故放弃。

> 补充：0.4.3 是带内置 anisette 的最后一版，但可执行文件是 Tauri GUI，MSYS 下还缺 `api-ms-win-core-winrt-error-l1-1-0.dll`，命令行方式拿不到输出，实际不可用。

### ③ 「官方文档说用 SideStore」

iCTRL README 的 Installation 确实写「Windows 免费账号 → iLoader 装 SideStore → SideStore 装 runner」，但**最新版 iLoader 自己就能直接签装 IPA**，不必多装一个 SideStore——免费账号只有 3 个自签 App 名额，省一个是一个。

---

## 走通的路径（完整步骤）

### 步骤 0 · 确认链路

```powershell
# 设备能被 usbmux 看到
& "$env:LOCALAPPDATA\iloader\iloader.exe"     # 也可以先开 GUI 看 DEVICES 卡片
```

iloader 的 `DEVICES` 卡片显示 `iPhone (USB)` 即可。

### 步骤 1 · 安装 iloader

从 [nab138/iloader releases](https://github.com/nab138/iloader/releases) 下 `iloader-windows-x64.exe`（NSIS 自解压），装到 `%LOCALAPPDATA%\iloader\iloader.exe`。

> 坑：如果你在 MSYS/Git-Bash 里跑安装器且 `TEMP=/tmp`，会报
> `NSIS Error: Error writing temporary file. Make sure your temp folder is valid.`
> —— 改用 PowerShell 并把 `$env:TEMP` 指到真实的 Windows 临时目录再装。

### 步骤 2 · 换 anisette 服务器，再登录

iloader 界面滚到底部 **SETTINGS** 卡片：

1. `Anisette Server:` 下拉框从 `Jkcoxson` 改成 **`iloader`**（= `ani.iloader.app`）。
2. 点 `Reset Anisette State` → Confirm（提示 `No anisette state to reset` 属正常）。
3. 填 Apple ID / 密码（可勾 `Save Credentials`），点 `Login`。

成功后界面显示 `LOGGED IN AS <你的 Apple ID>`，日志（`%APPDATA%\me.nabdev.iloader\logs\iloader.<日期>.log`）里能看到：

```text
Sending initial login request
Selected SRP protocol: s2k, iterations: 20854
Server proof verified
Successfully logged in to Apple ID
Acquired encrypted token for com.apple.gs.xcode.auth
Created developer session
Built sideloader
```

**不需要输入 2FA 验证码**（本次实测），也没触发任何弹窗。

### 步骤 3 · 修 IPA（官方包的 bug）

```bash
python scripts/patch_xctest_bundle_id.py iCTRLUITests-Runner.ipa
# → 输出 iCTRLUITests-Runner-patched.ipa
```

它做的事：把 `Payload/iCTRLUITests-Runner.app/PlugIns/iCTRLUITests.xctest/Info.plist` 里的
`CFBundleIdentifier` 从 `com.openminis.ictrl.uitests.xctrunner`
改成 `com.openminis.ictrl.uitests.xctrunner.iCTRLUITests`，并补上缺失的
`CFBundleVersion` / `CFBundleShortVersionString`。

不修的后果（iloader 报错原文）：

```text
Invalid bundle: Extension iCTRLUITests is not part of the main app bundle identifier: com.openminis.ictrl.uitests.xctrunner
```

> 注意：**不要**用「Ad-hoc sign」绕过。runner 必须带有效的开发描述文件，否则装上也起不来。

### 步骤 4 · 装进手机

iloader：选中设备卡片（出现 `Selected` 徽标）→ `Import IPA` → 选 patched 文件 → 等 `Sign & Install App` 走完
（日志依次 `PostflightingApplication` → `SandboxingApplication` → `GeneratingApplicationMap` → `InstallComplete`）。

### 步骤 5 · 启动 runner

直接 `launch-application` 会被系统拒绝：

```text
Failed to invoke com.apple.coredevice.feature.launchapplication: The application failed to launch. (code 10002)
```

正确做法：**从主屏图标点开 `iCTRLUITests-Runner`**（或装可选伴侣 `iCTRL.ipa` 后用它的 *Start Server*）。
起来后通知栏出现绿色 `iCTRL Server Ready`，长按通知可以：

- 🌐 **Enable Remote Access**（把服务绑到 LAN，端口 8200）
- 🛑 Stop server

默认可见性是 **`This device only`**，但它**仍然允许 a computer over USB** 访问——所以 PC 侧不必开 Remote Access。

### 步骤 6 · 验证

- 手机上：任意能 `openURL("ictrl://")` 的 App（`canOpenURL` 由 false 变 true），或自己的客户端连 `127.0.0.1:8200` 直接下发 JSON-RPC。
- PC 侧（可选）：见下节。

---

## PC 侧访问（USB 转发，不用开 Remote Access）

```bash
# 1) 起转发（需 pymobiledevice3；Windows 上把 HOME 指到可写目录可避免缓存权限问题）
python -m pymobiledevice3 usbmux forward 8200 8200

# 2) 用官方客户端配对（手机通知里点允许；USB/localhost 走明文 handshake）
python ictrl_rpc.py --host 127.0.0.1:8200 pair --name pc
python ictrl_rpc.py --host 127.0.0.1:8200 call device_info
python ictrl_rpc.py --host 127.0.0.1:8200 shot out.jpg
```

官方客户端在 Windows 上有两处不兼容，用脚本打补丁：

```bash
python scripts/patch_ictrl_rpc_for_windows.py ictrl_rpc.py
```

（`os.uname()` 在 Windows 不存在；注意**不能**用 `platform.node()` 兜底，它会反向调用 `os.uname()` 造成无限递归。）

本轮 PC 侧验证**未完成**：转发端口起得起来，但验证时设备恰好从 USB 掉线（`usbmux list` 返回 `[]`、`get-lockstate` 报 `Device is not connected`），连接被对端直接关闭。重插/解锁后可复现上述命令。

---

## 报错速查表

| 报错原文 | 真实原因 | 解法 |
| --- | --- | --- |
| `Fake2 Anisette not available; iTunes Anisette not available; Remote Anisette is not available for you` | Sideloadly 三条 anisette 通道全断（Remote 付费、iTunes 缺 AOS、Fake2 身份包未就位） | 换 iloader，别在 Sideloadly 上耗 |
| `Install failed: Apple's login server refused the request (HTTP 503)` | Apple 按 `Content-Type` 拦旧签名工具的登录请求 | 用 iloader ≥ 2.4.0（已修）；Sideloadly 当时无修复版 |
| `Local Anisette problem: ... this method will likely NOT work at the moment` | Apple 已拒绝 Windows 设备身份 | 不要选 Local |
| `iTunes64Setup.exe` 静默安装返回 `-1073740791 (0xC0000409)` | 非提权 shell | `Start-Process -Verb RunAs` / 以管理员运行 |
| `iCloud64.msi` 报 `1603`，日志 `CustomAction RuniCloudUpgrade returned actual error code 2147483647` | 先装了 iCloud 却没装 AAS 32 位 / Bonjour | 先装 `AppleApplicationSupport.msi`(32) + `Bonjour64.msi`，再装 `iCloud64.msi`（返回 `3010` 属成功） |
| iloader: `error sending request for url (https://gsa.apple.com/grandslam/GsService2/lookup)` | DNS 把 `gsa.apple.com` 解析到一个连不上的 IP | 换可用 IP（本次把 `17.179.252.2` 写进 hosts）后 `ipconfig /flushdns` |
| iloader: `Failed to get anisette data for login` → `Failed to provision` → `Failed to connect to provisioning socket` → `deadline has elapsed` | anisette 走 `wss://mac-ani.jkcoxson.com/v3/provisioning_session`，该域名在本网络 TLS 8 s 后被掐断 | Settings → Anisette Server 切 `iloader` |
| iloader: `Invalid bundle: Extension iCTRLUITests is not part of the main app bundle identifier` | 官方 IPA 的嵌套 `.xctest` 与主 App 同 id | `scripts/patch_xctest_bundle_id.py` 重打包 |
| `The application failed to launch. (code 10002)` | XCTest runner 不能这样拉起 | 从主屏图标 / iCTRL app 的 Start Server 启动 |
| `NSIS Error: Error writing temporary file` | 在 MSYS 里 `TEMP=/tmp` | 用 PowerShell 并设真实 `$env:TEMP` |
| `Device is not connected` / `usbmux` 列表为空 | iOS 重启后首次解锁前 USB 数据通道关闭；或线/端口松动 | 解锁屏幕、重插 |

---

## 装好之后必须知道的四件事

1. **开发者模式不能关**。development-signed App 没有它打不开；PC 侧的截图/触摸（DDI + CoreDevice）也会一起失效。
2. **免费证书 7 天到期**。到期后重新跑一次 iloader 的 `Import IPA`（同一份 patched 文件）即可，账号不用重新建。
3. **免费账号最多 3 个自签 App**。只装 runner 的话还很宽裕。
4. **DDI**（Developer Disk Image）是跑 XCTest runner 的前提。用 iloader 装时它会自动处理；如果你后续要用 `pymobiledevice3` 的 CoreDevice 能力，需要保持 DevMode 开启并由主机侧挂载 DDI。

---

## 目录

- [`docs/01-environment.md`](docs/01-environment.md) — 环境与前置检查
- [`docs/02-dead-ends.md`](docs/02-dead-ends.md) — 三个失败路线的证据
- [`docs/03-working-path.md`](docs/03-working-path.md) — 成功路径逐步 + 日志原文
- [`docs/04-troubleshooting.md`](docs/04-troubleshooting.md) — 报错 → 原因 → 解法（含未采用的备选方案）
- [`docs/05-pc-side-usb.md`](docs/05-pc-side-usb.md) — PC 侧经 USB 访问 8200
- `scripts/patch_xctest_bundle_id.py` — 修嵌套 bundle id
- `scripts/patch_ictrl_rpc_for_windows.py` — 让官方客户端在 Windows 跑起来

---

## 免责声明

- iCTRL 官方声明仅供测试与研究用途；签名、侧载与设备安全策略请遵守 Apple 的服务条款和你所在地区的法律。
- 本文不含任何账号凭据、UDID、序列号等个人数据（示例中的标识均已脱敏）。
- 免费证书、7 天有效期、3 App 上限都是 Apple 侧的策略，随时可能变化。

## License

MIT
