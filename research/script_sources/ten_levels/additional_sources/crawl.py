"""Fetch complete, public publisher PDFs and retain every extracted page."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from pypdf import PdfReader

SOURCES = [
    ("corbin_ball", "https://www.idees-de-jeux.fr/imprimer/murder-party/murder-party-halloween.pdf",
     "https://www.idees-de-jeux.fr/occasions/murder-party-halloween"),
    ("new_year_1999", "https://www.idees-de-jeux.fr/imprimer/murder-party/murder-party-nouvel-an.pdf",
     "https://www.idees-de-jeux.fr/occasions/murder-party-nouvel-an"),
    ("game_of_scandal",
     "https://d3ddkgxe55ca6c.cloudfront.net/assets/t1738751666/a/8f/7b/murder-mystery-pack-game-of-scandal-2325629.pdf",
     "https://www.twinkl.co.uk/"),
]


def main():
    root = Path(__file__).resolve().parent
    entries = []
    for script_id, url, publisher in SOURCES:
        folder = root / script_id
        folder.mkdir(parents=True, exist_ok=True)
        entry = {"id": script_id, "url": url, "publisher": publisher}
        try:
            request = Request(url, headers={"User-Agent": "PublicScriptResearch/1.0"})
            with urlopen(request, timeout=45) as response:
                data = response.read()
                entry["finalUrl"] = response.url
                entry["contentType"] = response.headers.get("Content-Type", "")
            if not data.startswith(b"%PDF-"):
                raise ValueError("Response is not a PDF")
            target = folder / "game.pdf"
            target.write_bytes(data)
            entry.update(file=str(target.relative_to(root)), bytes=len(data),
                         sha256=hashlib.sha256(data).hexdigest())
            reader = PdfReader(target)
            pages = folder / "pages"
            pages.mkdir(exist_ok=True)
            text = []
            for index, page in enumerate(reader.pages, 1):
                body = page.extract_text() or ""
                (pages / f"page_{index:04}.txt").write_text(body, encoding="utf-8")
                text.append(f"\n--- PDF page {index} ---\n{body}")
            complete = folder / "game.txt"
            complete.write_text("\n".join(text), encoding="utf-8")
            entry.update(pages=len(reader.pages), textFile=str(complete.relative_to(root)),
                         textCharacters=sum(len(page) for page in text),
                         retrievedAt=datetime.now(timezone.utc).isoformat())
        except Exception as exc:
            entry["error"] = str(exc)
        entries.append(entry)
        print(json.dumps(entry, ensure_ascii=False), flush=True)
    (root / "manifest.json").write_text(
        json.dumps({"assets": entries}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
