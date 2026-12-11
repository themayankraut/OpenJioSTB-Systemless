# OpenJioSTB-Systemless

100% systemless **Magisk-based** JioSTB workbench for Android 11 Amlogic STBs (`JMS` & `JHS` series).

- **Zero `/system` or `super` modifications:** `dm-verity` (`vbmeta`) stays untouched; all customizations run systemlessly via Magisk modules in `/data/adb/modules/`.
- **Zero hardcoding:** Network adapter, active A/B slot (`ro.boot.slot_suffix`), block devices (`/dev/block/by-name/`), and `modules/*.zip` are discovered dynamically at runtime.
- **License:** [PolyForm Strict 1.0.0](LICENSE.md) (noncommercial use only).

> **Important Note on `JHS` Series:** `JHS` (`eMudhra P-384` TR-069 unlock) is implemented in MicroACS, **but `JHS` series STBs have not been explicitly tested on hardware yet.** If you test on a `JHS` STB or run into any issue, please open a GitHub Issue or message **`themayankraut`** on Discord.

## Before You Start (What You Need)

1. **A Windows 10/11 PC** with an **Ethernet port** (or USB-to-Ethernet adapter).
2. **An Ethernet (LAN) cable** connecting your Jio STB directly to your PC's Ethernet port.
3. **Python 3.10 or newer** installed on Windows (make sure **"Add Python to PATH"** is checked during installation).
4. **ADB & Fastboot (`adb.exe`, `fastboot.exe`)** — **already pre-bundled** inside `assets/bin/` (no separate Platform Tools download needed).
5. *(Optional)* **Google Apps (GApps):** Download `MindTheGapps-11.0.0-arm-ATV-Magisk.zip` from the **GitHub Releases** page and drop it into the `modules/` folder (it is >100 MB, so GitHub doesn't store it in the main repo).

---

## Step-by-Step Usage Guide

### Step 1: Open the Toolkit
1. Download/extract this repository folder.
2. Double-click **`start_toolkit.bat`**.
3. Click **Yes** when Windows asks for Administrator permission (needed so your PC can talk to the STB over Ethernet).
4. First-time launch will automatically install required Python packages and open the WebUI in your browser at `http://127.0.0.1:8766`.

### Step 2: Unlock ADB Over Ethernet (MicroACS)
1. Plug one end of the Ethernet cable into your **PC** and the other end into your **Jio STB**.
2. In the **TR-069 MicroACS** panel on the left:
   - Choose your STB series: **`JMS (Housekeeping-PoC)`** or **`JHS (eMudhra P-384)`**.
   - Keep **PC IP** as `192.168.10.1` and **STB IP** as `192.168.10.2`.
3. Click **`Start MicroACS`**.
4. **Power on** (or unplug and replug the power cable of) your Jio STB.
5. Watch the **Console Log** on the right. Wait ~30–90 seconds until you see the STB get `192.168.10.2` and ADB unlock.
6. In the top bar, click **`Connect`** (with `192.168.10.2:5555` entered) and then **`Probe`**. You should see your STB's **Model / Build** and **Serial / Slot** appear under **Device State**.
7. *(Optional)* Once ADB is connected, you can click **`Stop`** on MicroACS if you no longer need it.

### Step 3: Unlock Bootloader & Root with Magisk
Run the first three stages in order from the **Systemless Pipeline** panel (wait for each stage to finish in the Console Log before starting the next):

1. Click **`Run Stage 1`** (**Unlock & Permissive**) — unlocks the bootloader and enables SELinux permissive + USB OTG. *(Your STB will reboot; wait ~30 seconds, then click **`Connect`** → **`Probe`** again.)*
2. Click **`Run Stage 2`** (**Backup Stock Boot**) — saves your STB's original `boot<slot>.img` (plus stock `bootup.bmp` and `logo.img`) safely into `backups/<model>_<serial>/` on your PC. **Do not skip this** — it is used for both adaptive bootlogo matching and **Full Stock Revert**.
3. Click **`Run Stage 3`** (**Patch & Flash Magisk**) — patches your backed-up boot image on the STB headlessly (`KEEPVERITY=true`), flashes it with MD5 readback verification, populates `/data/adb/magisk/` headlessly, installs Magisk Manager, and flashes the stock-matched (`16bpp`/`24bpp`) bootlogo. *(Your STB will reboot with Magisk root active; wait for it to boot up, then click **`Connect`** → **`Probe`** again and confirm **Magisk** shows as installed.)*

### Step 4: Install Your Modules
1. On the right panel under **Magisk Modules (`modules/*.zip`)**, check the modules you want (or click **`All`**):
   - **`jio_bootloop_protector`** *(Recommended)* — automatically disables modules if the STB fails to boot 3 times.
   - **`jio_stb_core`** — Monet Launcher, custom bootanimation, muted bootvideo, OTA blocklist, and bloatware hiding.
   - **`jio_assistant_mic`** — Google Assistant + voice remote mic support.
   - **`jio_files_documentsui`** — Material Files & Android file picker.
   - **`jio_dolby_vision_atmos`** — Dolby Vision & Atmos MS12 audio processing.
   - **`jio_bt_hires_codecs`** — Hi-Res Bluetooth audio codecs.
   - **`jio_packageinstaller_fix`** — Package Installer fix for sideloading APKs.
   - **`jio_remote_remapper`** — Remote button remapper.
   - **`MindTheGapps-11.0.0-arm-ATV-Magisk`** *(if downloaded)* — Play Store & Google TV services (`SetupWraith` stripped).
2. Click **`Run Stage 4`** (**Install Selected Modules**).
3. Wait for all modules to install and let the STB reboot.

### Step 5: *(Optional)* Install Extra Apps
- Use the **Install Custom APK** panel at any time when connected via ADB: click **Choose File**, select any `.apk`, and click **`Install APK`**.

---

## What Each Module Provides (Full Transparency)

| Module | What It Actually Does |
|---|---|
| **`jio_bootloop_protector`** *(Recommended)* | Counts consecutive boot attempts in `post-fs-data.sh`; if `sys.boot_completed=1` isn't reached within 90s for 3 boots in a row, it automatically creates `disable` flags on all other modules and reboots safely. |
| **`jio_stb_core`** | Installs official `Klevico/Monet-Launcher` (`v1.1.6`) and sets it as default HOME; overlays custom `1920x1080 @ 30fps` `bootanimation.zip` + patched `libbootanimation.so`; mutes stock `bootvideo`; blocks Jio OTA/telemetry domains via `hosts`; hides 24 Jio systemless priv-apps via `.replace`; sets `service.adb.tcp.port=5555` + `ro.control_privapp_permissions=disable`. *(Note: a ~0.5s flash of stock animation may appear before Magisk's `post-fs-data` mounts the overlay.)* |
| **`jio_remote_remapper`** | Runs `hotkeys_daemon.sh` + an on-device **BusyBox WebUI (`http://<STB_IP>:8080`)** with keylayout profiles. Supports **Triple-Tap to Map** on the TV remote AND live remapping from a browser. |
| **`jio_assistant_mic`** | Systemless Google Assistant (`Katniss`), `GoogleTTS`, headless `AtvRemoteService` backend (no launcher icon), and 10 STB remote mic keylayout (`.kl`) profiles. |
| **`jio_files_documentsui`** | Installs Material Files + Android `DocumentsUI` SAF file picker backend + priv-app permissions XML. |
| **`jio_dolby_vision_atmos`** | Systemless Dolby Vision `media_codecs.xml` decoders, Amlogic/Dolby props, and sysfs tuning. **Prime-safe:** intentionally omits `libdolbyms12.so` / MS12 overrides (which mute Amazon Prime audio) and includes **no eFuse bypass**. |
| **`jio_bt_hires_codecs`** | Disables hardware A2DP DSP offload (`persist.bluetooth.a2dp_offload.disabled=true`) to force Android Fluoride software encoding, unlocking **Sony LDAC** (auto quality + ABR), **Qualcomm aptX / aptX-HD**, and **AAC** with `4096` BT ring buffers. |
| **`jio_packageinstaller_fix`** | Systemless `PackageInstaller` with Jio's artificial `mSuppressAppInstall` restriction removed so APKs install cleanly from file managers and storage. |
| **`MindTheGapps-11.0.0-arm-ATV-Magisk`** *(GitHub Releases)* | LineageOS `MindTheGapps-11.0.0-arm-ATV` repacked as a Magisk module with **`SetupWraithPrebuilt` stripped** so it never hijacks boot into Google Setup Wizard. |

---

## Remote Button Remapping (`jio_remote_remapper`)

You have **two ways** to remap your Jio remote shortcut buttons (YouTube, Prime, Netflix, Hotstar, Profile/Apps, JioTV/EPG, Help, Record, Color keys, `F8`–`F12`):

### Method 1: Triple-Tap to Map (Directly on TV)
1. Rapidly press any supported remote shortcut button **3 times within 600 ms**.
2. The STB automatically opens the **All Apps** screen.
3. Click any installed app — it is saved permanently to `/data/adb/hotkeys.conf` (systemless) and launches right away on future single presses.

### Method 2: On-Device WebUI (`http://<STB_IP>:8080`)
1. Connect your phone or PC to the same Wi-Fi/Ethernet network as the STB.
2. Open **`http://<STB_IP>:8080`** (or `http://localhost:8080` on the STB) in a browser.
3. Press any remote button to see the detected key code live, then pick the target app from the WebUI.

---

## Recovery & Manual Reboot Modes

- **Stuck on boot / bad module?** Click **`Disable All Modules`** (`magisk --remove-modules`) in the **Recovery & Reboot Modes** panel (or let `jio_bootloop_protector` auto-disable them after 3 failed boots).
- **Want to go back to 100% stock?** Click **`Full Stock Revert`** — this removes all Magisk modules and `/data/adb` state, uninstalls Magisk Manager, re-enables Jio setup apps, restores your backed-up `bootup.bmp` and `logo.img`, flashes your backed-up `boot<slot>.img` with MD5 verification, and reboots.
- **Manual Reboot Modes:** Use **Reboot Normal**, **Recovery**, **Fastbootd**, or **Bootloader** from the **Recovery & Reboot Modes** panel (works for both ADB and Fastboot devices).

---

## Technical Overview

1. **MicroACS (`JMS` / `JHS`)** — Auto-configures static Ethernet IP (`192.168.10.1`), runs DHCP, DNS, SNTP (`123`), HTTP (`80`), and TLS (`443`, `7443`, `7547`, `8443`, `9443`) to unlock ADB `:5555` (`Housekeeping-PoC` for `JMS`; pure-Python `eMudhra` P-384 for `JHS`).
2. **Stage 1 — Bootloader Unlock & Permissive** — Unlocks bootloader (`lock=10100000`), sets `EnableSelinux=permissive` and `otg_device=1` via `CVE-2024-31317` + `bootenv.jar`.
3. **Stage 2 — Backup Stock Boot & Logo** — Uses `rootshell2.jar` (or `su`) to back up `boot<slot>.img`, `bootup.bmp`, and `logo.img` to `backups/<model>_<serial>/` (`vbmeta`/`vbmeta_system`/`dtbo` untouched).
4. **Stage 3 — Headless Magisk Root & Stock-Matched Bootlogo** — Patches this device's own `boot<slot>.img` on-device via `Magisk` `boot_patch.sh` (`KEEPVERITY=true`), flashes with MD5 readback verification, populates `/data/adb/magisk/` headlessly, installs Magisk Manager, and flashes a `16bpp`/`24bpp`-matched `bootup.bmp` + `logo.img`.
5. **Stage 4 — Dynamic Magisk Modules** — Scans `modules/*.zip`, lets you pick which modules to install, and installs them via `magisk --install-module`.
6. **Recovery & Reboot Tools** — One-click **Disable All Modules**, **Full Stock Revert**, and **Manual Reboot Modes**.

---

## Issues & Support
- Open an issue on [GitHub Issues](https://github.com/themayankraut/OpenJioSTB-Systemless/issues) or message **`themayankraut`** on Discord.
