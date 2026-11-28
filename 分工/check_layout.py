import sys, pathlib, fitz
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = pathlib.Path(r"D:/files/hwhw/hw/hw4/Lab4_分工")
for name in ["分工总方案.pdf", "todo_A.pdf", "todo_B.pdf", "todo_C.pdf", "todo_D.pdf"]:
    d = fitz.open(str(BASE / "out" / name))
    worst = (0, None)
    for pno, page in enumerate(d):
        w = page.rect.width
        for b in page.get_text("blocks"):
            x1 = b[2]
            if x1 > worst[0]:
                worst = (x1, (pno + 1, round(x1, 1), round(w, 1)))
    pno, x1, w = worst[1]
    status = "OK" if x1 <= w - 20 else "OVERFLOW RISK"
    print(f"{name}: {len(d)} pages, max text right-edge x={x1}pt (page width {w}pt) -> {status} (worst page {pno})")
    d.close()
