import concurrent.futures
import hashlib
import io
import re
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import urljoin

from pypdf import PdfReader

BASE = "https://ocw.mit.edu/courses/6-0001-introduction-to-computer-science-and-programming-in-python-fall-2016/resources/"
SETS = {1: "House Hunting", 2: "Hangman", 3: "Word Game", 5: "RSS Feed Filter"}


def fetch(i):
    url = BASE + ("mit6_0001f16_ps1/" if i == 1 else f"ps{i}/")
    html = urllib.request.urlopen(url, timeout=35).read().decode()
    links = re.findall(r'href="([^"]+\.(?:pdf|zip))"', html, re.IGNORECASE)
    link = urljoin(url, links[0])
    if not link.startswith("https://ocw.mit.edu/"):
        raise ValueError(link)
    data = urllib.request.urlopen(link, timeout=60).read()
    if link.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            files = [
                n
                for n in z.namelist()
                if n.lower().endswith(".pdf") and not Path(n).name.startswith("._")
            ]
            assert len(files) == 1
            data = z.read(files[0])
    assert data.startswith(b"%PDF")
    pdf = PdfReader(io.BytesIO(data))
    name = f"PS{i} - {SETS[i]}.pdf"
    print(
        name,
        len(pdf.pages),
        pdf.pages[0].extract_text()[:130].encode("ascii", "replace"),
        flush=True,
    )
    (Path("data") / name).write_bytes(data)
    return f"[{name}]({url}) | {len(pdf.pages)} | {hashlib.sha256(data).hexdigest()}"


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        print("\n".join(pool.map(fetch, SETS)))
