# 04 · 报错速查（原文 → 原因 → 解法）

按「你看到的字符串」查表。所有原文均来自本次实测或对应程序的二进制字符串。

## 侧载 / 签名

| 报错原文 | 原因 | 解法 |
| --- | --- | --- |
| `Sideloading failed! Fake2 Anisette not available; iTunes Anisette not available; Remote Anisette is not available for you; Cannot continue!` | Sideloadly 的三条 anisette 通道全断 | 放弃 Sideloadly，改用 iloader ≥ 2.4.0 |
| `Install failed: Apple's login server refused the request (HTTP 503). Please wait at least 10 minutes before retrying.` | Apple 按 `Content-Type` 拦旧签名工具（`text/x-xml-plist` → 403/503） | 用已修复的工具（iloader ≥ 2.4.0 / Apparition ≥ 0.4.3 / xtool ≥ 1.24）；别反复重试 |
| `Local Anisette problem: … this method will likely NOT work at the moment: it reports a Windows device identity, which Apple currently rejects` | Apple 已拒绝 Windows 设备身份 | 不要选 Local |
| `Anisette %q not available` / `Anisette failed: %w` | Sideloadly 内部模板串 | 同上，换工具 |
| `This account's saved login was made with Local Anisette and won't work with another one.` | 该 Apple ID 的缓存登录态绑定了 Local anisette | 清掉 Sideloadly 的 `%LOCALAPPDATA%\Sideloadly\mac-*\adi.pb` 或直接换工具 |
| `Failed to persist anisette crash marker:` / `Local Anisette was disabled because Sideloadly seemingly crashed while initializing it.` | Sideloadly 曾因为初始化 anisette 崩溃，自动禁用了 Local | 换工具 |
| `Invalid bundle: Extension iCTRLUITests is not part of the main app bundle identifier: …` | 官方 IPA 的嵌套 `.xctest` 与主 App 同 bundle id | 跑 `scripts/patch_xctest_bundle_id.py` |
| `You must select a device!` | iloader 里设备卡片没被选中 | 先点 `DEVICES` 卡片（出现 `Selected` 徽标） |
| `Failed to select device: Failed to get device: device not found` | 设备此刻不在 usbmux 列表里 | 解锁手机 / 重插线 / 点 `Refresh` |
| `The application failed to launch. (code 10002)` | XCTest runner 不能用 CoreDevice 的 launch-application 拉起 | 从主屏图标或 iCTRL app 的 Start Server 启动 |
| `NSIS Error: Error writing temporary file. Make sure your temp folder is valid.` | 在 MSYS/Git-Bash 里 `TEMP=/tmp`（POSIX 路径），NSIS 不认 | 用 PowerShell，先 `$env:TEMP = "$env:LOCALAPPDATA\Temp"` |
| `error while loading shared libraries: api-ms-win-core-winrt-error-l1-1-0.dll` | 在 MSYS 里跑 Windows GUI 程序的常见缺库表现 | 用 PowerShell/CMD 启动，或干脆换工具 |

## 网络 / DNS

| 报错原文 | 原因 | 解法 |
| --- | --- | --- |
| `error sending request for url (https://gsa.apple.com/grandslam/GsService2/lookup)` | DNS 把 `gsa.apple.com` 指到连不上的 IP（本次是 `17.32.194.2`，TCP 直接超时） | 换一个可用的 A 记录写进 hosts，然后 `ipconfig /flushdns` |
| `Failed to get anisette data for login` → `Failed to provision` → `Failed to connect to provisioning socket` → `deadline has elapsed` | anisette 走 `wss://mac-ani.jkcoxson.com/v3/provisioning_session`，该域名在本地网络被限速/掐断 | iloader → Settings → Anisette Server 换成 `iloader`（`ani.iloader.app`） |
| `SEC_E_UNTRUSTED_ROOT (0x80090325)`（curl / schannel 侧） | Windows 根证书库里没有 Apple 根证书 | 一般不影响 iloader（Rust 客户端自带根证书）；如需 curl 调试可临时用 `--cacert` |

## 设备 / USB

| 现象 | 原因 | 解法 |
| --- | --- | --- |
| `usbmux list` 返回 `[]`，工具报 `Device is not connected` | iOS 重启后**首次解锁前** USB 数据通道关闭；或线松动 | 解锁屏幕、点「信任」、重插 |
| 设备时断时续（安装过程中突然消失） | 与上同理，也可能是睡眠/前台占用 | 保持解锁与前台常亮，或换 USB 口 |
| `Cannot enable Developer Mode while the device has a passcode set.` | 有锁屏密码时必须手动开 | 设置 → 隐私与安全性 → 开发者模式 → 打开 → 重启 → 解锁时确认 |

## Apple 组件安装（仅在已走 Sideloadly 路线时相关）

| 报错 | 原因 | 解法 |
| --- | --- | --- |
| `iTunes64Setup.exe` 静默安装返回 `-1073740791 (0xC0000409)` | 当前 shell 非提权 | `Start-Process ... -Verb RunAs` 或手工以管理员运行 |
| `iCloud64.msi` 返回 `1603`，日志 `CustomAction RuniCloudUpgrade returned actual error code 2147483647` | 缺前置组件 | 先装 `AppleApplicationSupport.msi`（32 位）与 `Bonjour64.msi`，再装 `iCloud64.msi`；返回 `3010` 表示成功但需重启 |

## 本次未采用但可行的备选方案

| 方案 | 适用场景 | 代价 |
| --- | --- | --- |
| 付费开发者账号（$99/年） | 想省掉 7 天续签、不限 App 数量 | 花钱 |
| SideStore（iloader 装） | 想在**手机本地**续签，不插电脑 | 占 1 个自签名额；必须用最新版（老版漏签嵌套 `.xctest`） |
| 公共 anisette（ani.iloader.app / ani.sidestore.io / ani3.stikstore.app） | 没有 Mac 时的标准做法 | 依赖第三方服务可用性 |
| 自建 anisette（Docker `anisette-v3-server`，监听 6970） | 不想依赖公共服务器 | 需要 docker（本机没有） |
| macOS + Xcode | 最稳 | 需要 Mac |

---

下一章：[05 · PC 侧 USB 访问](05-pc-side-usb.md)
