# OpenJioSTB-Systemless

100% systemless **Magisk-based** JioSTB workbench for Android 11 Amlogic STBs (`JMS` & `JHS` series).

- **Zero `/system` or `super` modifications:** `dm-verity` (`vbmeta`) stays untouched; all customizations run systemlessly via Magisk modules in `/data/adb/modules/`.
- **Zero hardcoding:** Network adapter, active A/B slot (`ro.boot.slot_suffix`), block devices (`/dev/block/by-name/`), and `modules/*.zip` are discovered dynamically at runtime.
- **License:** [PolyForm Strict 1.0.0](LICENSE.md) (noncommercial use only).

## Before You Start (What You Need)

1. **A Windows 10/11 PC** with an **Ethernet port** (or USB-to-Ethernet adapter).
2. **An Ethernet (LAN) cable** connecting your Jio STB directly to your PC's Ethernet port.
3. **Python 3.10 or newer** installed on Windows (make sure **"Add Python to PATH"** is checked during installation).
4. **ADB (`adb.exe`)** — either install Android Platform Tools and add it to `PATH`, or place `adb.exe` (and its DLLs) inside `assets/bin/`.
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
2. Click **`Run Stage 2`** (**Backup Stock Boot**) — saves your STB's original `boot` image safely into `backups/<model>_<serial>/` on your PC. **Do not skip this** — it is your safety net.
3. Click **`Run Stage 3`** (**Patch & Flash Magisk**) — patches your backed-up boot image on the STB and flashes Magisk. *(Your STB will reboot with Magisk root active; wait for it to boot up, then click **`Connect`** → **`Probe`** again and confirm **Magisk** shows as installed.)*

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

## If Something Goes Wrong (Recovery)
- **Stuck on boot / bad module?** Click **`Disable All Modules`** in the **Recovery** panel (or let `jio_bootloop_protector` auto-disable them after 3 failed boots).
- **Want to go back to stock boot?** Click **`Restore Stock Boot`** to flash back the original `boot` image saved in Stage 2.

---

## Technical Overview

1. **MicroACS (`JMS` / `JHS`)** — Auto-configures static Ethernet IP (`192.168.10.1`), runs DHCP, DNS, SNTP (`123`), HTTP (`80`), and TLS (`443`, `7443`, `7547`, `8443`, `9443`) to unlock ADB `:5555` (`Housekeeping-PoC` for `JMS`; pure-Python `eMudhra` P-384 for `JHS`).
2. **Stage 1 — Bootloader Unlock & Permissive** — Unlocks bootloader (`lock=10100000`), sets `EnableSelinux=permissive` and `otg_device=1` via `CVE-2024-31317` + `bootenv.jar`.
3. **Stage 2 — Backup Stock Boot** — Uses `rootshell2.jar` (or `su`) to back up strictly `boot<slot>.img` to `backups/<model>_<serial>/` (`vbmeta`/`vbmeta_system`/`dtbo` untouched).
4. **Stage 3 — Headless Magisk Root** — Patches this device's own `boot<slot>.img` on-device via `Magisk` `boot_patch.sh` (`KEEPVERITY=true`), flashes with MD5 readback verification, and installs Magisk Manager.
5. **Stage 4 — Dynamic Magisk Modules** — Scans `modules/*.zip`, lets you pick which modules to install, and installs them via `magisk --install-module`.
6. **Recovery Tools** — One-click **Disable All Modules** (`magisk --remove-modules`) or **Restore Stock Boot** from your per-device backup.
