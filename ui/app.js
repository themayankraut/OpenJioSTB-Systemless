const $ = (id) => document.getElementById(id);

function appendLog(line) {
  const box = $("logBox");
  box.textContent += line + "\n";
  box.scrollTop = box.scrollHeight;
}

async function api(path, body = null) {
  const opts = body === null ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const r = await fetch(path, opts);
  const d = await r.json();
  if (!r.ok || d.error) throw new Error(d.error || `HTTP ${r.status}`);
  return d;
}

function selectedSerial() {
  return $("deviceSelect").value || $("ipInput").value.trim();
}

async function refreshDevices() {
  try {
    const d = await api("/api/devices");
    const sel = $("deviceSelect");
    const prev = sel.value;
    sel.innerHTML = "";
    for (const dev of d.devices || []) {
      const opt = document.createElement("option");
      opt.value = dev.serial;
      opt.textContent = `${dev.serial} (${dev.state})`;
      sel.appendChild(opt);
    }
    if (prev) sel.value = prev;
    $("acsState").textContent = d.acs?.running ? `Running (${d.acs.series})` : "Stopped";
  } catch (e) {
    appendLog("Scan error: " + e.message);
  }
}

async function loadModules() {
  try {
    const d = await api("/api/modules");
    const list = $("moduleList");
    list.innerHTML = "";
    for (const m of d.modules || []) {
      const row = document.createElement("label");
      row.className = "mod-item";
      row.innerHTML = `
        <input type="checkbox" class="mod-chk" value="${m.filename}" checked />
        <div>
          <div class="mod-title">${m.name || m.filename} <span class="mod-meta">${m.version} · ${m.size_mb} MB</span></div>
          <div class="mod-meta">${m.author ? "by " + m.author + " · " : ""}${m.description || m.filename}</div>
        </div>
      `;
      list.appendChild(row);
    }
    if (!(d.modules || []).length) list.textContent = "No .zip modules found in modules/.";
  } catch (e) {
    $("moduleList").textContent = "Failed loading modules: " + e.message;
  }
}

async function probeSelected() {
  const s = selectedSerial();
  if (!s) return appendLog("No device selected.");
  try {
    const info = await api("/api/probe", { serial: s });
    if (info.unauthorized) {
      $("dAdb").textContent = "UNAUTHORIZED (click Allow on TV)";
      return appendLog(info.error);
    }
    if (!info.ok) return appendLog("Probe failed: " + (info.error || "unreachable"));
    $("dModel").textContent = `${info.MODEL || "?"} (${info.DISPLAY_ID || "?"})`;
    $("dSerial").textContent = `${info.SERIAL || "?"} / slot=${info.SLOT || "non-A/B"}`;
    $("dBootloader").textContent = `${info.VBOOT || "?"} (${info.unlocked ? "unlocked" : "locked"})`;
    $("dSelinux").textContent = info.SELINUX || "?";
    $("dMagisk").textContent = info.has_magisk ? `Active (${info.MAGISK_VER})` : "Not installed";
    $("dAdb").textContent = `RSA=${info.adb_rsa_auth ? "1" : "0"} | UDC=${info.UDC || "none"}`;
    $("dHome").textContent = info.HOME_ACT || "?";
  } catch (e) {
    appendLog("Probe error: " + e.message);
  }
}

$("btnScan").onclick = refreshDevices;
$("btnProbe").onclick = probeSelected;
$("btnConnect").onclick = async () => {
  try {
    const res = await api("/api/connect", { ip: $("ipInput").value.trim() });
    await async function rebootMode(mode) {
  try {
    const r = await api("/api/reboot", { serial: selectedSerial(), mode });
    appendLog(`Reboot (${mode}): ${r.message || "OK"}`);
  } catch (e) { appendLog("Reboot error: " + e.message); }
}

refreshDevices();
    if (res.ok) await probeSelected();
  } catch (e) { appendLog("Connect error: " + e.message); }
};
$("btnAcsStart").onclick = async () => {
  try {
    await api("/api/acs/start", { series: $("acsSeries").value, pc_ip: $("pcIp").value, stb_ip: $("stbIp").value });
    await async function rebootMode(mode) {
  try {
    const r = await api("/api/reboot", { serial: selectedSerial(), mode });
    appendLog(`Reboot (${mode}): ${r.message || "OK"}`);
  } catch (e) { appendLog("Reboot error: " + e.message); }
}

refreshDevices();
  } catch (e) { appendLog("MicroACS error: " + e.message); }
};
$("btnAcsStop").onclick = async () => {
  try { await api("/api/acs/stop", {}); await async function rebootMode(mode) {
  try {
    const r = await api("/api/reboot", { serial: selectedSerial(), mode });
    appendLog(`Reboot (${mode}): ${r.message || "OK"}`);
  } catch (e) { appendLog("Reboot error: " + e.message); }
}

refreshDevices(); } catch (e) { appendLog(e.message); }
};
$("btnS1").onclick = () => api("/api/stage1", { serial: selectedSerial(), force_asb: $("chkForceAsb").checked }).catch((e) => appendLog(e.message));
$("btnS2").onclick = () => api("/api/stage2", { serial: selectedSerial() }).catch((e) => appendLog(e.message));
$("btnS3").onclick = () => api("/api/stage3", { serial: selectedSerial() }).catch((e) => appendLog(e.message));
$("btnS4").onclick = () => {
  const mods = Array.from(document.querySelectorAll(".mod-chk:checked")).map((c) => c.value);
  api("/api/stage4", { serial: selectedSerial(), modules: mods }).catch((e) => appendLog(e.message));
};
$("btnInstallApk").onclick = async () => {
  const f = $("apkFile").files[0];
  if (!f) return appendLog("Select an .apk file first.");
  const s = selectedSerial();
  if (!s) return appendLog("No device selected.");
  try {
    appendLog(`Uploading & installing ${f.name} (${(f.size / (1024 * 1024)).toFixed(2)} MB)...`);
    const r = await fetch("/api/install_apk", {
      method: "POST",
      headers: { "X-Serial": s, "X-Filename": f.name },
      body: f,
    });
    const d = await r.json();
    if (!r.ok || d.error) throw new Error(d.error || `HTTP ${r.status}`);
    appendLog(`APK install started: ${f.name}`);
  } catch (e) { appendLog("APK install error: " + e.message); }
};
$("btnDisableMods").onclick = () => {
  if (confirm("Disable/remove all Magisk modules on the STB?")) {
    api("/api/recover/disable_modules", { serial: selectedSerial() }).catch((e) => appendLog(e.message));
  }
};
$("btnRestoreBoot").onclick = () => {
  if (confirm("Full stock revert: remove all Magisk modules, restore backed-up bootlogo + stock boot<slot>.img, and reboot?")) {
    api("/api/recover/restore_boot", { serial: selectedSerial() }).catch((e) => appendLog(e.message));
  }
};
$("btnModAll").onclick = () => document.querySelectorAll(".mod-chk").forEach((c) => (c.checked = true));
$("btnModNone").onclick = () => document.querySelectorAll(".mod-chk").forEach((c) => (c.checked = false));
$("btnCopyLog").onclick = async () => {
  try {
    await navigator.clipboard.writeText($("logBox").textContent);
    const btn = $("btnCopyLog");
    btn.textContent = "Copied";
    setTimeout(() => (btn.textContent = "Copy"), 1200);
  } catch (e) { appendLog("Copy failed: " + e.message); }
};
$("btnClearLog").onclick = () => ($("logBox").textContent = "");

const es = new EventSource("/api/logs");
es.onmessage = (ev) => appendLog(ev.data);

async function rebootMode(mode) {
  try {
    const r = await api("/api/reboot", { serial: selectedSerial(), mode });
    appendLog(`Reboot (${mode}): ${r.message || "OK"}`);
  } catch (e) { appendLog("Reboot error: " + e.message); }
}

refreshDevices();
loadModules();
