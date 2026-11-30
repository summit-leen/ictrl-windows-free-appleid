# 01 · 环境与前置检查

## 硬件 / 系统

| 项目 | 本次实测值 | 备注 |
| --- | --- | --- |
| 手机 | iPhone 14 Pro（`iPhone15,2`） | 任何 iOS 16+ 设备理论上同理，runner 的 `MinimumOSVersion` 是 17.0 |
| iOS | 17.4.1（`21E236`） | 与「iOS 27 才有 remote control」那类 PC 侧能力无关，装 runner 不要求版本 |
| 锁屏密码 | 有 | 会让命令行 `amfi enable-developer-mode` 失效，只能手动开 |
| Apple ID | 免费个人账号 | 不要 App 专用密码（iloader 的登录框会明确提示不支持） |
| PC | Windows 11 x64 | iloader 官方提供 `iloader-windows-x64.exe` |
| 数据线 | USB-A/C 均可 | 侧载全程走 USB，不需要同一 Wi-Fi |

## 前置检查清单

### 1) 设备是否被 PC 看到

现象：iloader 的 `DEVICES` 卡片里出现设备；`pymobiledevice3 usbmux list`（或任何 libimobiledevice 工具）返回一条记录而不是 `[]`。

如果为空，按顺序排查：

```text
① 手机是否解锁？        iOS 重启后「首次解锁之前」USB 数据通道是关闭的，任何工具都会说 device not found。
② 是否点过「信任此电脑」？  手机上会弹窗，点信任后会在 PC 的 Lockdown 目录生成配对记录。
③ Windows 服务状态：      Apple Mobile Device Service 应为 Running，并监听 127.0.0.1:27015。
④ 端口占用：            27015 被别的进程占着（例如残留的旧服务）也会导致看不到设备。
⑤ 换线/换口：           部分线只能充电。
```

### 2) 开发者模式是否打开

```text
设置 → 隐私与安全性 → 开发者模式 → 打开 → 重启 → 解锁时确认「打开开发者模式」
```

带锁屏密码的设备**不能**用命令行打开（会报 `Cannot enable Developer Mode while the device has a passcode set.`）。
命令行的 `reveal-developer-mode` 只是把开关「显示」出来，不做别的。

> 装好 iCTRL runner 之后也**不要**再关掉：development-signed 的 App 没有开发者模式就打不开。

### 3) Apple Mobile Device 支持来自哪里

Windows 上有两种来源：

- **Microsoft Store 版 iTunes**：`AppleMobileDeviceProcess` 跑在 `WindowsApps` 里，端口 27015。
- **苹果官网（web 版）安装包**：`iTunes64Setup.exe` 里可以单独抽 `AppleMobileDeviceSupport64.msi` 安装，效果相同。

两者都能提供 usbmuxd。本次实测在**换成官网版 AMDS**（卸掉 Store 版）之后，`pymobiledevice3` 与 iloader 都正常工作，且原有配对记录没有丢失（`C:\ProgramData\Apple\Lockdown` 下的 plist 保留）。

> 提醒：Sideloadly 的官方 FAQ 要求必须卸载 Store 版 iTunes/iCloud；但如果你只用 iloader，其实不必为它改动系统组件（本次改动是为排查 Sideloadly 做的）。

### 4) 权限

本机默认 shell **不是提权状态**，但系统策略是「不提示直接提升」：

```powershell
# 需要写 hosts / 装 MSI 时
Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile','-Command','<命令>'
```

如果 `ConsentPromptBehaviorAdmin=0`，上面这条不会弹 UAC，直接以管理员执行；否则会弹窗。

### 5) 网络（重要）

侧载过程要访问三类地址：

| 用途 | 域名 | 本次实测 |
| --- | --- | --- |
| Apple 登录 / URL bag | `gsa.apple.com`、`gsd.apple.com`、`idmsa.apple.com` | 需要能连通；部分网络 DNS 会把它解析到连不上的 IP |
| anisette  provisioning | `ani.iloader.app`（推荐）、`ani.sidestore.io`、`ani3.stikstore.app`、`mac-ani.jkcoxson.com`（默认，常挂） | 前三个可用，最后一个本次不可用 |
| GitHub | release 下载 | 直连不稳时用 `gh-proxy.com` 之类前缀镜像 |

判断 anisette 服务器是否可用（返回 `101 Switching Protocols` 即通）：

```bash
curl -s -o /dev/null -w "%{http_code}\n" -H "Connection: Upgrade" -H "Upgrade: websocket" \
  -H "Sec-WebSocket-Version: 13" -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" \
  https://ani.iloader.app/v3/provisioning_session
```

---

下一章：[02 · 三个失败路线](02-dead-ends.md)
