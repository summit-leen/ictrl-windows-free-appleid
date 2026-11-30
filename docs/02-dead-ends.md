# 02 · 三个失败路线（含证据）

本文记录为什么 Sideloadly / Apparition / 官方 SideStore 路线在本次环境里走不通。**如果你只想成功，直接跳到 [03 · 成功路径](03-working-path.md)。**

---

## 路线 A · Sideloadly v0.80

### A-1 anisette 三条通道全断

主窗点 `Start` 后弹 `Fatal Error`：

```text
Sideloading failed!
Fake2 Anisette not available; iTunes Anisette not available;
Remote Anisette is not available for you; Cannot continue!
If Local Anisette cannot be fixed then you may want to use Remote Anisette
(available to our Patreon supporters) as it does not rely on your local system.
```

逐条核对（可从 `sideloadly.exe` 里直接搜到对应字符串，它是 Go + MiQT 程序）：

| 通道 | 依赖 | 本次结论 |
| --- | --- | --- |
| **Remote** | `https://www.patreon.com/sideloadly` 支持者 | 付费墙，无解 |
| **iTunes** | `AOSKit.dll`（Apple Application Support） | 2026 年的 iTunes 12.13.9 **不再随附** AOS，见 A-2 |
| **Local** | `anis-64.zip` 里的一套旧 iTunes DLL（`CoreADI.dll`、`iTunesCore.dll` …） | 官方自己标注「大概率不可用」，见 A-3 |
| **Fake2** | 下载一份身份包并解包到 `%LOCALAPPDATA%\Sideloadly\mac-*\adi.pb` | 手动切到 Fake2 后可就位，但登录仍 503，见 A-4 |

### A-2 iTunes Anisette：`AOSKit.dll` 已不在 iTunes 包里

`iTunes64Setup.exe`（2026-10-26 构建）的 CABINET 里只有三个文件：

```text
iTunes64.msi                  174,817,280 B
AppleMobileDeviceSupport64.msi 34,398,208 B
SetupAdmin.exe
```

装完 `iTunes64.msi` 后，`C:\Program Files\iTunes` 有 71 个文件（含 `iTunes.exe`、`CoreFoundation.dll`、`objc.dll`），但全盘搜 `C:\Program Files`、`C:\Program Files (x86)`、`Common Files` 都**没有** `AOSKit.dll` / `AppleApplicationSupport64.dll`。

`AOSKit.dll` 现在只随 **iCloud for Windows** 分发（解包后位于 `Common Files\Apple\Internet Services\`）。把它补上之后（步骤见 A-5），Sideloadly **仍然**报 `iTunes Anisette not available`——也就是说这条通道在本机已经名存实亡。

### A-3 Local Anisette：官方劝退

选中 `Local` 后 Sideloadly 连弹三个 `Question` 对话框，正文自己写明：

```text
Local Anisette problem:
iTunes Libs for Local Anisette are not available.
Do you want to download it?
It will download about 150–200MB, and needs administrator permission for a
one-time system setup.
Note: this method will likely NOT work at the moment: it reports a Windows
device identity, which Apple currently rejects, so Fake2 or another anisette
is preferred.
```

二进制里还有一条相关字符串：

```text
Local Anisette was disabled because Sideloadly seemingly crashed while initializing it.
```

### A-4 Fake2 过了 anisette，却倒在 Apple 登录 503

切到 `Fake2 Anisette` 后身份包就位（`adi.pb` 626 B + `devinfo` 23 B），点 `Start` 能弹出密码框 `Apple ID Authentication`（明确写 `App-specific passwords are not supported.`），anisette 环节已通过。

随后：

```text
Install failed: Apple's login server refused the request (HTTP 503).
Please wait at least 10 minutes before retrying.
```

**根因（第三方定位，与本次现象吻合）**：2026-10-22 起 Apple 在边缘节点按 `Content-Type` 过滤签名工具发出的登录请求——`text/x-xml-plist` 在 `gsd.apple.com` 得 403、在 `gsa.apple.com` 得 503，改成 `text/xml` 就通过；另一个伴随错误是 `-80046`（免费账号请求 Xcode token 时必须声明 Mac）。

当时已修复的工具：Apparition ≥ 0.4.3、xtool ≥ 1.24、**iloader ≥ 2.4.0**、iPASide ≥ 1.2.13、atvloadly ≥ 0.8.1。
当时**没有**修复版的：Sideloadly、SideStore、AltStore。

> 结论：继续点 Start 只会换来更长的限流窗口，甚至有锁号风险。

### A-5 （仅存档）为了修 iTunes anisette 做的系统改动

1. 卸载 Store 版 iTunes：`Get-AppxPackage AppleInc.iTunes | Remove-AppxPackage`
2. 从 `iTunes64Setup.exe` 里 7z 抽 `AppleMobileDeviceSupport64.msi`，管理员 `msiexec /i ... /qn /norestart` → 恢复 usbmuxd。
3. 从 `iCloudSetup.exe` 里抽 `AppleApplicationSupport.msi`(32)、`Bonjour64.msi`、`iCloud64.msi`，按顺序安装；`iCloud64.msi` 直接装会报 `1603`（自定义动作 `RuniCloudUpgrade` 返回 `2147483647`），补装前两个之后返回 `3010`（成功，需重启）。

这些改动**对 iloader 路线没有影响**，只是为了让 Sideloadly 的 iTunes anisette 有 DLL 可用——最终仍然没救活它。

---

## 路线 B · Apparition（illixion）

- 最新 release 是 `v1.2.0`，提供 `Apparition-Setup-1.2.0-windows-x86_64.exe` 与 `Apparition-Installer-1.2.0-windows-x86_64.zip`。
- 官方 README 的登录方式表格写得很清楚：**Windows/Linux 上用免费 Apple ID 必须「Pair with a Mac running Apparition」**。
- `docs/ANISETTE.md`：1.x 移除了内置 Android anisette，只剩 macOS 本机 anisette / macOS 26 虚拟机 / 第三方 anisette 服务器；遗留方案是 Docker 跑 `selfhost/anisette/compose.yaml`（监听 `localhost:6970`，`apparition install --anisette http://localhost:6970`）。本机没有 docker。
- `v0.4.3` 是最后一个带内置 anisette 的版本，实测：解压后 `Apparition.exe` 70 MB，MSYS 下报 `error while loading shared libraries: api-ms-win-core-winrt-error-l1-1-0.dll`；PowerShell 里执行 GUI 子系统吞掉 stdout，拿不到任何命令行反馈。

**结论**：没有 Mac、没有 docker 的情况下，Apparition 在 Windows 上帮不了免费账号。

---

## 路线 C · 官方说的「先装 SideStore」

iCTRL README 的 Installation 章：Windows + 免费 Apple ID → 用 iLoader 安装 SideStore → 用 SideStore 装 runner。

本次不采用的原因：

1. iloader 2.4.3 **自己就能签装任意 IPA**（`Import IPA`），不需要 SideStore 中转。
2. 免费账号只有 **3 个** 自签 App 名额，SideStore 会占掉一个。
3. 老版 SideStore 用 `ldid` 签名会**漏掉嵌套的 `.xctest`**，导致 runner 装上但一启动就崩——这正是本文要修的第二个坑，绕不过去。

> 什么时候仍然需要 SideStore：你想在**手机本地**（不插电脑）续签 7 天证书。需要时再装，不冲突。

---

下一章：[03 · 成功路径](03-working-path.md)
