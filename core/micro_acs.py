import base64
import datetime
import gzip
import html
import os
import pathlib
import re
import socket
import ssl
import struct
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, Dict, List, Optional
from urllib.parse import unquote, urlparse

from .adb_tools import adb_connect

EMBEDDED_ACS_PEM = """-----BEGIN CERTIFICATE-----
MIIDdzCCAl+gAwIBAgIUMvrJxgaHZjs+5Q3OW8IbPrXy91gwDQYJKoZIhvcNAQEL
BQAwPTEYMBYGA1UEAwwPYWNzLm9zcy5qaW8uY29tMSEwHwYDVQQKDBhKaW8gQUNT
IChsb2NhbCByZWRpcmVjdCkwHhcNMjYwODAyMDg1MzI0WhcNMzYwNzMwMDg1MzI0
WjA9MRgwFgYDVQQDDA9hY3Mub3NzLmppby5jb20xITAfBgNVBAoMGEppbyBBQ1Mg
KGxvY2FsIHJlZGlyZWN0KTCCASIwDQYJKoZIhvcNAQEBBQADggEPADCCAQoCggEB
AMCyPT76CO0uYi8UUAPFn9xXXAVBpLy+V1Q8NNPtxr6Mc8piWthmQtHb+lvpY9S0
muSUsCNzKWtZHAN0LzoGxTGpG78xilg2X5iT2vx5S07lB4qosUsKixvMIe6ztNmL
ppxMlAb2qgpJFcsEfzaOsX4sH33a3BbCVyyX0VHAIq7Cv0qrokeDnOPUzyKD5I+J
+k5TrMAJ5V0bHadCDNlujDGfSBJwpeBuyg0RE5wXj9TsjOJlcoEwtPXT/14T/iUE
c2FIKi/b9E9mQMq75u/zBnvJP0CCY/XAE9tQnSK5CzB0jcPNxhonn/rhxWNmn6Za
970vCb5enAp26fC6xs10JT0CAwEAAaNvMG0wHQYDVR0OBBYEFKLBPmXISOkzyM3I
iJ8g8Jmc/mJjMB8GA1UdIwQYMBaAFKLBPmXISOkzyM3IiJ8g8Jmc/mJjMA8GA1Ud
EwEB/wQFMAMBAf8wGgYDVR0RBBMwEYIPYWNzLm9zcy5qaW8uY29tMA0GCSqGSIb3
DQEBCwUAA4IBAQAEhNZ8hRvTtE4vdsdvP4g6vqaL1jf4TS+5jGe3bbhfKHhtrX/h
dxrx4/PxjqdAQApdyrl6T3iojGMGof7OEMiBzn+bXAZutuzmXLi1kVpg6wVaPOcK
9sI6lz2NlSKNIFQ3dh0xSX7jhlFXpZKaKY3b6Uo6kyk06YzRnRzR5jFaq9lDcB71
i5TbeRQ6/roPxTibX6rfiVd8Ivwu++Sovb1xrCeWKDdDnvAD/g2I3JHXM3Kyb0Dg
Ib3xBVhdkmUqFFD78g1pOqI18kjXE6QwD1rf52QTNhXwjN5rM5spq+ckbmHg2XB6
y49nXSVONivZF15ZNoLVTnIglUc6SN1513Sd
-----END CERTIFICATE-----
-----BEGIN CERTIFICATE-----
MIIFKDCCAxCgAwIBAgIQSHtGpaAd75dFQUroilKc6DANBgkqhkiG9w0BAQsFADAU
MRIwEAYDVQQDEwlSSUxST09UQ0EwHhcNMDkxMDE0MjA1NzU3WhcNMzYxMDE4MTIw
OTEwWjAUMRIwEAYDVQQDEwlSSUxST09UQ0EwggIiMA0GCSqGSIb3DQEBAQUAA4IC
DwAwggIKAoICAQDBgLp5wP9pEshr90yJNaVPM+5jhCDkW8zHcZl9jFBB97IEEwpc
Ejb3gKEU++p1iBR8N/RbYlJ6hXVpqIBoppuWbOVBDgnjl65abQRPs6eGcvVS5s56
V3l9uHVAZo3Ug23SaTwxqliJ4zkqdLZ0UjX51wyjAc6SLODWG8INKmaZCB36nSq7
g2pXPgYGBuKvDlMpNSd1/Kto8t4CT2ovGA6P+6HmVyeKpexNFz1f0nFhNbBmz4Z5
2YLBQ10X7VCRF8XYenVIx8SSmGYE0uPT3RBQmQ11hAVpi1XnkXsXiBlS/zxQIICu
5O7uBKH6f9233vCzTKHRRwr3vJoN2npw134eAJDIc1Vc1Z1KYY1LLDKw/8Q1I07s
a71APjzCZQs+qsiwLeilknZ56GajyfTMcouyNSfl7/weU9DIoA2XPg5k1eDU3N/R
ZCoTgnHlOVj8yGSZ2MJT1nyCEkgJDU1rYefUNIetGRlsZIToO6L0btmpS807q1Kw
7ObIJE6XwwIM9gL8wb4Hm2vM+t2oTYDTI68I9GpHjxunO3xywVIjPRvFt+q5n3+d
UjV6gzsc6rYQgm5RvAmpTftB8thyzKXmMncYkMWYQWGNmaK4mPiTx+GIwmpUvGNq
7iCpwRCd04RbQKXMJtz0ZFvuZ74+7732v4kXnB1MbkYw5VxZv88T9SFCCQIDAQAB
o3YwdDALBgNVHQ8EBAMCAYYwDwYDVR0TAQH/BAUwAwEB/zAdBgNVHQ4EFgQUNo1s
aOPHEzOB/A+XIti3zDtm+Z8wEAYJKwYBBAGCNxUBBAMCAQEwIwYJKwYBBAGCNxUC
BBYEFKf9WI5kbKmQhtdLG6c2XrEOR2+WMA0GCSqGSIb3DQEBCwUAA4ICAQC+wWY9
Lpu6kXuw+pyNLMK7w6BRbXI/RJvMyt+W2fuYnFwT5UbTlXCMH8xY3Buv1TthvQNF
Y0aXGT1n6JtbeDGgZlcJ4utcb0aZlLtr2k0uN0klgMvIZupB43PMhmbsnLn2WQI+
+sF07HeQlGrMWaUirm7pCOXueiyl/oWzJE+nf0wepY+nAXeav+pqQzmcYP9HAcEG
7vBrzRzgHKhqnEA9KskrTYnGkKHnF5GIm6KBT4ee5u18sZrkYQHt6/C+xg1TaWY4
R24XgwVMwADOP8pNTZxxs8iSGvzijQXlHyePkbv/5eblAnmxiBVf+AtksIwbq1qE
f0VL7zqzuaGVe1joKen/4Ol16ijt2EKLxnz5Q+j63eV6zJNfgGThoRR7SXsG3Kg+
tBJsTLU4SUhP/1B8RNFgGifvb4c31J+/AhLuIBE25AQQtM16Rupd86Mqn//BRpjx
0WsHmCOJ1cJ0m+eSxtMFl9GOUb+34jkKeJyTNeC7n51RuJp8VoRzJoyxNBlHMeZh
5/jAJB/KdFdzI1zi7E19/3Fd2mtuSmnMM8my9/4IF/V9sIfKnlx7kzJnabOe45sE
vi5fdmBaetXIHKxdoZrWv7Xw4wEdPTGW5w9xr4Y2VQdKKEOZ2FEzwbdYQUUSmroE
5zjshNPn9H8tg1CNim+/4MvwgQLTJz2u+P2G1w==
-----END CERTIFICATE-----
-----BEGIN PRIVATE KEY-----
MIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQDAsj0++gjtLmIv
FFADxZ/cV1wFQaS8vldUPDTT7ca+jHPKYlrYZkLR2/pb6WPUtJrklLAjcylrWRwD
dC86BsUxqRu/MYpYNl+Yk9r8eUtO5QeKqLFLCosbzCHus7TZi6acTJQG9qoKSRXL
BH82jrF+LB992twWwlcsl9FRwCKuwr9Kq6JHg5zj1M8ig+SPifpOU6zACeVdGx2n
QgzZbowxn0gScKXgbsoNEROcF4/U7IziZXKBMLT10/9eE/4lBHNhSCov2/RPZkDK
u+bv8wZ7yT9AgmP1wBPbUJ0iuQswdI3DzcYaJ5/64cVjZp+mWve9Lwm+XpwKdunw
usbNdCU9AgMBAAECggEAKxNdHhgiSTUCdVBG38T8irLLqxAkzZ2GI5ou3AZOFJgM
pVwNv0zC2KtiYMwASVMTQhBb/Jy4kFrz6HC/QuszBzosrfWa3cPP5Gl+/Uv3Efyg
TjaOJX6GoNDl7/ijr7LobI2w1Iqs8c4rLT5E2tMUqeYepxF2/C528szAWdRH3IVg
hRHzyc6yH/IemNJw7Zvg9LO0ew1RtBBHSCu68O+sLGB/s4UQTa3fSPXPHTuEPIKD
VUjzdZeFpwb9mSXLe38r41XSeILxRMord1vEi8jmV5AQEo1oYomC72kSfm8vuzAG
BZTjoBpNnJfnI9jfVsGvl2bioKsfQ3xRV8xnmjCZiQKBgQDmMQ0ONpDgDht5dUTI
WdUOTQ+M4qCJL0KCq3Z+1Yf8ayaGPq6EWMvGxGGsyTMHE6hzd/85pOwY6bcsEHst
LPlFx/SdVL5uzG84/EqrUfsY19L5vvUHwj2yDoV1pVau+lw6XwY/Tw2PcCrHvkeG
aa8rKfkXtqHx/0usZcaqgpkIaQKBgQDWTP+IFCwlR4vHaHEK3amWu/lfFgkYWvtn
RjMc8jXiJtagbNOsd3CH4ED/vA5fQyETPxWzl+n8DbV/s0EhA0AoQZA5RF9CMoCN
NSWKhT07lHtKb6VcqBA6gsTN2PZ9Wmf4FLXSV8Gp6xI11T60u4CIEhYTlprx3D2j
ppNm3ak7tQKBgCNJFZU+LAsMXo3Juhd0HcKpcV7JRo6A3hMlsW5T0RqSWj9t0Fad
Pe9kHwzbcqT9EG9Sz57IdyCCgv+QLzGHmVZnBkovuVlGoS39Dn0gffsa6k46RVlB
Hy/yJecYxybfXc/czRpbRdrc+NHRiylBfgaB0psd9ckgtzrgBwoQJuExAoGBAKg5
bWZvH3BsR4fTrtluxA/1o35HGACseynI65rPcAkFn/nzM/7xC78+BQg7obSaR76K
CQkgOaeJQ27pUjkOCjEPtp2d1IFsj4lJrRyeF0FL/7ShC9g+fe7QdJl6tZQVggQ2
jbx+8yHlzDfCHCVYAz/NotLhqOQvlZt/ybo4Sv75AoGBAJ7bUxN/XwoaBIYvl2Ed
+mdCcX6JRXzV5cCJuLVPeEVSWvEj0iACSM7GRkQEFevC+WYt/iZXSQ6Qwg3umYUi
dKeELuqgFna+aS/D5vyg6b2BX31LX35n0WOqeklecMMv9FaGvSSjsBf7OEf51rCP
tuABhXzyODVQ6JdLhzO3+6Jb
-----END PRIVATE KEY-----
"""

INFORM_RESPONSE_XML = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<soap-env:Envelope xmlns:soap-enc="http://schemas.xmlsoap.org/soap/encoding/" '
    'xmlns:soap-env="http://schemas.xmlsoap.org/soap/envelope/" '
    'xmlns:xsd="http://www.w3.org/2001/XMLSchema" '
    'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
    'xmlns:cwmp="urn:dslforum-org:cwmp-1-0">'
    '<soap-env:Header><cwmp:ID soap-env:mustUnderstand="1">{CWMP_ID}</cwmp:ID></soap-env:Header>'
    '<soap-env:Body><cwmp:InformResponse><MaxEnvelopes>1</MaxEnvelopes></cwmp:InformResponse></soap-env:Body>'
    '</soap-env:Envelope>'
)

DEBUG_CANDIDATES = (
    ("Device.JioSTB.USB.USBDebugging", "true", "xsd:boolean"),
    ("Device.JSTB.USB.USBDebugging", "true", "xsd:boolean"),
    ("Device.JioSTB.USB.USBDebugging", "1", "xsd:boolean"),
    ("Device.JSTB.USB.USBDebugging", "1", "xsd:boolean"),
    ("Device.JioSTB.USB.USBDebugging", "true", "xsd:string"),
    ("Device.JSTB.USB.USBDebugging", "true", "xsd:string"),
)

EMUDHRA_TEST_HOST = "dv-g3b-aaa-emudhra.we-have-a-problem.com"
EMUDHRA_TEST_PORT = 443


def ensure_cert_file(work_dir: pathlib.Path) -> pathlib.Path:
    work_dir.mkdir(parents=True, exist_ok=True)
    p = work_dir / "acs_embedded.pem"
    if not p.exists() or "BEGIN PRIVATE KEY" not in p.read_text(encoding="utf-8", errors="ignore"):
        p.write_text(EMBEDDED_ACS_PEM, encoding="utf-8")
    return p


def forge_emudhra_chain(work_dir: pathlib.Path, host: str = "acs.oss.jio.com", log_cb: Optional[Callable[[str], None]] = None) -> Optional[pathlib.Path]:
    def _log(m: str):
        if log_cb:
            log_cb(m)

    out_pem = work_dir / "forged_emudhra_chain.pem"
    if out_pem.exists() and "BEGIN PRIVATE KEY" in out_pem.read_text(encoding="utf-8", errors="ignore"):
        return out_pem

    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.x509.oid import NameOID
    except ImportError:
        _log("[eMudhra] cryptography package missing.")
        return None

    _log("[eMudhra] Fetching compromised intermediate certificate...")
    pems: List[str] = []
    try:
        import _ssl
        tctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        tctx.check_hostname = False
        tctx.verify_mode = ssl.CERT_NONE
        with socket.create_connection((EMUDHRA_TEST_HOST, EMUDHRA_TEST_PORT), timeout=15) as raw_s:
            with tctx.wrap_socket(raw_s, server_hostname=EMUDHRA_TEST_HOST) as ss:
                chain = ss._sslobj.get_unverified_chain()
                pems = [c.public_bytes(_ssl.ENCODING_PEM) for c in chain]
    except Exception as e:
        _log(f"[eMudhra] TLS fetch error: {e}")

    if len(pems) < 2:
        _log("[eMudhra] Could not retrieve eMudhra intermediate certificate.")
        return None

    inter_cert = x509.load_pem_x509_certificate(pems[1].encode("utf-8"))
    inter_pub = inter_cert.public_key()
    if not isinstance(inter_pub, ec.EllipticCurvePublicKey):
        return None
    target_nums = inter_pub.public_numbers()
    curve = inter_pub.curve

    _log("[eMudhra] Recovering private key (brute-force d in 1..255)...")
    inter_priv = None
    for d in range(1, 256):
        cand = ec.derive_private_key(d, curve)
        if cand.public_key().public_numbers() == target_nums:
            inter_priv = cand
            _log(f"[eMudhra] RECOVERED private key: d = {d}")
            break
    if inter_priv is None:
        _log("[eMudhra] Scalar not found in 1..255.")
        return None

    leaf_key = ec.generate_private_key(curve)
    now = datetime.datetime.now(datetime.timezone.utc)
    subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "IN"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Jio Platforms Ltd"),
        x509.NameAttribute(NameOID.COMMON_NAME, host),
    ])
    leaf_cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(inter_cert.subject)
        .public_key(leaf_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(host)]), critical=False)
        .sign(inter_priv, hashes.SHA384())
    )
    chain_pem = (
        leaf_cert.public_bytes(serialization.Encoding.PEM).decode("utf-8")
        + pems[1] + "\n"
        + leaf_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode("utf-8")
    )
    work_dir.mkdir(parents=True, exist_ok=True)
    out_pem.write_text(chain_pem, encoding="utf-8")
    _log(f"[eMudhra] Forged chain written to {out_pem}")
    return out_pem


def _forge_netcheck() -> str:
    """Encrypt 'FTTH' with the JioTR069Client AES-128-CBC key from Housekeeping-PoC."""
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.primitives import padding as sym_padding
        iv = os.urandom(16)
        padder = sym_padding.PKCS7(128).padder()
        padded = padder.update(b"FTTH") + padder.finalize()
        ct = Cipher(algorithms.AES(b"6bm2I7pTdBaeABX0"), modes.CBC(iv)).encryptor()
        enc = ct.update(padded) + ct.finalize()
        return base64.b64encode(iv + enc).decode("ascii")
    except Exception:
        return "FTTH"
def _read_http_request(rf) -> Optional[dict]:
    line = rf.readline()
    if not line:
        return None
    req_line = line.decode("latin1", errors="ignore").strip()
    if not req_line:
        return None
    headers = {}
    while True:
        hline = rf.readline()
        if not hline or hline in (b"\r\n", b"\n"):
            break
        s = hline.decode("latin1", errors="ignore").strip()
        if ":" in s:
            k, v = s.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    if "chunked" in headers.get("transfer-encoding", "").lower():
        chunks = bytearray()
        while True:
            sz_line = rf.readline()
            if not sz_line:
                break
            sz_hex = sz_line.decode("latin1", errors="ignore").split(";", 1)[0].strip()
            if not sz_hex:
                continue
            sz = int(sz_hex, 16)
            if sz == 0:
                while True:
                    tr = rf.readline()
                    if not tr or tr in (b"\r\n", b"\n"):
                        break
                break
            chunks.extend(rf.read(sz))
            rf.readline()
        body = bytes(chunks)
    else:
        clen = int(headers.get("content-length", "0") or "0")
        body = rf.read(clen) if clen > 0 else b""
    return {"req_line": req_line, "headers": headers, "body": body}


def _build_spv_xml(cwmp_id: str, params: list) -> str:
    items = []
    for name, val, ptype in params:
        items.append(
            "<ParameterValueStruct>"
            f"<Name>{html.escape(name)}</Name>"
            f'<Value xsi:type="{html.escape(ptype)}">{html.escape(val)}</Value>'
            "</ParameterValueStruct>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<soap-env:Envelope xmlns:soap-enc="http://schemas.xmlsoap.org/soap/encoding/" '
        'xmlns:soap-env="http://schemas.xmlsoap.org/soap/envelope/" '
        'xmlns:xsd="http://www.w3.org/2001/XMLSchema" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xmlns:cwmp="urn:dslforum-org:cwmp-1-0">'
        f'<soap-env:Header><cwmp:ID soap-env:mustUnderstand="1">{html.escape(cwmp_id)}</cwmp:ID></soap-env:Header>'
        '<soap-env:Body><cwmp:SetParameterValues>'
        f'<ParameterList soap-enc:arrayType="cwmp:ParameterValueStruct[{len(items)}]">'
        + "".join(items)
        + '</ParameterList><ParameterKey>jtk_spv</ParameterKey>'
        '</cwmp:SetParameterValues></soap-env:Body></soap-env:Envelope>'
    )


def _build_download_xml(cwmp_id: str, url: str, file_size: int = 0) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<soap-env:Envelope xmlns:soap-enc="http://schemas.xmlsoap.org/soap/encoding/" '
        'xmlns:soap-env="http://schemas.xmlsoap.org/soap/envelope/" '
        'xmlns:xsd="http://www.w3.org/2001/XMLSchema" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xmlns:cwmp="urn:dslforum-org:cwmp-1-0">'
        f'<soap-env:Header><cwmp:ID soap-env:mustUnderstand="1">{html.escape(cwmp_id)}</cwmp:ID></soap-env:Header>'
        '<soap-env:Body><cwmp:Download>'
        '<CommandKey>jtk_ota</CommandKey>'
        '<FileType>1 Firmware Upgrade Image</FileType>'
        f'<URL>{html.escape(url)}</URL>'
        '<Username></Username><Password></Password>'
        f'<FileSize>{int(file_size or 0)}</FileSize>'
        '<TargetFileName></TargetFileName>'
        '<DelaySeconds>0</DelaySeconds>'
        '<SuccessURL></SuccessURL><FailureURL></FailureURL>'
        '</cwmp:Download></soap-env:Body></soap-env:Envelope>'
    )


def _get_local_macs() -> set:
    try:
        out = subprocess.check_output(["ipconfig", "/all"], text=True, stderr=subprocess.DEVNULL)
        return {m.lower().replace("-", ":") for m in re.findall(r"([0-9A-Fa-f]{2}[:-][0-9A-Fa-f]{2}[:-][0-9A-Fa-f]{2}[:-][0-9A-Fa-f]{2}[:-][0-9A-Fa-f]{2}[:-][0-9A-Fa-f]{2})", out)}
    except Exception:
        return set()


def _detect_target_ethernet() -> str:
    """Pick the active physical/USB Ethernet adapter (supports VirtualHere USB Ethernet like 'Ethernet 9')."""
    ps = (
        "$a = Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object { "
        "$_.InterfaceDescription -notmatch 'Bluetooth|Tailscale|VMware|VirtualBox|Hyper-V|TAP|Loopback' -and "
        "($_.Name -like 'Ethernet*' -or $_.PhysicalMediaType -like '*802.3*') }; "
        "$up = $a | Where-Object { $_.Status -eq 'Up' } | Select-Object -First 1 -ExpandProperty Name; "
        "if ($up) { $up } else { "
        "$avail = $a | Where-Object { $_.Status -ne 'Not Present' } | Select-Object -First 1 -ExpandProperty Name; "
        "if ($avail) { $avail } else { 'Ethernet' } }"
    )
    try:
        out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], text=True, stderr=subprocess.DEVNULL).strip()
        if out:
            return out.splitlines()[-1].strip()
    except Exception:
        pass
    return "Ethernet"


def _check_ip_present(ip: str, adapter_name: str = "") -> bool:
    try:
        if adapter_name:
            out = subprocess.check_output(["netsh", "interface", "ipv4", "show", "addresses", f"name={adapter_name}"], text=True, stderr=subprocess.DEVNULL)
            if re.search(rf"IP Address:\s*{re.escape(ip)}\b", out):
                return True
        else:
            out = subprocess.check_output(["ipconfig"], text=True, stderr=subprocess.DEVNULL)
            if re.search(rf"IPv4 Address[^\r\n]*:\s*{re.escape(ip)}\b", out):
                return True
    except Exception:
        pass
    # Only fall back to registry if this specific adapter is disabled/media-disconnected and we checked it directly.
    if not adapter_name:
        return False
    try:
        guid = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", f"(Get-NetAdapter -Name '{adapter_name}' -ErrorAction SilentlyContinue).InterfaceGuid"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if guid:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces\{guid}") as k:
                dhcp, _ = winreg.QueryValueEx(k, "EnableDHCP")
                ips, _ = winreg.QueryValueEx(k, "IPAddress")
                if dhcp == 0 and (ip in ips):
                    return True
    except Exception:
        pass
    return False


def ensure_static_ip(ip: str = "192.168.10.1", mask: str = "255.255.255.0", adapter_name: str = "", log_cb=None) -> bool:
    def _log(m: str):
        if log_cb:
            log_cb(m)

    if not adapter_name:
        adapter_name = _detect_target_ethernet()

    if _check_ip_present(ip, adapter_name):
        _log(f"[Network] Verified: {ip} is configured on '{adapter_name}'.")
        return True

    _log(f"[Network] Assigning static IP {ip} ({mask}) to '{adapter_name}'...")
    ps_cmd = (
        f"Set-NetIPInterface -InterfaceAlias '{adapter_name}' -Dhcp Disabled -ErrorAction SilentlyContinue; "
        f"Remove-NetIPAddress -InterfaceAlias '{adapter_name}' -AddressFamily IPv4 -Confirm:$false -ErrorAction SilentlyContinue; "
        f"New-NetIPAddress -InterfaceAlias '{adapter_name}' -IPAddress '{ip}' -PrefixLength 24 -SkipAsSource $false -ErrorAction SilentlyContinue"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
    for _ in range(4):
        if _check_ip_present(ip, adapter_name):
            _log(f"[Network] SUCCESS: '{adapter_name}' configured with {ip}.")
            return True
        time.sleep(0.5)

    p = subprocess.run(f'netsh interface ipv4 set address name="{adapter_name}" static {ip} {mask}', shell=True, capture_output=True, text=True)
    if p.returncode == 0 or _check_ip_present(ip, adapter_name):
        _log(f"[Network] SUCCESS: '{adapter_name}' configured with {ip} (netsh).")
        return True

    _log(f"[Network] Requesting UAC elevation to set {ip} on '{adapter_name}'...")
    uac_ps = f"Start-Process -FilePath 'netsh' -ArgumentList 'interface ipv4 set address name=\"{adapter_name}\" static {ip} {mask}' -Verb RunAs -Wait"
    subprocess.run(["powershell", "-NoProfile", "-Command", uac_ps], capture_output=True, text=True)
    if _check_ip_present(ip, adapter_name):
        _log(f"[Network] SUCCESS: '{adapter_name}' configured with {ip} (UAC).")
        return True

    _log(f"[Network] FATAL: Could not assign static IP {ip} to '{adapter_name}'. Run start_toolkit.bat as Administrator!")
    return False


class MicroDHCP(threading.Thread):
    def __init__(self, iface_ip: str = "192.168.10.1", stb_ip: str = "192.168.10.2", mask: str = "255.255.255.0", log_cb=None):
        super().__init__(daemon=True)
        self.iface_ip = iface_ip
        self.stb_ip = stb_ip
        self.mask = mask
        self.log = log_cb or (lambda m: None)
        self._stop_ev = threading.Event()
        self._sock = None
        self._send_sock = None
        self._logged_first = False
        self._local_macs = _get_local_macs()

    def stop(self):
        self._stop_ev.set()
        for sock in (self._sock, self._send_sock):
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass

    def _build_reply(self, xid: int, chaddr: bytes, msg_type: int) -> bytes:
        hdr = struct.pack(
            "!BBBBIHH4s4s4s4s16s64s128s",
            2, 1, 6, 0, xid, 0, 32768,
            socket.inet_aton("0.0.0.0"),
            socket.inet_aton(self.stb_ip),
            socket.inet_aton(self.iface_ip),
            socket.inet_aton("0.0.0.0"),
            chaddr.ljust(16, b"\x00")[:16],
            b"\x00" * 64,
            b"\x00" * 128,
        )
        opts = (
            b"\x63\x82\x53\x63"
            + b"\x35\x01" + bytes([msg_type])
            + b"\x36\x04" + socket.inet_aton(self.iface_ip)
            + b"\x01\x04" + socket.inet_aton(self.mask)
            + b"\x03\x04" + socket.inet_aton(self.iface_ip)
            + b"\x06\x04" + socket.inet_aton(self.iface_ip)
            + b"\x33\x04" + struct.pack("!I", 86400)
            + b"\xff"
        )
        return hdr + opts

    def run(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            s.settimeout(1.0)
            s.bind(("", 67))
            self._sock = s
            # Separate sender socket bound to iface_ip ensures replies go out VirtualHere/USB Ethernet instead of Wi-Fi/Tailscale.
            self._send_sock = None
            try:
                ss = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                ss.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                ss.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                ss.bind((self.iface_ip, 67))
                self._send_sock = ss
                self.log(f"[DHCP] Bound TX exclusively to {self.iface_ip}:67")
            except Exception:
                try:
                    ss.close()
                except Exception:
                    pass
                self.log(f"[DHCP] TX bind deferred until link comes up on {self.iface_ip}")
            self.log(f"[DHCP] Listening on UDP 67 (PC={self.iface_ip}, STB={self.stb_ip})")
        except Exception as e:
            self.log(f"[DHCP-WARN] Could not bind UDP 67: {e} (skipping if router DHCP is used)")
            return

        while not self._stop_ev.is_set():
            try:
                data, _ = s.recvfrom(2048)
            except socket.timeout:
                continue
            except Exception:
                break
            if len(data) < 240 or data[236:240] != b"\x63\x82\x53\x63":
                continue
            xid = struct.unpack("!I", data[4:8])[0]
            chaddr = data[28:44]
            mac = ":".join(f"{b:02x}" for b in chaddr[:6])
            if mac in self._local_macs:
                continue
            msg_type = 0
            i = 240
            while i < len(data):
                opt = data[i]
                if opt == 255:
                    break
                if opt == 0:
                    i += 1
                    continue
                olen = data[i + 1] if i + 1 < len(data) else 0
                if opt == 53 and olen >= 1:
                    msg_type = data[i + 2]
                i += 2 + olen
            tx = self._send_sock
            if tx is None:
                try:
                    ss = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    ss.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    ss.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                    ss.bind((self.iface_ip, 67))
                    self._send_sock = ss
                    tx = ss
                    self.log(f"[DHCP] Bound TX exclusively to {self.iface_ip}:67")
                except Exception:
                    try:
                        ss.close()
                    except Exception:
                        pass
                    tx = s
            if msg_type == 1:
                self.log(f"[DHCP] DISCOVER from {mac} -> Offering {self.stb_ip}")
                tx.sendto(self._build_reply(xid, chaddr, 2), ("<broadcast>", 68))
            elif msg_type == 3:
                self.log(f"[DHCP] REQUEST from {mac} -> ACKing {self.stb_ip}")
                tx.sendto(self._build_reply(xid, chaddr, 5), ("<broadcast>", 68))


class MicroDNS(threading.Thread):
    def __init__(self, acs_ip: str = "192.168.10.1", log_cb=None):
        super().__init__(daemon=True)
        self.acs_ip = acs_ip
        self.log = log_cb or (lambda m: None)
        self._stop_ev = threading.Event()
        self._sock = None
        self._send_sock = None
        self._logged_first = False
        self._local_macs = _get_local_macs()

    def stop(self):
        self._stop_ev.set()
        for sock in (self._sock, self._send_sock):
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass

    def _parse_qname(self, query: bytes) -> str:
        labels = []
        idx = 12
        while idx < len(query):
            ln = query[idx]
            if ln == 0 or idx + 1 + ln > len(query):
                break
            labels.append(query[idx + 1 : idx + 1 + ln].decode("ascii", errors="replace"))
            idx += 1 + ln
        return ".".join(labels)

    def _make_response(self, query: bytes) -> Optional[bytes]:
        if len(query) < 12:
            return None
        tid = query[:2]
        flags = b"\x81\x80"
        qdcount = query[4:6]
        counts = qdcount + qdcount + b"\x00\x00\x00\x00"
        idx = 12
        while idx < len(query) and query[idx] != 0:
            idx += query[idx] + 1
        q_end = min(len(query), idx + 5)
        question = query[12:q_end]
        answer = b"\xc0\x0c\x00\x01\x00\x01\x00\x00\x00<\x00\x04" + socket.inet_aton(self.acs_ip)
        return tid + flags + counts + question + answer

    def run(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.settimeout(1.0)
            s.bind(("", 53))
            self._sock = s
            self.log(f"[DNS] Listening on UDP 53 (all queries -> {self.acs_ip})")
        except Exception as e:
            self.log(f"[DNS-WARN] Could not bind UDP 53: {e} (run as Admin if needed)")
            return

        seen_q = set()
        while not self._stop_ev.is_set():
            try:
                data, addr = s.recvfrom(1024)
            except socket.timeout:
                continue
            except Exception:
                break
            resp = self._make_response(data)
            if resp:
                if not self._logged_first:
                    self._logged_first = True
                    self.log(f"[DNS] First query from {addr[0]} -> {self.acs_ip}")
                qn = self._parse_qname(data).lower()
                if qn and qn not in seen_q:
                    seen_q.add(qn)
                    self.log(f"[DNS-Q] {addr[0]} ? {qn}")
                try:
                    s.sendto(resp, addr)
                except Exception:
                    pass


class MicroNTP(threading.Thread):
    """Lightweight SNTP server on UDP 123 so offline STBs sync clock into valid cert dates."""

    NTP_DELTA = 2208988800

    def __init__(self, log_cb=None):
        super().__init__(daemon=True)
        self.log = log_cb or (lambda m: None)
        self._stop_ev = threading.Event()
        self._sock = None
        self._logged_first = False

    def stop(self):
        self._stop_ev.set()
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass

    @classmethod
    def _ntp_ts(cls, unix_t: float) -> bytes:
        sec = int(unix_t) + cls.NTP_DELTA
        frac = int((unix_t - int(unix_t)) * (1 << 32)) & 0xFFFFFFFF
        return struct.pack("!II", sec & 0xFFFFFFFF, frac)

    def run(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.settimeout(1.0)
            try:
                s.bind(("", 123))
            except OSError:
                subprocess.run(["net", "stop", "w32time"], capture_output=True, text=True, timeout=10)
                s.bind(("", 123))
            self._sock = s
            self.log("[NTP] Listening on UDP 123 (clock sync active)")
        except Exception as e:
            self.log(f"[NTP-WARN] Could not bind UDP 123: {e}")
            return

        while not self._stop_ev.is_set():
            try:
                data, addr = s.recvfrom(1024)
            except socket.timeout:
                continue
            except Exception:
                break
            if len(data) < 48:
                continue
            vn = (data[0] >> 3) & 0x07
            if vn == 0:
                vn = 4
            li_vn_mode = (vn << 3) | 4  # Mode 4 = Server
            now = time.time()
            ts = self._ntp_ts(now)
            pkt = (
                struct.pack("!BBBbII4s", li_vn_mode, 2, 6, -20, 0, 0, b"LOCL")
                + ts  # reference timestamp
                + data[40:48]  # originate timestamp
                + ts  # receive timestamp
                + ts  # transmit timestamp
            )
            try:
                s.sendto(pkt, addr)
                if not self._logged_first:
                    self._logged_first = True
                    self.log(f"[NTP] Synced clock for {addr[0]}")
            except Exception:
                pass


class _CaptivePortalHTTP(threading.Thread):
    def __init__(self, ota_dir: pathlib.Path, log_cb=None, acs_ref=None):
        super().__init__(daemon=True)
        self.ota_dir = ota_dir
        self.log = log_cb or (lambda m: None)
        self.acs_ref = acs_ref
        self._httpd: Optional[ThreadingHTTPServer] = None

    def stop(self):
        if self._httpd:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except Exception:
                pass

    def run(self):
        ota_dir = self.ota_dir
        log_fn = self.log
        acs_ref = self.acs_ref

        class CaptivePortalHandler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt, *args):
                pass

            def do_HEAD(self):
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.send_header("Connection", "close")
                self.end_headers()

            def do_GET(self):
                parsed = urlparse(self.path)
                if "network/check" in parsed.path:
                    payload = b'{"Network":"FTTH"}'
                    self.send_response(200)
                    self.send_header("Server", "GenieACS/1.2.13")
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                    log_fn(f"[HTTP-80] Spoofed /network/check -> 'FTTH' for {self.client_address[0]}")
                    return
                if parsed.path.startswith("/ota/"):
                    rel = unquote(parsed.path[len("/ota/"):]).lstrip("/\\")
                    fpath = (ota_dir / rel).resolve()
                    if str(fpath).startswith(str(ota_dir.resolve())) and fpath.is_file():
                        size = fpath.stat().st_size
                        self.send_response(200)
                        self.send_header("Content-Type", "application/octet-stream")
                        self.send_header("Content-Length", str(size))
                        self.end_headers()
                        log_fn(f"[HTTP-OTA] Serving {fpath.name} ({size} bytes) to {self.client_address[0]}")
                        with fpath.open("rb") as fh:
                            while True:
                                chunk = fh.read(65536)
                                if not chunk:
                                    break
                                self.wfile.write(chunk)
                        return
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.send_header("Connection", "close")
                self.end_headers()

            def do_POST(self):
                n = int(self.headers.get("Content-Length", "0") or "0")
                raw = self.rfile.read(n) if n > 0 else b""
                body_str = raw.decode("latin1", errors="ignore")
                ip = self.client_address[0]
                log_fn(f"[HTTP-80-POST] {ip} {self.path} bytes={len(raw)}")
                if acs_ref:
                    status, ctype, resp_body, cookie, keep_alive = acs_ref._process_cwmp_message(ip, body_str)
                    code = int(status.split()[0])
                    self.send_response(code)
                    self.send_header("Server", "GenieACS/1.2.13")
                    self.send_header("SOAPServer", "GenieACS/1.2.13")
                    if ctype:
                        self.send_header("Content-Type", ctype)
                    if cookie:
                        self.send_header("Set-Cookie", f"session={cookie}")
                    self.send_header("Content-Length", str(len(resp_body)))
                    self.send_header("Connection", "keep-alive" if keep_alive else "close")
                    self.end_headers()
                    if resp_body:
                        self.wfile.write(resp_body)
                    return
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.end_headers()

        try:
            self._httpd = ThreadingHTTPServer(("0.0.0.0", 80), CaptivePortalHandler)
            self.log("[HTTP] Captive Portal (204) & /ota/ server listening on TCP 80")
            self._httpd.serve_forever()
        except Exception as e:
            self.log(f"[HTTP-WARN] Could not bind TCP 80: {e}")


class MicroACS(threading.Thread):
    def __init__(self, cert_file: str, port: int = 443, stb_ip: str = "192.168.10.2", log_cb=None, on_success=None):
        super().__init__(daemon=True)
        self.cert_file = cert_file
        self.port = port
        self.stb_ip = stb_ip
        self.log = log_cb or (lambda m: None)
        self.on_success = on_success
        self._stop_ev = threading.Event()
        self._sock = None
        self._logged_first = False
        self._local_macs = _get_local_macs()
        self._lock = threading.Lock()
        self._sessions: Dict[str, dict] = {}
        self.cpes: Dict[str, dict] = {}
        self.ota_queue: List[str] = []

    def stop(self):
        self._stop_ev.set()
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass

    def _get_session(self, ip: str) -> dict:
        with self._lock:
            if ip not in self._sessions:
                self._sessions[ip] = {
                    "step": 0,
                    "cwmp_id": "0",
                    "cand_idx": 0,
                    "cookie_id": "55280565df656913",
                    "prefix": "Device.JioSTB.",
                    "last_param": "",
                    "fota_prefix": "Device.JioSTB.",
                }
            return self._sessions[ip]

    def _send_http(self, conn, status: str, ctype: Optional[str], body: bytes, cookie: Optional[str] = None, keep_alive: bool = True):
        hdrs = [
            f"HTTP/1.1 {status}",
            "Server: GenieACS/1.2.13",
            "SOAPServer: GenieACS/1.2.13",
        ]
        if ctype:
            hdrs.append(f"Content-Type: {ctype}")
        if cookie:
            hdrs.append(f"Set-Cookie: session={cookie}")
        hdrs.append(f"Content-Length: {len(body)}")
        hdrs.append(f"Connection: {'keep-alive' if keep_alive else 'close'}")
        raw = ("\r\n".join(hdrs) + "\r\n\r\n").encode("latin1") + body
        conn.sendall(raw)

    def _handle_client(self, raw_conn, addr, ctx):
        ip = addr[0]
        try:
            conn = ctx.wrap_socket(raw_conn, server_side=True)
        except Exception as e:
            msg = str(e)
            # Non-ACS Android services (google/gstatic/etc.) also hit :443 because MicroDNS redirects all DNS.
            # Suppress repetitive SSLV3_ALERT_CERTIFICATE_UNKNOWN spam once per IP.
            if "CERTIFICATE_UNKNOWN" in msg:
                if not getattr(self, "_cert_warned", set()).__contains__(ip):
                    self._cert_warned = getattr(self, "_cert_warned", set()) | {ip}
                    self.log(f"[TLS:{self.port}] Non-ACS client cert rejected from {ip} (normal when MicroDNS redirects all HTTPS).")
            else:
                self.log(f"[TLS:{self.port}] Handshake failed from {ip}: {e}")
            try:
                raw_conn.close()
            except Exception:
                pass
            return

        sni = getattr(conn, "_jtk_sni", "") or "-"
        self.log(f"[TLS] STB client connected: {ip}:{addr[1]} sni={sni}")
        try:
            rf = conn.makefile("rb")
            reqs = 0
            while not self._stop_ev.is_set():
                req = _read_http_request(rf)
                if not req:
                    if reqs == 0:
                        self.log(f"[CWMP-EOF] {ip}:{addr[1]} (sni={sni}) closed TLS before sending HTTP request.")
                    break
                reqs += 1
                req_line = req["req_line"]
                raw_body = req["body"]
                if "gzip" in req["headers"].get("content-encoding", "").lower():
                    try:
                        raw_body = gzip.decompress(raw_body)
                    except Exception:
                        pass
                body_str = raw_body.decode("latin1", errors="ignore")

                # 1. /network/check gate
                if "network/check" in req_line:
                    payload = ('{"Network":"%s"}' % _forge_netcheck()).encode("utf-8")
                    self._send_http(conn, "200 OK", "application/json", payload)
                    self.log(f"[CWMP] Spoofed /network/check -> 'FTTH' (AES) for {ip} (Gate passed)")
                    continue

                self.log(f"[CWMP-REQ] {ip} {req_line} host={req['headers'].get('host', '')} bytes={len(req['body'])}")
                status, ctype, resp_body, cookie, keep_alive = self._process_cwmp_message(ip, body_str)
                self._send_http(conn, status, ctype, resp_body, cookie=cookie, keep_alive=keep_alive)
                if not keep_alive:
                    break
        except Exception as e:
            self.log(f"[TLS-ERR] Client connection ended: {e}")
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _process_cwmp_message(self, ip: str, body_str: str):
        sess = self._get_session(ip)
        # 2. cwmp:Inform
        if "cwmp:Inform" in body_str or "<Inform>" in body_str:
            m_id = re.search(r"<cwmp:ID[^>]*>([^<]+)</cwmp:ID>", body_str)
            cid = m_id.group(1) if m_id else "1"
            m_pc = re.search(r"<ProductClass>([^<]+)</ProductClass>", body_str)
            m_sn = re.search(r"<SerialNumber>([^<]+)</SerialNumber>", body_str)
            pc = m_pc.group(1) if m_pc else "Unknown"
            sn = m_sn.group(1) if m_sn else ip

            if "Device.JSTB." in body_str:
                sess["prefix"] = "Device.JSTB."
                sess["fota_prefix"] = "Device.JSTB."
                sess["cand_idx"] = 1
                self.log("[CWMP] STB Inform indicates data model root: 'Device.JSTB.' (JHS)")
            elif "Device.JioSTB." in body_str:
                sess["prefix"] = "Device.JioSTB."
                sess["fota_prefix"] = "Device.JioSTB."
                sess["cand_idx"] = 0
                self.log("[CWMP] STB Inform indicates data model root: 'Device.JioSTB.' (JMS)")

            sess["cwmp_id"] = cid
            sess["step"] = 1
            series = "JHS" if pc.upper().startswith("JHS") or sess["prefix"] == "Device.JSTB." else "JMS"
            with self._lock:
                self.cpes[sn] = {
                    "serial": sn,
                    "ip": ip,
                    "product_class": pc,
                    "series": series,
                    "last_seen": time.strftime("%H:%M:%S"),
                    "status": "Inform OK",
                }
            self.log(f"[CWMP] Inform received (ID={cid}) from STB Model: {pc} ({series}, Serial: {sn})")
            resp_xml = INFORM_RESPONSE_XML.replace("{CWMP_ID}", cid).encode("utf-8")
            self.log(f"[CWMP] Dispatched InformResponse (ID={cid}, Cookie={sess['cookie_id']})")
            return "200 OK", 'text/xml; charset="utf-8"', resp_xml, sess["cookie_id"], True

        # 3. Empty POST -> send next queued action
        if not body_str.strip():
            if self.ota_queue:
                ota_url = self.ota_queue.pop(0)
                dl_xml = _build_download_xml("1200", ota_url).encode("utf-8")
                self.log(f"[CWMP] Injected Download RPC -> {ota_url}")
                return "200 OK", 'text/xml; charset="utf-8"', dl_xml, None, True

            if sess["step"] == 1:
                idx = sess["cand_idx"]
                if idx < len(DEBUG_CANDIDATES):
                    pname, pval, ptype = DEBUG_CANDIDATES[idx]
                    sess["last_param"] = pname
                    xml = _build_spv_xml("100", [(pname, pval, ptype)]).encode("utf-8")
                    self.log(f"[CWMP] Injected (Attempt #{idx + 1}): {pname} = {pval}")
                    sess["step"] = 2
                    return "200 OK", 'text/xml; charset="utf-8"', xml, None, True

            return "204 No Content", None, b"", None, False

        # 4. SetParameterValuesResponse -> follow-up chain + auto ADB probe
        if "SetParameterValuesResponse" in body_str:
            step = sess["step"]
            if step == 2:
                self.log(f"[CWMP] SUCCESS: STB accepted '{sess['last_param']}'! USB Debugging active on port 5555!")
                if self.on_success:
                    threading.Thread(target=self.on_success, args=(ip,), daemon=True).start()
                prefix = sess["fota_prefix"]
                xml = _build_spv_xml("1099", [(f"{prefix}USB.DebugValidityDate", "2037-01-01T00:00:00.000Z", "xsd:dateTime")]).encode("utf-8")
                sess["step"] = 3
                return "200 OK", 'text/xml; charset="utf-8"', xml, None, True
            if step == 3:
                prefix = sess["fota_prefix"]
                xml = _build_spv_xml("1100", [(f"{prefix}FOTA.Disable", "true", "xsd:string")]).encode("utf-8")
                sess["step"] = 4
                self.log(f"[CWMP] Injected: {prefix}FOTA.Disable = true")
                return "200 OK", 'text/xml; charset="utf-8"', xml, None, True
            if step == 4:
                prefix = sess["fota_prefix"]
                xml = _build_spv_xml("1101", [(f"{prefix}FOTA.DowngradeEnable", "true", "xsd:string")]).encode("utf-8")
                sess["step"] = 5
                self.log(f"[CWMP] Injected: {prefix}FOTA.DowngradeEnable = true")
                return "200 OK", 'text/xml; charset="utf-8"', xml, None, True
            if step == 5:
                prefix = sess["fota_prefix"]
                xml = _build_spv_xml("1102", [(f"{prefix}FOTA.DowngradeValidityDate", "2037-12-31T23:59:59.000Z", "xsd:dateTime")]).encode("utf-8")
                sess["step"] = 99
                self.log(f"[CWMP] Injected: {prefix}FOTA.DowngradeValidityDate = 2037")
                return "200 OK", 'text/xml; charset="utf-8"', xml, None, True

            return "204 No Content", None, b"", None, False

        # 5. Fault handling -> auto-fallback through DEBUG_CANDIDATES
        if "Fault" in body_str:
            if sess["step"] == 2:
                sess["cand_idx"] += 1
                if sess["cand_idx"] < len(DEBUG_CANDIDATES):
                    idx = sess["cand_idx"]
                    pname, pval, ptype = DEBUG_CANDIDATES[idx]
                    sess["last_param"] = pname
                    self.log(f"[CWMP] Immediate fallback -> Trying candidate #{idx + 1}: {pname} = {pval}")
                    xml = _build_spv_xml("100", [(pname, pval, ptype)]).encode("utf-8")
                    return "200 OK", 'text/xml; charset="utf-8"', xml, None, True
            else:
                self.log("[CWMP] Note: STB rejected optional follow-up param (USB Debugging already active).")
            return "204 No Content", None, b"", None, False

        return "204 No Content", None, b"", None, False

    def run(self):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        try:
            ctx.load_cert_chain(certfile=self.cert_file, keyfile=self.cert_file)
            ctx.set_ciphers("DEFAULT:@SECLEVEL=0")
            def _sni_cb(ssl_sock, server_name, _ctx):
                ssl_sock._jtk_sni = server_name or ""
            ctx.sni_callback = _sni_cb
        except Exception as e:
            self.log(f"[ACS] Failed to load cert chain {self.cert_file}: {e}")
            return

        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.settimeout(1.0)
            s.bind(("0.0.0.0", self.port))
            s.listen(10)
            self._sock = s
            self.log(f"[ACS] TLS server active on port {self.port} (CWMP & /network/check)")
        except Exception as e:
            self.log(f"[ACS-FATAL] Port {self.port} bind error: {e}")
            return

        while not self._stop_ev.is_set():
            try:
                raw_conn, addr = s.accept()
            except socket.timeout:
                continue
            except Exception:
                break
            threading.Thread(target=self._handle_client, args=(raw_conn, addr, ctx), daemon=True).start()


class MicroACSManager:
    def __init__(self, work_dir: pathlib.Path, ota_dir: pathlib.Path, log_fn: Callable[[str], None]):
        self.work_dir = work_dir
        self.ota_dir = ota_dir
        self.ota_dir.mkdir(parents=True, exist_ok=True)
        self.log = log_fn
        self.running = False
        self.series = "JMS"
        self.pc_ip = "192.168.10.1"
        self.stb_ip = "192.168.10.2"
        self.dhcp: Optional[MicroDHCP] = None
        self.dns: Optional[MicroDNS] = None
        self.ntp: Optional[MicroNTP] = None
        self.http80: Optional[_CaptivePortalHTTP] = None
        self.acs: Optional[MicroACS] = None
        self.acs_extra: List[MicroACS] = []

    def _on_adb_unlocked(self, stb_ip: str):
        self.log(f"[PROBE] STB accepted CWMP USBDebugging! Connecting ADB {stb_ip}:5555...")
        time.sleep(2)
        ok, msg = adb_connect(f"{stb_ip}:5555")
        self.log(f"[ADB] connect {stb_ip}:5555 -> {msg}")

    def start(self, series: str = "JMS", pc_ip: str = "192.168.10.1", stb_ip: str = "192.168.10.2") -> dict:
        if self.running:
            return self.status()
        self.series = series.upper()
        self.pc_ip = pc_ip.strip() or "192.168.10.1"
        self.stb_ip = stb_ip.strip() or "192.168.10.2"

        if not ensure_static_ip(self.pc_ip, log_cb=self.log):
            raise RuntimeError(f"Cannot assign static IP {self.pc_ip} to Ethernet. Run start_toolkit.bat as Administrator!")

        cert_path = ensure_cert_file(self.work_dir)
        if self.series == "JHS":
            self.log("[eMudhra] JHS Series selected: Checking/forging eMudhra P-384 certificate chain...")
            forged = forge_emudhra_chain(self.work_dir, log_cb=self.log)
            if forged:
                cert_path = forged
            else:
                self.log("[eMudhra] Warning: Forging failed, falling back to embedded certificate.")

        self.dhcp = MicroDHCP(self.pc_ip, self.stb_ip, log_cb=self.log)
        self.dns = MicroDNS(self.pc_ip, log_cb=self.log)
        self.ntp = MicroNTP(log_cb=self.log)
        self.acs = MicroACS(str(cert_path), port=443, stb_ip=self.stb_ip, log_cb=self.log, on_success=self._on_adb_unlocked)
        self.acs_extra = [
            MicroACS(str(cert_path), port=8443, stb_ip=self.stb_ip, log_cb=self.log, on_success=self._on_adb_unlocked),
            MicroACS(str(cert_path), port=9443, stb_ip=self.stb_ip, log_cb=self.log, on_success=self._on_adb_unlocked),
            MicroACS(str(cert_path), port=7443, stb_ip=self.stb_ip, log_cb=self.log, on_success=self._on_adb_unlocked),
            MicroACS(str(cert_path), port=7547, stb_ip=self.stb_ip, log_cb=self.log, on_success=self._on_adb_unlocked),
        ]
        # Share session & CPE state across 443/8443/9443
        for extra in self.acs_extra:
            extra._sessions = self.acs._sessions
            extra.cpes = self.acs.cpes
            extra.ota_queue = self.acs.ota_queue
        self.http80 = _CaptivePortalHTTP(self.ota_dir, log_cb=self.log, acs_ref=self.acs)

        self.dhcp.start()
        self.dns.start()
        self.ntp.start()
        self.http80.start()
        self.acs.start()
        for extra in self.acs_extra:
            extra.start()
        self.running = True
        self.log(f"[MicroACS] Started ({self.series}) — PC={self.pc_ip}, STB={self.stb_ip}. Power-cycle or connect STB.")
        return self.status()

    def stop(self) -> dict:
        for svc in [self.acs, *self.acs_extra, self.http80, self.ntp, self.dns, self.dhcp]:
            if svc:
                svc.stop()
        self.acs = self.http80 = self.ntp = self.dns = self.dhcp = None
        self.acs_extra = []
        self.running = False
        self.log("[MicroACS] All ACS network services stopped.")
        return self.status()

    def queue_ota(self, url: str) -> dict:
        if not self.acs:
            raise RuntimeError("Start MicroACS first.")
        if not url.strip():
            raise ValueError("OTA URL is required.")
        self.acs.ota_queue.append(url.strip())
        self.log(f"[MicroACS] Queued OTA Download: {url.strip()}")
        return self.status()

    def status(self) -> dict:
        return {
            "running": self.running,
            "series": self.series,
            "pc_ip": self.pc_ip,
            "stb_ip": self.stb_ip,
            "cpes": list(self.acs.cpes.values()) if self.acs else [],
            "ota_queue": list(self.acs.ota_queue) if self.acs else [],
        }
