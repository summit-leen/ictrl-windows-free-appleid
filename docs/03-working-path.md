# 03 · 成功路径（逐步 + 日志原文）

前提：手机已解锁、已被 PC 识别、开发者模式已开（见 [01 · 环境](01-environment.md)）。

整体只有三步：**装 iloader → 换 anisette 登录 → 修 IPA 再安装**。

---

## Step 1 · iloader 2.4.3

下载：`https://github.com/nab138/iloader/releases`（资产名形如 `iloader-windows-x64.exe`，约 6 MB，NSIS 自解压）。

```powershell
# 建议在 PowerShell 里装，并确保 TEMP 是真实的 Windows 临时目录
$env:TEMP = "$env:LOCALAPPDATA\Temp"
.\iloader-windows-x64.exe /S
& "$env:LOCALAPPDATA\iloader\iloader.exe"
```

安装位置：`%LOCALAPPDATA%\iloader\iloader.exe`。

> 界面是 **Tauri + WebView2**，UI 自动化工具（UIA）看不到 DOM，只能用截图 + 坐标点击。手工操作用鼠标即可，本文不需要自动化。

界面结构（2.4.3）：

```text
ACCOUNT     Apple ID Email / Password / Save Credentials / Login
DEVICES     <设备名> / USB / Refresh      右上角提示 Select a device
INSTALLERS  SideStore (Stable) / (Nightly) / LiveContainer + SideStore … / Import IPA
MANAGEMENT  Manage Pairing File (Ctrl+P) / Refresh Devices (Ctrl+R)
            Certificates (Ctrl+Shift+C) / App IDs (Ctrl+Shift+A)
SETTINGS    Anisette Server 下拉框 / Use custom Anisette server / Language
            Reset Anisette State / Delete Stored Pairing
```

确认 `DEVICES` 里出现你的设备——**点一下设备卡片**让它变成 `Selected`（右上角会显示 `Active: <设备名> (iOS 版本)`）。不选中就点 `Import IPA` 会报 `You must select a device!`。

---

## Step 2 · 把 anisette 服务器换掉，然后登录

这是**整个流程最关键的 30 秒**。

`SETTINGS` 卡片 → `Anisette Server:` 下拉框：

| 选项 | 实际域名 | 本次可用性 |
| --- | --- | --- |
| `Jkcoxson`（**默认**） | `mac-ani.jkcoxson.com` | ❌ 本网络 TLS 8 s 后被掐断 |
| `iloader` | `ani.iloader.app` | ✅ 一次通过 |
| `SideStore (.io)` | `new.ani.sidestore.io` | ✅ 握手可通（未实测登录） |
| `StikStore` | `ani3.stikstore.app` | 未测 |
| `Custom` | 你自己的 | — |

选 `iloader` → 点 `Reset Anisette State` → `Confirm`（若提示 `No anisette state to reset` 属正常，说明本来就没有残余状态）。
然后填 Apple ID、密码（可勾 `Save Credentials`），点 `Login`。

日志（`%APPDATA%\me.nabdev.iloader\logs\iloader.<日期>.log`）走到下面这一步就算成功：

```text
Fetching URL bag from GrandSlam
connected to <apple-ip>:443
Sending initial login request
Selected SRP protocol: s2k, iterations: 20854
Server proof verified
Successfully logged in to Apple ID
Acquired encrypted token for com.apple.gs.xcode.auth
Decrypted app token
Created developer session
Built sideloader
```

界面随之变成 `LOGGED IN AS <你的 Apple ID>`（下方还有 `Saved Logins` 与 `Sign Out`）。

**本次没有要求输入 2FA 验证码**，也没有出现「Apple ID 已在别处登录」之类的风控弹窗。

> 如果卡在 `Failed to get anisette data for login → Failed to provision → Failed to connect to provisioning socket → deadline has elapsed`，就是 anisette 服务器没换对，回上一步。

---

## Step 3 · 修官方 IPA 的嵌套 bundle id

```bash
python scripts/patch_xctest_bundle_id.py iCTRLUITests-Runner.ipa
```

输出示例（真机实测）：

```text
main app : iCTRLUITests-Runner.app
main id  : com.openminis.ictrl.uitests.xctrunner
  patched : PlugIns/iCTRLUITests.xctest
            'com.openminis.ictrl.uitests.xctrunner' -> 'com.openminis.ictrl.uitests.xctrunner.iCTRLUITests'
            added keys: CFBundleVersion, CFBundleShortVersionString

1 bundle(s) patched
wrote iCTRLUITests-Runner-patched.ipa (1,675,974 bytes)
```

### 为什么必须改

官方 `v1.98.16` 的 `iCTRLUITests-Runner.ipa` 里：

| 文件 | `CFBundleIdentifier` |
| --- | --- |
| `Payload/iCTRLUITests-Runner.app/Info.plist` | `com.openminis.ictrl.uitests.xctrunner` |
| `Payload/iCTRLUITests-Runner.app/PlugIns/iCTRLUITests.xctest/Info.plist` | `com.openminis.ictrl.uitests.xctrunner`（**一模一样**） |

嵌套 bundle 的 id 必须以宿主 id 为前缀，所以 iloader 的预检直接拒绝：

```text
Invalid bundle: Extension iCTRLUITests is not part of the main app bundle identifier: com.openminis.ictrl.uitests.xctrunner
```

顺带一提，嵌套 plist 还缺 `CFBundleVersion` / `CFBundleShortVersionString`，脚本一并补上。

### 不要怎么做

- 不要用 iloader 的 `Ad-hoc sign` 蒙混过关：安装能过，但 runner 需要有效的开发描述文件，装上起不来。
- 不要只改主 App 的 id：iCTRL 的客户端是按 `com.openminis.ictrl.uitests.xctrunner` 这个前缀找 runner 的（设备侧最终会带团队后缀，见下）。

---

## Step 4 · 安装

iloader：`INSTALLERS` → `Import IPA` → 选 `iCTRLUITests-Runner-patched.ipa`。

进度框 `Sign & Install App`，期间会向 Apple 申请证书，日志关键片段（成功路径）：

```text
Requesting new certificate
Successfully obtained certificate
PostflightingApplication
SandboxingApplication
GeneratingApplicationMap
InstallComplete
Status: Complete
```

### 设备侧的最终 bundle id

安装后 iloader 会给主 id 追加**免费团队 ID 后缀**，本次实测为：

```text
com.openminis.ictrl.uitests.xctrunner.DY43L93W2T
```

（`DY43L93W2T` 是你的免费开发者团队 ID，每人不同。可用 `pymobiledevice3 developer core-device list-apps` 核对。）

---

## Step 5 · 启动 runner

**不要**用 `launch-application`：

```text
Failed to invoke com.apple.coredevice.feature.launchapplication:
The application failed to launch. (code 10002)
```

正确方式：

- 主屏找到 `iCTRLUITests-Runner` 图标，点开；
- 或者装可选伴侣 `iCTRL.ipa`，用它界面的 **Start Server**（这个 App 还能管撤销已授权客户端、看 runner 日志、切可见性）。

起来后通知中心出现：

```text
🟢 iCTRL Server Ready
```

长按通知可：

- 🌐 `Enable Remote Access`：把服务绑到局域网（端口 8200），之后 LAN 内设备可连；
- 🛑 `Stop server`。

> 关于可见性（README 第 480 行附近的表格）：默认 `🔒 This device only` 的适用范围是
> **apps on the phone + a computer over USB**，也就是**默认模式就能从 USB 访问**，不需要开 Remote Access。
> `ictrl://stop` 这类 URL scheme 不能停服务（README 第 469 行明确说明）。

---

## Step 6 · 验证

手机侧（最直接）：任何 App 里 `canOpenURL(URL(string: "ictrl://")!)` 由 `false` 变 `true`；你自己的客户端连 `127.0.0.1:8200` 下发 JSON-RPC 即可控制本机。

本次实测：用户自己的客户端（`com.wsw.dsh-ios`，Info.plist 里有 `LSApplicationQueriesSchemes = ["ictrl"]`）**安装后即可控制本机**，未再额外配置。

PC 侧（可选）：见 [05 · PC 侧 USB 访问](05-pc-side-usb.md)。

---

## 全流程时间线（本次）

```text
Sideloadly anisette 报错        → 排查 AOSKit / iCloud → 仍 503            （死路）
官方 README 指出 iloader ≥ 2.4.0 → 下载安装 iloader
gsa.apple.com DNS 解析到死 IP    → hosts 修正 → URL bag 通了
anisette 走 jkcoxson 超时        → 换 ani.iloader.app → 登录成功
Import IPA 报 Invalid bundle     → 改嵌套 .xctest id 重打包 → 安装成功
launch-application code 10002    → 从主屏图标启动 → 通知 iCTRL Server Ready
手机侧客户端可控制本机           → ✅ 目标达成
```

---

下一章：[04 · 报错速查](04-troubleshooting.md)
