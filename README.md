# OpenJioSTB-Systemless

100% systemless **Magisk-based** JioSTB workbench for Android 11 Amlogic STBs (`JMS` & `JHS` series).

- **Zero `/system` or `super` modifications:** `dm-verity` (`vbmeta`) stays untouched; all customizations run systemlessly via Magisk modules in `/data/adb/modules/`.
- **Zero hardcoding:** Network adapter, active A/B slot (`ro.boot.slot_suffix`), block devices (`/dev/block/by-name/`), and `modules/*.zip` are discovered dynamically at runtime.
- **License:** [PolyForm Strict 1.0.0](LICENSE.md) (noncommercial use only).

## Workflow

1. **MicroACS (`JMS` / `JHS`)** — Auto-configures static Ethernet IP (`192.168.10.1`), runs DHCP, DNS, SNTP (`123`), HTTP (`80`), and TLS (`443`, `7443`, `7547`, `8443`, `9443`) to unlock ADB `:5555` (`Housekeeping-PoC` for `JMS`; pure-Python `eMudhra` P-384 for `JHS`).
2. **Stage 1 — Bootloader Unlock & Permissive** — Unlocks bootloader (`lock=10100000`), sets `EnableSelinux=permissive` and `otg_device=1` via `CVE-2024-31317` + `bootenv.jar`.
3. **Stage 2 — Backup Stock Boot** — Uses `rootshell2.jar` (or `su`) to back up strictly `boot<slot>.img` to `backups/<model>_<serial>/` (`vbmeta`/`vbmeta_system`/`dtbo` untouched).
4. **Stage 3 — Headless Magisk Root** — Patches this device's own `boot<slot>.img` on-device via `Magisk` `boot_patch.sh` (`KEEPVERITY=true`), flashes with MD5 readback verification, and installs Magisk Manager.
5. **Stage 4 — Dynamic Magisk Modules** — Scans `modules/*.zip`, lets you pick which modules to install (`jio_bootloop_protector`, `jio_stb_core`, `jio_assistant_mic`, `jio_files_documentsui`, `jio_bt_hires_codecs`, `jio_dolby_vision_atmos`, `jio_packageinstaller_fix`, `jio_remote_remapper`, `MindTheGapps`), and installs them via `magisk --install-module`.
6. **Recovery Tools** — One-click **Disable All Modules** (`magisk --remove-modules`) or **Restore Stock Boot** from your per-device backup.

## Requirements

- Windows 10/11 with Administrator privileges (for DHCP/DNS/NTP/TLS ports and static Ethernet IP)
- Python 3.10+ (`requirements.txt`: `cryptography`, `Pillow`)
- Android Platform Tools (`adb` in `PATH` or `assets/bin/adb.exe`)
- **GApps (Optional, >100 MB):** Download `MindTheGapps-11.0.0-arm-ATV-Magisk.zip` from the **GitHub Releases** page and place it in `modules/` (ignored by git due to GitHub's 100 MB file limit; auto-detected by Stage 4).

Run `start_toolkit.bat` to launch the WebUI at `http://127.0.0.1:8766`.
