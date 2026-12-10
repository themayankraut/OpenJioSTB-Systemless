import hashlib
import pathlib
import tempfile
import time
import zipfile
from typing import Callable, Dict, List, Optional

from .adb_tools import (
    adb_connect,
    adb_devices,
    adb_push_with_progress,
    adb_shell,
    probe_device,
    root_shell,
    run,
    run_bootenv_cve,
)


class ToolkitConfig:
    def __init__(self, root_dir: pathlib.Path):
        self.root_dir = root_dir
        self.assets_dir = root_dir / "assets"
        self.modules_dir = root_dir / "modules"
        self.backups_dir = root_dir / "backups"
        self.work_dir = root_dir / "work"
        self.ota_dir = root_dir / "ota"
        self.bootenv_jar = self.assets_dir / "bootenv.jar"
        self.rootshell_jar = self.assets_dir / "rootshell2.jar"
        self.magisk_apk = self.assets_dir / "Magisk.apk"
        for d in (self.modules_dir, self.backups_dir, self.work_dir, self.ota_dir):
            d.mkdir(parents=True, exist_ok=True)


def _md5_file(path: pathlib.Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _backup_key(info: dict) -> str:
    model = str(info.get("MODEL", "STB")).replace(" ", "_")
    sn = str(info.get("SERIAL", "UNKNOWN")).replace(" ", "_")
    disp = str(info.get("DISPLAY_ID", "")).replace(" ", "_").replace("/", "_")
    return f"{model}_{sn}_{disp}".strip("_")


def _wait_device(serial: str, log: Callable[[str], None], timeout_s: int = 120) -> str:
    deadline = time.time() + timeout_s
    warned_unauth = False
    while time.time() < deadline:
        if ":" in serial:
            adb_connect(serial)
        rc, out, _ = run(["adb", "-s", serial, "get-state"], timeout=8)
        if rc == 0 and out.strip() == "device":
            rc2, boot_ok, _ = adb_shell(serial, "getprop sys.boot_completed", timeout=8)
            if rc2 == 0 and boot_ok.strip() == "1":
                return "device"
        else:
            for d in adb_devices():
                if d["serial"] == serial and d["state"] == "unauthorized":
                    if not warned_unauth:
                        warned_unauth = True
                        log("RSA auth active: click 'Allow USB debugging' on the TV screen...")
                    break
        time.sleep(3)
    for d in adb_devices():
        if d["serial"] == serial and d["state"] == "unauthorized":
            return "unauthorized"
    return "timeout"


def _ensure_root_available(cfg: ToolkitConfig, serial: str, info: dict, log: Callable[[str], None]) -> None:
    if info.get("is_root_adb") or info.get("has_magisk"):
        return
    if info.get("ROOTSHELL") != "1":
        if not cfg.rootshell_jar.exists():
            raise RuntimeError(f"Missing {cfg.rootshell_jar}")
        log("Pushing rootshell2.jar for uid=0 backup/flash access...")
        rc, out, err = run(["adb", "-s", serial, "push", str(cfg.rootshell_jar), "/data/local/tmp/rootshell2.jar"], timeout=20)
        if rc != 0:
            raise RuntimeError(f"Failed to push rootshell2.jar: {err or out}")


def _boot_part_name(info: dict) -> str:
    slot = str(info.get("SLOT", "") or "")
    return f"boot{slot}"


def list_modules(cfg: ToolkitConfig) -> List[Dict[str, object]]:
    """Dynamically discover Magisk module zips in modules/ without hardcoding names."""
    mods: List[Dict[str, object]] = []
    if not cfg.modules_dir.exists():
        return mods
    for zpath in sorted(cfg.modules_dir.glob("*.zip"), key=lambda p: p.name.lower()):
        meta = {
            "filename": zpath.name,
            "size_mb": round(zpath.stat().st_size / (1024 * 1024), 2),
            "id": zpath.stem,
            "name": zpath.stem,
            "version": "",
            "author": "",
            "description": "",
        }
        try:
            with zipfile.ZipFile(zpath, "r") as z:
                prop_name = next((n for n in z.namelist() if n.rstrip("/") == "module.prop"), None)
                if prop_name:
                    raw = z.read(prop_name).decode("utf-8", errors="replace")
                    for line in raw.splitlines():
                        if "=" in line:
                            k, v = line.split("=", 1)
                            k = k.strip()
                            if k in ("id", "name", "version", "author", "description"):
                                meta[k] = v.strip()
        except Exception:
            pass
        mods.append(meta)
    return mods


def stage1_unlock_and_permissive(cfg: ToolkitConfig, serial: str, force_asb: bool, log: Callable[[str], None]) -> dict:
    info = probe_device(serial)
    if not info.get("ok"):
        raise RuntimeError(f"Device {serial} not reachable over ADB.")

    asb = str(info.get("ASB", ""))
    if asb >= "2024-06-01" and not force_asb:
        raise RuntimeError(f"ASB {asb} >= 2024-06-01 (CVE-2024-31317 likely patched). Enable override if needed.")

    if info.get("unlocked") and info.get("permissive"):
        log("Stage 1: Bootloader already unlocked (orange) and SELinux already Permissive.")
        return {"status": "already_ready", "info": info}

    cmds = []
    if not info.get("unlocked"):
        cmds.append("set lock 10100000")
    cmds.append("set EnableSelinux permissive")
    cmds.append("set otg_device 1")

    ok, msg = run_bootenv_cve(serial, cfg.bootenv_jar, cmds, log_fn=log)
    if not ok:
        raise RuntimeError(f"Stage 1 BootEnv failed: {msg}")
    log(f"BootEnv output: {msg}")
    log("Rebooting STB to apply BootEnv (Unlock + Permissive + OTG)...")
    run(["adb", "-s", serial, "reboot"], timeout=15)
    time.sleep(15)
    if _wait_device(serial, log, timeout_s=120) != "device":
        raise RuntimeError("Device did not return authorized on ADB after Stage 1 reboot.")
    after = probe_device(serial)
    if not after.get("permissive"):
        raise RuntimeError(f"SELinux is still {after.get('SELINUX')} after reboot.")
    log(f"Stage 1 complete: unlocked={after.get('unlocked')}, SELinux={after.get('SELINUX')}, UDC={after.get('UDC')}")
    return {"status": "ok", "info": after}


def stage2_backup_boot(cfg: ToolkitConfig, serial: str, log: Callable[[str], None]) -> dict:
    info = probe_device(serial)
    if not info.get("ok"):
        raise RuntimeError(f"Device {serial} not reachable.")
    if not info.get("permissive"):
        raise RuntimeError("SAFETY BLOCK: Stage 2 requires SELinux=Permissive. Run Stage 1 first.")
    if not info.get("unlocked"):
        raise RuntimeError("SAFETY BLOCK: Bootloader must be unlocked (orange) before backing up/patching boot.")

    _ensure_root_available(cfg, serial, info, log)
    part = _boot_part_name(info)
    bak_dir = cfg.backups_dir / _backup_key(info)
    bak_dir.mkdir(parents=True, exist_ok=True)
    dst = bak_dir / f"{part}.img"

    log(f"Backing up strictly {part} from /dev/block/by-name/{part} to {dst} ...")
    dump_cmd = (
        f"dd if=/dev/block/by-name/{part} of=/data/local/tmp/_{part}_bak.img bs=1048576 2>/dev/null && "
        f"chmod 644 /data/local/tmp/_{part}_bak.img && md5sum /data/local/tmp/_{part}_bak.img"
    )
    rc, out, err = root_shell(serial, dump_cmd, timeout=90)
    if rc != 0:
        raise RuntimeError(f"{part} dump failed: {err or out}")
    log(out)

    rc_p, out_p, err_p = run(["adb", "-s", serial, "pull", f"/data/local/tmp/_{part}_bak.img", str(dst)], timeout=120)
    root_shell(serial, f"rm -f /data/local/tmp/_{part}_bak.img", timeout=10)
    if rc_p != 0 or not dst.exists():
        raise RuntimeError(f"Failed to pull {part}.img: {err_p or out_p}")

    head = dst.read_bytes()[:8]
    if head != b"ANDROID!":
        raise RuntimeError(f"Backup {dst.name} missing ANDROID! magic header ({head!r}).")

    md5 = _md5_file(dst)
    log(f"Stage 2 backup verified: {dst.name} ({dst.stat().st_size} bytes, md5={md5})")
    return {"status": "ok", "backup_path": str(dst), "md5": md5, "part": part}


def stage3_patch_and_flash_magisk(cfg: ToolkitConfig, serial: str, log: Callable[[str], None]) -> dict:
    info = probe_device(serial)
    if not info.get("ok"):
        raise RuntimeError(f"Device {serial} not reachable.")
    if not info.get("permissive") or not info.get("unlocked"):
        raise RuntimeError("SAFETY BLOCK: Stage 3 requires unlocked bootloader + SELinux Permissive.")
    if not cfg.magisk_apk.exists():
        raise RuntimeError(f"Missing {cfg.magisk_apk}")

    _ensure_root_available(cfg, serial, info, log)
    part = _boot_part_name(info)
    bak_dir = cfg.backups_dir / _backup_key(info)
    stock_boot = bak_dir / f"{part}.img"
    if not stock_boot.exists() or stock_boot.read_bytes()[:8] != b"ANDROID!":
        raise RuntimeError(f"SAFETY BLOCK: Valid stock backup {stock_boot} not found. Run Stage 2 first.")

    abi = str(info.get("ABI", "armeabi-v7a"))
    lib_abi = "arm64-v8a" if "arm64" in abi else "armeabi-v7a"
    log(f"Patching {part}.img headlessly with Magisk ({lib_abi}, KEEPVERITY=true)...")

    with tempfile.TemporaryDirectory() as td:
        tdir = pathlib.Path(td)
        with zipfile.ZipFile(cfg.magisk_apk, "r") as z:
            for member in z.namelist():
                if member.startswith("assets/") and member.endswith(".sh"):
                    out_p = tdir / pathlib.Path(member).name
                    out_p.write_bytes(z.read(member))
                elif member.startswith(f"lib/{lib_abi}/") and member.endswith(".so"):
                    name = pathlib.Path(member).name
                    if name.startswith("lib") and name.endswith(".so"):
                        bin_name = name[3:-3]
                        (tdir / bin_name).write_bytes(z.read(member))
                elif lib_abi == "arm64-v8a" and member == "lib/armeabi-v7a/libmagisk32.so":
                    (tdir / "magisk32").write_bytes(z.read(member))

        root_shell(serial, "rm -rf /data/local/tmp/_magisk_patch && mkdir -p /data/local/tmp/_magisk_patch", timeout=15)
        for item in tdir.iterdir():
            rc_p, out_p, err_p = run(["adb", "-s", serial, "push", str(item), f"/data/local/tmp/_magisk_patch/{item.name}"], timeout=30)
            if rc_p != 0:
                raise RuntimeError(f"Failed pushing {item.name}: {err_p or out_p}")

        rc_b, out_b = adb_push_with_progress(serial, stock_boot, "/data/local/tmp/_magisk_patch/stock_boot.img", log_fn=log)
        if rc_b != 0:
            raise RuntimeError(f"Failed pushing stock_boot.img: {out_b}")

        patch_cmd = (
            "cd /data/local/tmp/_magisk_patch && chmod 755 * && "
            "KEEPVERITY=true KEEPFORCEENCRYPT=true PATCHVBMETAFLAG=false RECOVERYMODE=false "
            "sh boot_patch.sh /data/local/tmp/_magisk_patch/stock_boot.img"
        )
        rc_m, out_m, err_m = root_shell(serial, patch_cmd, timeout=120)
        log(out_m or err_m)
        if rc_m != 0:
            raise RuntimeError(f"Magisk boot_patch.sh failed (rc={rc_m}): {err_m or out_m}")

        patched_local = bak_dir / f"{part}_magisk.img"
        rc_pull, out_pull, err_pull = run(["adb", "-s", serial, "pull", "/data/local/tmp/_magisk_patch/new-boot.img", str(patched_local)], timeout=90)
        if rc_pull != 0 or not patched_local.exists() or patched_local.read_bytes()[:8] != b"ANDROID!":
            raise RuntimeError(f"Failed pulling valid new-boot.img: {err_pull or out_pull}")

        want_md5 = _md5_file(patched_local)
        log(f"Flashing {part} with MD5 readback verify (want={want_md5})...")
        flash_cmd = (
            f"dd if=/data/local/tmp/_magisk_patch/new-boot.img of=/dev/block/by-name/{part} bs=4096 conv=fsync 2>/dev/null && sync && "
            f"got=$(dd if=/dev/block/by-name/{part} bs=1 count={patched_local.stat().st_size} 2>/dev/null | md5sum | cut -d' ' -f1) && "
            f"echo \"READBACK_MD5=$got\" && [ \"$got\" = \"{want_md5}\" ]"
        )
        rc_f, out_f, err_f = root_shell(serial, flash_cmd, timeout=120)
        root_shell(serial, "rm -rf /data/local/tmp/_magisk_patch", timeout=15)
        log(out_f or err_f)
        if rc_f != 0:
            raise RuntimeError(f"Magisk boot flash/verify failed: {err_f or out_f}")

    log("Installing Magisk Manager APK...")
    run(["adb", "-s", serial, "install", "-r", "-d", str(cfg.magisk_apk)], timeout=90)

    log("Rebooting STB into Magisk-rooted boot...")
    run(["adb", "-s", serial, "reboot"], timeout=15)
    time.sleep(20)
    if _wait_device(serial, log, timeout_s=150) != "device":
        raise RuntimeError("Device did not return authorized on ADB after Magisk boot reboot.")
    after = probe_device(serial)
    log(f"Stage 3 complete: has_magisk={after.get('has_magisk')}, magisk_ver={after.get('MAGISK_VER')}")
    return {"status": "ok", "info": after}


def stage4_install_modules(
    cfg: ToolkitConfig,
    serial: str,
    selected_filenames: Optional[List[str]],
    log: Callable[[str], None],
) -> dict:
    info = probe_device(serial)
    if not info.get("ok"):
        raise RuntimeError(f"Device {serial} not reachable.")
    if not info.get("has_magisk"):
        raise RuntimeError("SAFETY BLOCK: Magisk root not active. Run Stage 3 and reboot first.")

    all_mods = list_modules(cfg)
    if selected_filenames is None:
        chosen = [m["filename"] for m in all_mods]
    else:
        allowed = set(selected_filenames)
        chosen = [m["filename"] for m in all_mods if m["filename"] in allowed]

    if not chosen:
        raise RuntimeError("No Magisk modules selected or found in modules/.")

    installed = []
    root_shell(serial, "mkdir -p /data/local/tmp/_ojtk_mods", timeout=10)
    for fname in chosen:
        zpath = cfg.modules_dir / fname
        if not zpath.exists():
            continue
        remote_zip = f"/data/local/tmp/_ojtk_mods/{fname}"
        log(f"Pushing module {fname}...")
        rc_p, out_p = adb_push_with_progress(serial, zpath, remote_zip, log_fn=log)
        if rc_p != 0:
            raise RuntimeError(f"Failed pushing {fname}: {out_p}")
        log(f"Installing module {fname} via magisk --install-module...")
        rc_i, out_i, err_i = root_shell(serial, f"magisk --install-module '{remote_zip}'", timeout=180)
        log(out_i or err_i)
        if rc_i != 0:
            raise RuntimeError(f"magisk --install-module failed for {fname}: {err_i or out_i}")
        installed.append(fname)

    root_shell(serial, "rm -rf /data/local/tmp/_ojtk_mods", timeout=10)
    log(f"Installed {len(installed)} Magisk module(s). Rebooting to activate systemless overlays...")
    run(["adb", "-s", serial, "reboot"], timeout=15)
    time.sleep(20)
    if _wait_device(serial, log, timeout_s=150) != "device":
        raise RuntimeError("Device did not return authorized on ADB after module reboot.")

    # Apply non-destructive runtime user-space preferences if Monet is active
    after = probe_device(serial)
    root_shell(
        serial,
        "settings put global device_provisioned 1; "
        "settings put secure user_setup_complete 1; "
        "settings put global install_non_market_apps 1; "
        "settings put secure install_non_market_apps 1; "
        "if pm list packages | grep -q '^package:com.klevico.monet$'; then "
        "  cmd package set-home-activity com.klevico.monet/.HomeActivity 2>/dev/null || true; "
        "  am start -a android.intent.action.MAIN -c android.intent.category.HOME 2>/dev/null || true; "
        "fi",
        timeout=25,
    )
    final_info = probe_device(serial)
    log(f"Stage 4 complete: HOME={final_info.get('HOME_ACT')}, MAGISK={final_info.get('MAGISK_VER')}")
    return {"status": "ok", "installed": installed, "info": final_info}


def disable_all_modules(serial: str, log: Callable[[str], None]) -> dict:
    log("Disabling/removing all Magisk modules (magisk --remove-modules)...")
    rc, out, err = root_shell(serial, "magisk --remove-modules", timeout=30)
    log(out or err or "Modules removal triggered.")
    if rc != 0:
        raise RuntimeError(f"magisk --remove-modules failed: {err or out}")
    return {"status": "ok"}


def restore_stock_boot(cfg: ToolkitConfig, serial: str, log: Callable[[str], None]) -> dict:
    info = probe_device(serial)
    if not info.get("ok"):
        raise RuntimeError(f"Device {serial} not reachable.")
    _ensure_root_available(cfg, serial, info, log)
    part = _boot_part_name(info)
    bak_dir = cfg.backups_dir / _backup_key(info)
    stock_boot = bak_dir / f"{part}.img"
    if not stock_boot.exists() or stock_boot.read_bytes()[:8] != b"ANDROID!":
        raise RuntimeError(f"Stock backup not found: {stock_boot}")

    want_md5 = _md5_file(stock_boot)
    log(f"Restoring stock {part} from {stock_boot.name} (md5={want_md5})...")
    rc_p, out_p = adb_push_with_progress(serial, stock_boot, "/data/local/tmp/_restore_boot.img", log_fn=log)
    if rc_p != 0:
        raise RuntimeError(f"Failed pushing stock boot: {out_p}")
    cmd = (
        f"dd if=/data/local/tmp/_restore_boot.img of=/dev/block/by-name/{part} bs=4096 conv=fsync 2>/dev/null && sync && "
        f"got=$(dd if=/dev/block/by-name/{part} bs=1 count={stock_boot.stat().st_size} 2>/dev/null | md5sum | cut -d' ' -f1) && "
        f"rm -f /data/local/tmp/_restore_boot.img && [ \"$got\" = \"{want_md5}\" ]"
    )
    rc_f, out_f, err_f = root_shell(serial, cmd, timeout=120)
    if rc_f != 0:
        raise RuntimeError(f"Stock boot restore failed: {err_f or out_f}")
    log("Stock boot restored & verified. Rebooting...")
    run(["adb", "-s", serial, "reboot"], timeout=15)
    return {"status": "ok", "md5": want_md5}
