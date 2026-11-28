import subprocess, os, sys, pathlib, tempfile, shutil

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = pathlib.Path(r"D:/files/hwhw/hw/hw4/Lab4_分工")
PANDOC = r"D:\Anaconda\Scripts\pandoc.exe"
if not os.path.exists(PANDOC):
    PANDOC = "pandoc"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
if not os.path.exists(CHROME):
    CHROME = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

files = ["分工总方案.md", "todo_A.md", "todo_B.md", "todo_C.md", "todo_D.md"]

for name in files:
    md = BASE / name
    html = md.with_suffix(".html")
    pdf = BASE / "out" / (name[:-3] + ".pdf")
    print(f"== {name}")

    r = subprocess.run(
        [PANDOC, str(md), "-f", "gfm", "-t", "html5", "-s",
         "-H", str(BASE / "style_header.html"),
         "--metadata", "lang=zh-CN",
         "-o", str(html)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("  PANDOC FAIL:", r.stderr[-800:])
        continue

    profile = tempfile.mkdtemp(prefix="chrome_pdf_")
    url = html.as_uri()
    r = subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
         f"--user-data-dir={profile}",
         f"--print-to-pdf={pdf}", "--no-pdf-header-footer", url],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=180)
    shutil.rmtree(profile, ignore_errors=True)
    ok = pdf.exists()
    print(f"  chrome exit={r.returncode} pdf={'OK ' + str(pdf.stat().st_size) + 'B' if ok else 'MISSING'}")
    if not ok:
        print("  stderr tail:", r.stderr[-400:])

print("ALL DONE")
