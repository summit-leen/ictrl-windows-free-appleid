# 05 · PC 侧经 USB 访问 iCTRL（8200）

手机的 runner 起来之后，控制通道就是一个本地 HTTP 服务（JSON-RPC 2.0）。从 PC 访问有两条路：

- **USB 转发**（推荐，不需要改手机设置、不用同一 Wi-Fi）
- **Enable Remote Access**（把服务绑到 LAN，需要同一网络 + 本地网络权限）

本文只讲 USB 转发，并记录本轮实测状态。

---

## 为什么 USB 能直接访问

iCTRL README 的可见性表格（原文）：

```text
| 🔒 This device only (default) | apps on the phone, a computer over USB | nowhere |
```

也就是说默认可见性**已经允许 USB**，只是不允许 LAN。所以：

```text
PC → usbmuxd(127.0.0.1:27015) → 设备端口 8200 → runner
```

## 步骤

### 1) 起转发

```bash
# pymobiledevice3（Windows 上如果 HOME 不可写，先把它指到可写目录）
export USERPROFILE='D:\phone'
export HOME='/d/phone'
python -m pymobiledevice3 usbmux forward 8200 8200
```

等价的经典工具是 `iproxy 8200 8200`（libimobiledevice）。

验证本地端口已监听：

```powershell
netstat -ano | findstr ":8200"
```

### 2) 用官方客户端配对

```bash
curl -L -o ictrl_rpc.py https://raw.githubusercontent.com/OpenMinis/iCTRL/main/Scripts/ictrl_rpc.py
python scripts/patch_ictrl_rpc_for_windows.py ictrl_rpc.py     # Windows 必需

python ictrl_rpc.py --host 127.0.0.1:8200 pair --name pc
python ictrl_rpc.py --host 127.0.0.1:8200 call device_info
python ictrl_rpc.py --host 127.0.0.1:8200 shot out.jpg
```

配对时手机会弹通知，点允许。配对成功后密钥缓存在 `~/.ictrl/token.json`（按设备 id 存，一台手机配一次即可，USB/LAN/近场通用）。

协议要点（来自 README）：

- 请求信封只用 **HMAC-SHA256**，X25519 只用于 LAN 配对的 A 模式；
- **USB / localhost 配对**发送 `{"client_name":"…","plain":true}`，服务端返回 `K` 明文密钥，走 B 模式；
- `GET /whoami` 拿设备稳定 id，`GET /schema` 拿方法表，`GET /skill` 拿 <15K 字操作手册。

### 3) 直接 curl 调试（可选）

```bash
curl -s http://127.0.0.1:8200/schema | head
```

如果这里返回 `Empty reply from server`，先排查是不是设备已经掉线（见下节）。

---

## 本轮实测状态（未完成）

```text
usbmux forward 8200 8200        → 127.0.0.1:8200 正常 LISTENING（pid 已验证）
curl http://127.0.0.1:8200/schema → Empty reply from server
ictrl_rpc.py call device_info   → http.client.RemoteDisconnected: Remote end closed connection without response
pymobiledevice3 … get-lockstate → ERROR Device is not connected
usbmux list                     → []
```

对照测试（同时转发 lockdown 端口 62078）也拿不到响应，结合 `usbmux list` 变空可以确认：**设备在验证阶段从 USB 掉线了**，与 iCTRL 无关。重新插线 + 解锁后，上述命令应当可以直接跑通；截至本文提交时这一步尚未复测。

> 如果你复测成功，欢迎在 issue 里补一条结果（设备型号 / iOS 版本 / 是否开了 Remote Access）。

---

## Windows 客户端补丁说明

官方 `ictrl_rpc.py` 在 Windows 上启动即崩：

```text
AttributeError: module 'os' has no attribute 'uname'
```

原因是 `--name` 的默认值用了 `os.uname().nodename`。补丁脚本注入：

```python
if not hasattr(os, "uname"):
    import socket as _socket, types as _types
    os.uname = lambda: _types.SimpleNamespace(
        nodename=_socket.gethostname(), sysname="Windows", machine="x86_64"
    )
```

> 踩坑提醒：**不要**用 `platform.node()` 兜底——它内部会调用 `os.uname()`，直接无限递归（本次踩过，栈很快就爆了）。

---

## 备选：走 LAN

如果不想插线：

1. 长按手机上的 `🟢 iCTRL Server Ready` 通知 → 🌐 `Enable Remote Access`；
2. 手机与 PC 在同一 Wi-Fi；
3. `python ictrl_rpc.py scan` 发现设备，或 `--host <手机IP>:8200`；
4. 首次配对走 A 模式（X25519 密钥交换），手机会弹窗确认。

注意：首次连 LAN 时 iOS 会要求「本地网络」权限，拒绝的话发现/连接都会失败。

---

回到 [README](../README.md)
