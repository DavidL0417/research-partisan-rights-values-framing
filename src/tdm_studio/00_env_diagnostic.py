"""
00_env_diagnostic.py — TDM Studio Workbench environment probe (SURG project)

WHY: We can't drive the AppStream-streamed Workbench programmatically, so Claude writes
this and David runs it. It answers the open questions about doing the whole pipeline
in-sandbox:
  - compute available (CPU / RAM / GPU)  -> can an in-sandbox model do rights classification?
  - OUTBOUND INTERNET reachable?         -> can the sandbox call an external LLM API at all?
  - the transferred dataset's location + XML structure -> how to parse WSJ articles.

It transmits NO article text anywhere — the connectivity check is a bare TCP probe only.
(Compliance note: ProQuest permits exporting "Derived Data" — summaries/factual extracts,
not a substitute for the full story — and prohibits exporting full text. Whether calling an
external API on full text is allowed is a gray area in the Supplemental Terms; confirm with
datalibrarian@northwestern.edu before relying on it. See master plan §8.9.)

HOW TO RUN: open the Workbench Jupyter, New -> Notebook (conda_pytorch), paste this whole
file into one cell, run it, and send the printed summary back to Claude.
"""

import os, sys, glob, platform, shutil, time, socket, re
from collections import Counter

print("=== PYTHON / PLATFORM ===")
print("python :", sys.version.split()[0], "| platform:", platform.platform())

print("\n=== COMPUTE ===")
print("logical CPUs:", os.cpu_count())
try:
    pages, psize = os.sysconf("SC_PHYS_PAGES"), os.sysconf("SC_PAGE_SIZE")
    print("RAM total  : %.1f GB" % (pages * psize / 1e9))
except Exception as e:
    print("RAM total  : unknown (%s)" % e)
try:
    print("disk free  : %.1f GB (home)" % (shutil.disk_usage(os.path.expanduser("~")).free / 1e9))
except Exception as e:
    print("disk free  : unknown (%s)" % e)
try:
    import torch
    print("torch      :", torch.__version__,
          "| CUDA:", torch.cuda.is_available(),
          "| GPUs:", torch.cuda.device_count(),
          ("| " + torch.cuda.get_device_name(0)) if torch.cuda.is_available() else "")
except Exception as e:
    print("torch      : not importable (%s)" % e)

print("\n=== OUTBOUND CONNECTIVITY (does the sandbox reach the internet?) ===")
def reachable(host, port=443, timeout=6):
    try:
        socket.create_connection((host, port), timeout=timeout).close()
        return "REACHABLE"
    except Exception as e:
        return "BLOCKED (%s)" % type(e).__name__
for host in ["pypi.org", "api.openai.com", "huggingface.co", "github.com"]:
    print("  %-18s %s" % (host, reachable(host)))

print("\n=== DATASET (find the transferred WSJ dataset) ===")
cands = [os.path.expanduser("~/data"), os.path.expanduser("~/SageMaker/data"),
         "/home/ec2-user/SageMaker/data", "data"]
data_dir = next((d for d in cands if os.path.isdir(d)), None)
print("data dir :", data_dir)
xmls = []
if data_dir:
    for root, dirs, files in os.walk(data_dir):
        if root[len(data_dir):].count(os.sep) <= 1:
            print("  %s -> %d dirs, %d files %s"
                  % (root, len(dirs), len(files),
                     ("e.g. " + ", ".join(files[:3])) if files else ""))
    xmls = glob.glob(os.path.join(data_dir, "**", "*.xml"), recursive=True)
    print("XML files:", len(xmls))
    if xmls:
        s = xmls[0]
        txt = open(s, encoding="utf-8", errors="replace").read()
        print("sample   : %s (%.1f KB)" % (s, os.path.getsize(s) / 1024))
        print("top tags :", Counter(re.findall(r"<([A-Za-z0-9_]+)[ >]", txt)).most_common(15))
        print("head     :\n", txt[:600])

print("\n=== WORD-COUNT THROUGHPUT (PVD-style proxy, first 200 docs) ===")
if xmls:
    t0, total, n = time.time(), 0, 0
    for f in xmls[:200]:
        try:
            t = re.sub(r"<[^>]+>", " ", open(f, encoding="utf-8", errors="replace").read())
            total += len(t.split()); n += 1
        except Exception:
            pass
    dt = time.time() - t0
    print("processed %d docs in %.2fs (%.0f docs/s, %s words)"
          % (n, dt, (n / dt) if dt else 0, format(total, ",")))
else:
    print("(no XML found — check the data dir path above)")

print("\n=== DONE — send this whole output back to Claude ===")
