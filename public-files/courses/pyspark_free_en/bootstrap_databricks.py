# Databricks notebook source
# MAGIC %md-sandbox
# MAGIC <div style="background:linear-gradient(135deg,#D9EBF4 0%,#DFF0EE 100%);color:#0C2837;border-left:8px solid #0077B6;padding:44px 38px;border-radius:14px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif">
# MAGIC   <div style="font-size:.85em;text-transform:uppercase;letter-spacing:.12em;color:#00679E;margin-bottom:8px">PySpark on Databricks Free · bootstrap · ~2 min</div>
# MAGIC   <h1 style="font-size:2.4em;margin:0 0 14px;line-height:1.15;font-weight:700">Download the full course (EN)</h1>
# MAGIC   <p style="margin:0;font-size:1.1em;line-height:1.55">This notebook is your entry point. Paste your <strong>access key</strong> and run all cells. The <strong>course notebooks and the Genie Code skill</strong> will appear in your workspace.</p>
# MAGIC </div>

# COMMAND ----------

# MAGIC %md-sandbox
# MAGIC <div style="background:#fff;border:2px solid #0077B6;border-radius:10px;padding:24px 28px;font-family:-apple-system,sans-serif;margin:18px 0">
# MAGIC   <h3 style="margin:0 0 12px;color:#0077B6;font-size:1.2em">📋 What this notebook does</h3>
# MAGIC   <ol style="margin:0;padding-left:22px;color:#1D1F23;line-height:1.7">
# MAGIC     <li>Downloads an <strong>encrypted payload</strong> from a public repository</li>
# MAGIC     <li>Asks for your <strong>access key</strong> (delivered after purchase)</li>
# MAGIC     <li>Decrypts it in memory, and the key never leaves your workspace</li>
# MAGIC     <li>Writes the notebooks and the <code>genie/</code> folder, with the Genie Code skill, into <code>pyspark_free/en/</code></li>
# MAGIC   </ol>
# MAGIC </div>
# MAGIC <div style="padding:14px 20px;border-radius:8px;border-left:5px solid #C73E1D;background:#FFF0EC;font-family:-apple-system,sans-serif;margin:12px 0">
# MAGIC   <div style="font-weight:700;font-size:.8em;letter-spacing:.1em;color:#C73E1D;margin-bottom:6px">⚠️ PASTE YOUR KEY IN THE NEXT CELL</div>
# MAGIC   <p style="margin:0;color:#1D1F23;line-height:1.55">Without a valid key, this notebook fails on purpose. If you lost yours, contact us through the purchase channel.</p>
# MAGIC </div>

# COMMAND ----------

# 👇 PASTE YOUR ACCESS KEY HERE (inside the quotes) 👇
ACCESS_KEY = ""  # 👇 paste your key here (ask your instructor or see the Setup lesson)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup

# COMMAND ----------

import base64
import hashlib
import hmac
import json
import os
import urllib.request

PAYLOAD_URLS = [
    "https://raw.githubusercontent.com/AprenderDados/public-files/main/public-files/courses/pyspark_free_en/payload.private.json",
]

PBKDF2_ITERATIONS = 200_000
PAYLOAD_VERSION = 1


def _xor_stream(data: bytes, key: bytes) -> bytes:
    output = bytearray()
    counter = 0
    while len(output) < len(data):
        block = hashlib.sha256(key + counter.to_bytes(4, "big")).digest()
        output.extend(block)
        counter += 1
    return bytes(d ^ k for d, k in zip(data, output))


def _derive(key: str, salt: bytes) -> tuple[bytes, bytes]:
    raw = hashlib.pbkdf2_hmac("sha256", key.encode(), salt, PBKDF2_ITERATIONS, dklen=64)
    return raw[:32], raw[32:]


def decode_payload(payload: dict, key: str) -> str:
    if payload.get("version") != PAYLOAD_VERSION:
        raise ValueError(f"Unsupported payload version: {payload.get('version')}")
    salt = base64.b64decode(payload["salt"])
    ct = base64.b64decode(payload["ciphertext"])
    mac = base64.b64decode(payload["mac"])
    enc_key, mac_key = _derive(key, salt)
    if not hmac.compare_digest(hmac.new(mac_key, ct, hashlib.sha256).digest(), mac):
        raise ValueError("Invalid key or corrupted payload")
    return _xor_stream(ct, enc_key).decode("utf-8")


def fetch_payload(urls: list[str], timeout: int = 30) -> dict:
    last = None
    for url in urls:
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            print(f"  - failed on {url}: {exc}")
            last = exc
    raise RuntimeError(f"Could not download from any URL: {last}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Key validation

# COMMAND ----------

assert ACCESS_KEY.strip(), "Paste your access key in the cell above before continuing."

print(f"Fetching payload from {len(PAYLOAD_URLS)} URL(s)...")
payload = fetch_payload(PAYLOAD_URLS)
print(f"Payload downloaded ({len(json.dumps(payload)):,} bytes). Decrypting...")

try:
    plaintext = decode_payload(payload, ACCESS_KEY.strip())
except ValueError as exc:
    raise SystemExit(f"❌ Failed: {exc}")

bundle = json.loads(plaintext)
metadata = bundle.get("metadata", {})
print(f"\n✅ Valid key.")
print(f"   Course:     {metadata.get('course', '?')}")
print(f"   Languages:  {', '.join(metadata.get('languages', []))}")
print(f"   Files:      {metadata.get('notebook_count', len(bundle.get('notebooks', {})))}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Materialize the notebooks in the workspace

# COMMAND ----------

# Where it writes. By default, next to this notebook.
notebook_path = (
    dbutils.notebook.entry_point
    .getDbutils().notebook().getContext().notebookPath().get()
)
target_root = "/Workspace" + os.path.dirname(notebook_path) + "/pyspark_free"
os.makedirs(target_root, exist_ok=True)

# The Athena assistant left the course on 2026-12-07. Delete only its two old files, if they exist.
for _velho in ("en/06_ai_assistant_athena.py", "en/_assistant_runtime.py"):
    _p = os.path.join(target_root, _velho)
    if os.path.exists(_p):
        os.remove(_p)
        print(f"  🗑  removed (Athena left the course): {_velho}")

written = []
for rel_path, content in bundle["notebooks"].items():
    target = os.path.join(target_root, rel_path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write(content)
    written.append(rel_path)

print(f"✅ Wrote {len(written)} files to {target_root}\n")


# Group by language to print nicely
by_lang: dict[str, list[str]] = {}
for rel_path in written:
    lang, _, name = rel_path.partition("/")
    by_lang.setdefault(lang, []).append(name)

for lang, names in sorted(by_lang.items()):
    print(f"📂 {lang}/ ({len(names)} files)")
    for name in sorted(names):
        print(f"   - {name}")

# COMMAND ----------

# MAGIC %md-sandbox
# MAGIC <div style="background:linear-gradient(135deg,#DFF0EE 0%,#D9EBF4 100%);color:#0E3430;border-top:6px solid #2A9D8F;padding:28px 32px;border-radius:14px;font-family:-apple-system,sans-serif;margin:24px 0;text-align:center">
# MAGIC   <div style="font-size:2.4em;margin-bottom:8px">🎉</div>
# MAGIC   <h2 style="margin:0 0 12px;color:#0E3430;font-size:1.6em;border:none">All set!</h2>
# MAGIC   <p style="margin:0;font-size:1.05em;line-height:1.55">Open the <strong>pyspark_free/</strong> folder in your workspace.<br>Start with <code>en/00_ingestion_data_generator_helper.py</code> and follow the numbering order.<br><br>At the top of each notebook, the Genie Code section shows how to use Genie as your study partner.</p>
# MAGIC </div>
