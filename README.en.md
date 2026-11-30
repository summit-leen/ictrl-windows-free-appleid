# Install iCTRL on iPhone from Windows with a free Apple ID (verified recipe)

> iPhone 14 Pro · iOS 17.4.1 · Windows 11 · **no paid developer account** · no jailbreak · no Mac
>
> Goal: sideload [OpenMinis/iCTRL](https://github.com/OpenMinis/iCTRL)'s `iCTRLUITests-Runner` onto an iPhone so that apps on the phone (e.g. your own client) can drive the device over `ictrl://` + `127.0.0.1:8200`.

This is a full record of one session (2026-11-30) that went **from zero to working**: the three dead ends, the path that finally worked, and **every error message encountered, verbatim, with its fix**. Everything below was verified on real hardware; anything unverified is labelled as such.

中文版：[README.md](README.md) · 详细文档（中文）：[`docs/`](docs/)

---

## TL;DR

```text
Free Apple ID + Windows = iloader >= 2.4.0   (NOT Sideloadly, NOT SideStore, NOT Apparition)
Two traps you must know:
  1. Anisette server: the default mac-ani.jkcoxson.com is unreachable on many networks
     -> switch to ani.iloader.app
  2. The official IPA is broken: the nested .xctest has the SAME bundle id as the host app
     -> rename it and repack
```

Three actions that produce a working install:

1. Sign in with **iloader 2.4.3** (Settings → Anisette Server → `iloader`).
2. Fix the official IPA with [`scripts/patch_xctest_bundle_id.py`](scripts/patch_xctest_bundle_id.py) → `iCTRLUITests-Runner-patched.ipa`.
3. iloader → `Import IPA` → install; launch the runner **from the home-screen icon** (or the iCTRL app's *Start Server*). When the notification `🟢 iCTRL Server Ready` appears, you are done.

---

## Environment (as tested)

| Item | Value |
| --- | --- |
| Device | iPhone 14 Pro (`iPhone15,2`) |
| iOS | **17.4.1 (21E236)** |
| Passcode | set (this breaks the CLI way of enabling Developer Mode, see below) |
| Developer Mode | enabled (Settings → Privacy & Security → Developer Mode) |
| Apple ID | free personal account (a paid developer account is **not** required) |
| PC | Windows 11; non-elevated shell by default, but `ConsentPromptBehaviorAdmin=0` (so `Start-Process -Verb RunAs` self-elevates silently) |
| Tool | [iloader](https://github.com/nab138/iloader) **2.4.3** (Windows x64) |

Prerequisites:

- The iPhone is on USB and visible to the PC (`Apple Mobile Device Service` running, `127.0.0.1:27015` listening, `usbmux` shows the device).
- **Developer Mode is on.** After an iOS reboot the USB data channel stays closed **until the first unlock** — every tool reports "device not found" until you unlock.
- Tap **Trust** on the phone when asked.

---

## Three dead ends (don't repeat them)

### 1. Sideloadly — all three anisette providers dead, then HTTP 503

```text
Sideloading failed!
Fake2 Anisette not available; iTunes Anisette not available;
Remote Anisette is not available for you; Cannot continue!
```

- **Remote Anisette** is Patreon-only.
- **iTunes Anisette** needs `AOSKit.dll`. iTunes 12.13.9 (2026) **no longer ships** Apple Application Support: `iTunes64Setup.exe` contains only `iTunes64.msi`, `AppleMobileDeviceSupport64.msi`, `SetupAdmin.exe`. Installing the new iCloud does place `AOSKit.dll` under `Common Files\Apple\Internet Services\`, yet Sideloadly still reports iTunes Anisette unavailable.
- **Local Anisette** — Sideloadly itself warns: *"this method will likely NOT work at the moment: it reports a Windows device identity, which Apple currently rejects"*.
- With Fake2 finally provisioned, sign-in was still refused:

```text
Install failed: Apple's login server refused the request (HTTP 503).
Please wait at least 10 minutes before retrying.
```

Root cause (found by third parties): since 2026-10-22 Apple's edge filters sign-in requests by `Content-Type` — `text/x-xml-plist` gets **403** on `gsd.apple.com` and **503** on `gsa.apple.com`, while `text/xml` passes. A sibling error `-80046` means the free-account Xcode token request didn't declare a Mac. Tools that were fixed at the time: Apparition ≥ 0.4.3, xtool ≥ 1.24, **iloader ≥ 2.4.0**, iPASide ≥ 1.2.13, atvloadly ≥ 0.8.1. **Sideloadly / SideStore / AltStore had no fixed build**, and retrying risks rate-limiting or locking the account.

### 2. Apparition — a free Apple ID on Windows requires a Mac

Its README table literally lists *"🔧 Pair with a Mac running Apparition"* for free-Apple-ID sign-in on Windows/Linux, and `docs/ANISETTE.md` says 1.x dropped the built-in Android anisette (only macOS anisette, a macOS 26 VM, or a third-party anisette server remain). The Docker route (`selfhost/anisette`, listening on `localhost:6970`) needs docker — not installed here.

> FYI: 0.4.3 is the last build with a built-in anisette, but it is a Tauri GUI binary that also failed to start under MSYS (`api-ms-win-core-winrt-error-l1-1-0.dll` missing), so no usable CLI.

### 3. "The official docs say to use SideStore"

True for older iLoader releases. **Latest iloader signs and installs an IPA by itself**, so SideStore is not needed — and a free account allows only **3** sideloaded apps, so skipping it buys you a slot.

---

## The path that works

### Step 0 · Verify the link

Open iloader; the `DEVICES` card must list your iPhone with `USB`. **Click the device card** so it shows the `Selected` badge — otherwise `Import IPA` fails with `You must select a device!`.

### Step 1 · Install iloader

Download `iloader-windows-x64.exe` from the [nab138/iloader releases](https://github.com/nab138/iloader/releases) (NSIS self-extractor, installs to `%LOCALAPPDATA%\iloader\iloader.exe`).

> Trap: running the installer from MSYS/Git-Bash with `TEMP=/tmp` fails with
> `NSIS Error: Error writing temporary file. Make sure your temp folder is valid.`
> Run it from PowerShell with `$env:TEMP = "$env:LOCALAPPDATA\Temp"`.

### Step 2 · Switch the anisette server, then sign in

In the **SETTINGS** card at the bottom:

1. `Anisette Server:` → change `Jkcoxson` to **`iloader`** (= `ani.iloader.app`).
2. Click `Reset Anisette State` → `Confirm` (`No anisette state to reset` is normal).
3. Enter Apple ID + password (`Save Credentials` optional) → `Login`.

Success looks like `LOGGED IN AS <your Apple ID>`, and the log (`%APPDATA%\me.nabdev.iloader\logs\iloader.<date>.log`) shows:

```text
Sending initial login request
Selected SRP protocol: s2k, iterations: 20854
Server proof verified
Successfully logged in to Apple ID
Acquired encrypted token for com.apple.gs.xcode.auth
Created developer session
Built sideloader
```

**No 2FA code was requested** in this run.

### Step 3 · Patch the official IPA

```bash
python scripts/patch_xctest_bundle_id.py iCTRLUITests-Runner.ipa
# -> iCTRLUITests-Runner-patched.ipa
```

What it fixes — in the official `v1.98.16`:

| File | `CFBundleIdentifier` |
| --- | --- |
| `Payload/iCTRLUITests-Runner.app/Info.plist` | `com.openminis.ictrl.uitests.xctrunner` |
| `Payload/iCTRLUITests-Runner.app/PlugIns/iCTRLUITests.xctest/Info.plist` | `com.openminis.ictrl.uitests.xctrunner` (**identical**) |

Apple requires a nested bundle id to be prefixed by the host id, so iloader's preflight rejects it:

```text
Invalid bundle: Extension iCTRLUITests is not part of the main app bundle identifier: com.openminis.ictrl.uitests.xctrunner
```

The script renames the nested bundle to `<host-id>.iCTRLUITests` and adds the missing `CFBundleVersion` / `CFBundleShortVersionString`.

**Don't** try to bypass this with `Ad-hoc sign`: a runner needs a valid development provisioning profile, otherwise it installs but never starts.

### Step 4 · Install

iloader → `Import IPA` → the patched file. The log walks through:

```text
Requesting new certificate
Successfully obtained certificate
PostflightingApplication
SandboxingApplication
GeneratingApplicationMap
InstallComplete
Status: Complete
```

iloader appends your **free-team suffix** to the host id; on this device it became:

```text
com.openminis.ictrl.uitests.xctrunner.DY43L93W2T
```

(check with `pymobiledevice3 developer core-device list-apps`)

### Step 5 · Start the runner

Do **not** use `launch-application`:

```text
Failed to invoke com.apple.coredevice.feature.launchapplication: The application failed to launch. (code 10002)
```

Tap the `iCTRLUITests-Runner` icon on the home screen, or install the optional `iCTRL.ipa` companion and press *Start Server*. A green `🟢 iCTRL Server Ready` notification appears; long-press it for:

- 🌐 `Enable Remote Access` (bind to LAN on port 8200)
- 🛑 `Stop server`

> Visibility table in the README: the default `🔒 This device only` already permits **apps on the phone + a computer over USB**. So USB access works without Remote Access. Note `ictrl://stop` cannot stop the server.

### Step 6 · Verify

On the phone: any app whose `canOpenURL("ictrl://")` flips from `false` to `true`, or your own client talking JSON-RPC to `127.0.0.1:8200`. In this session a custom client (`com.wsw.dsh-ios`, whose Info.plist lists `LSApplicationQueriesSchemes = ["ictrl"]`) **worked immediately after install**, with no extra configuration.

From the PC: see [`docs/05-pc-side-usb.md`](docs/05-pc-side-usb.md) (Chinese).

---

## Error cheat sheet

| Verbatim message | Real cause | Fix |
| --- | --- | --- |
| `Fake2 Anisette not available; iTunes Anisette not available; Remote Anisette is not available for you` | all three Sideloadly anisette providers unusable | switch to iloader ≥ 2.4.0 |
| `Install failed: Apple's login server refused the request (HTTP 503)` | Apple filters legacy sign-in clients by `Content-Type` | use a fixed tool (iloader ≥ 2.4.0); don't retry blindly |
| `Local Anisette problem: … this method will likely NOT work at the moment` | Apple rejects Windows device identities | don't pick Local |
| `Invalid bundle: Extension iCTRLUITests is not part of the main app bundle identifier` | nested `.xctest` shares the host bundle id | `scripts/patch_xctest_bundle_id.py` |
| `The application failed to launch. (code 10002)` | XCTest runners can't be launched via CoreDevice | launch from the home screen / iCTRL app |
| `error sending request for url (https://gsa.apple.com/grandlslam/GsService2/lookup)` | DNS resolves `gsa.apple.com` to a dead IP (here `17.32.194.2`) | pin a working IP in `hosts`, then `ipconfig /flushdns` |
| `Failed to get anisette data for login` → `Failed to provision` → `Failed to connect to provisioning socket` → `deadline has elapsed` | anisette goes to `wss://mac-ani.jkcoxson.com/v3/provisioning_session`, throttled on this network | Settings → Anisette Server → `iloader` |
| `NSIS Error: Error writing temporary file` | MSYS `TEMP=/tmp` | run from PowerShell with a real `$env:TEMP` |
| `Device is not connected` / empty `usbmux` list | USB data path closed before first unlock after reboot, or a loose cable | unlock, trust, replug |
| `iCloud64.msi` returns `1603` (`RuniCloudUpgrade` → `2147483647`) | missing 32-bit AAS / Bonjour | install `AppleApplicationSupport.msi` (32) + `Bonjour64.msi` first; `3010` means success-with-reboot |

Full table with grouped sections: [`docs/04-troubleshooting.md`](docs/04-troubleshooting.md) (Chinese).

---

## Four things to know after it works

1. **Never turn Developer Mode off.** Development-signed apps won't open without it, and the PC-side screen/touch path (DDI + CoreDevice) dies with it.
2. **Free certificates expire in 7 days.** Re-run `Import IPA` with the same patched file to re-sign; no need to recreate the account.
3. **A free account allows 3 sideloaded apps.** Runner only? Plenty of room.
4. **DDI** (Developer Disk Image) is required for the XCTest runner. iloader handles it during install; if you also use `pymobiledevice3`'s CoreDevice features, keep Developer Mode on and mount the DDI from the host.

---

## Scripts

| Script | Purpose |
| --- | --- |
| `scripts/patch_xctest_bundle_id.py` | Rename nested `.xctest`/`.appex` bundle ids to `<host-id>.<name>` and fill in version keys; supports `--dry-run`. Verified against the official v1.98.16 IPA. |
| `scripts/patch_ictrl_rpc_for_windows.py` | Make OpenMinis' official `ictrl_rpc.py` run on Windows (it calls `os.uname()`); injects a shim. Do **not** use `platform.node()` as a fallback — it calls `os.uname()` and recurses forever. |

---

## Disclaimer

- iCTRL declares itself for testing and research only. Sideloading, signing and device-policy changes are your responsibility under Apple's terms and local law.
- This repo contains **no credentials, UDIDs, serial numbers or device names** — identifiers in examples are redacted.
- The 7-day certificate, the 3-app limit and the `Content-Type` filtering are Apple-side policies and may change at any time.
- No patched IPA binary is redistributed: it is a third-party artifact. Use the script to regenerate it (1,675,974 bytes).

## License

MIT
