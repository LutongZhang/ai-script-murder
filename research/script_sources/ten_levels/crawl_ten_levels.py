"""Download public script packages and preserve auditable text mappings.

Run with a Python environment containing pypdf. Only public, unauthenticated
URLs explicitly listed in catalog.json are requested.
"""
import argparse
import gzip
import hashlib
import json
import mimetypes
from datetime import datetime, timezone
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from zipfile import ZipFile

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.parts = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript"}:
            self.hidden += 1
        if tag in {"p", "div", "li", "h1", "h2", "h3", "h4", "br", "section", "tr"}:
            self.parts.append("\n")
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"} and self.hidden:
            self.hidden -= 1
        if tag in {"p", "li", "h1", "h2", "h3", "h4", "tr"}:
            self.parts.append("\n")

    def handle_data(self, text):
        if not self.hidden:
            self.parts.append(text)

    def text(self):
        return "\n".join(
            line for raw in "".join(self.parts).splitlines()
            if (line := " ".join(raw.split()))
        ) + "\n"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def extract(asset, data):
    raw = ROOT / asset["file"]
    text_file = raw.with_suffix(".pdf.txt") if raw.suffix == ".pdf" else raw.with_suffix(".txt")
    if raw.suffix in {".zip", ".docx"}:
        member_dir = raw.with_suffix("") / "members"
        member_dir.mkdir(parents=True, exist_ok=True)
        parts, members = [], []
        with ZipFile(BytesIO(data)) as archive:
            for info in archive.infolist():
                if info.is_dir():
                    continue
                target = (member_dir / info.filename).resolve()
                if not target.is_relative_to(member_dir.resolve()):
                    raise ValueError(f"Unsafe archive member: {info.filename}")
                member_data = archive.read(info)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(member_data)
                member = {
                    "archiveMember": info.filename, "file": str(target.relative_to(ROOT)),
                    "bytes": len(member_data), "sha256": digest(member_data),
                    "contentType": mimetypes.guess_type(info.filename)[0] or "application/octet-stream",
                }
                if target.suffix.lower() in {".txt", ".md"}:
                    try:
                        text = member_data.decode("utf-8")
                        member["encoding"] = "utf-8"
                    except UnicodeDecodeError:
                        text = member_data.decode("cp1252")
                        member["encoding"] = "cp1252"
                    member.update(textFile=member["file"], textCharacters=len(text))
                    parts.append(f"\n=== ARCHIVE MEMBER {info.filename} ===\n{text}\n")
                members.append(member)
            if raw.suffix == ".docx":
                namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                paragraphs = []
                for xml_file in archive.namelist():
                    if xml_file == "word/document.xml" or (
                        xml_file.startswith("word/") and
                        any(x in xml_file for x in ["header", "footer", "footnotes", "endnotes", "comments"])
                        and xml_file.endswith(".xml")
                    ):
                        document = ElementTree.fromstring(archive.read(xml_file))
                        parts.append(f"\n=== DOCX XML PART {xml_file} ===\n")
                        for number, paragraph in enumerate(document.findall(".//w:p", namespace), 1):
                            text = "".join(
                                node.text or "" for node in paragraph.iter()
                                if node.tag in {f"{{{namespace['w']}}}t", f"{{{namespace['w']}}}delText"}
                            )
                            if text.strip():
                                paragraphs.append({"xmlPart": xml_file, "paragraph": number, "text": text})
                                parts.append(text + "\n")
        text = "".join(parts)
        result = {"members": members, "extraction": "zipfile; all raw members retained"}
        if raw.suffix == ".docx":
            result.update(extraction="OOXML ElementTree; all body/table/textbox paragraphs and support parts",
                          paragraphs=paragraphs)
    elif data.startswith(b"%PDF-"):
        reader = PdfReader(raw)
        page_dir = raw.with_suffix("") / "pages"
        page_dir.mkdir(parents=True, exist_ok=True)
        parts, mapping = [], []
        for number, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            page_file = page_dir / f"page_{number:04d}.txt"
            page_file.write_text(text, encoding="utf-8")
            parts.append(f"\n=== PDF PAGE {number} ===\n{text}\n")
            mapping.append({
                "page": number, "textFile": str(page_file.relative_to(ROOT)),
                "sha256": digest(text.encode("utf-8")), "characters": len(text),
            })
        text = "".join(parts)
        result = {"pageCount": len(reader.pages), "pages": mapping,
                  "extraction": "pypdf.page.extract_text; all pages"}
    elif raw.suffix == ".html":
        parser = VisibleText()
        parser.feed(data.decode("utf-8", errors="replace"))
        text = parser.text()
        result = {
            "links": sorted(set(urljoin(asset["finalUrl"], link) for link in parser.links)),
            "extraction": "HTMLParser visible text; scripts/styles/noscript excluded",
        }
    elif raw.suffix in {".txt", ".md", ".json"}:
        text = data.decode("utf-8")
        if text_file == raw:
            text_file = raw.with_name(raw.stem + ".extracted.txt")
        result = {"extraction": "UTF-8 decoded full body"}
    else:
        return {}
    text_file.write_text(text, encoding="utf-8")
    result.update(textFile=str(text_file.relative_to(ROOT)),
                  textCharacters=len(text), textSha256=digest(text.encode("utf-8")))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args()
    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    manifest_file = ROOT / "manifest.json"
    previous = json.loads(manifest_file.read_text()) if manifest_file.exists() else {}
    saved = {entry["id"]: entry for entry in
             previous.get("assets", []) + previous.get("candidateAssets", [])}
    for source in catalog["assets"]:
        if args.only and source["id"] not in args.only:
            continue
        if not args.only and source["id"] not in catalog.get(
            "crawlAssetIds", [item["id"] for item in catalog["assets"]]
        ):
            continue
        entry = dict(source)
        raw = ROOT / entry["file"]
        if not args.refresh and raw.exists() and source["id"] in saved:
            entry = saved[source["id"]]
            if "error" not in entry and digest(raw.read_bytes()) == entry["sha256"]:
                entry.update(extract(entry, raw.read_bytes()))
                print(f"Reused {entry['id']} ({entry['bytes']} bytes)", flush=True)
                continue
        try:
            request = Request(entry["url"], headers={
                "User-Agent": "PublicScriptResearch/1.0",
                "Accept": "text/html,application/pdf,application/zip,*/*",
            })
            with urlopen(request, timeout=60) as response:
                data = response.read()
                entry.update(finalUrl=response.url,
                             contentType=response.headers.get("Content-Type", ""),
                             retrievedAt=datetime.now(timezone.utc).isoformat())
            if data.startswith(b"\x1f\x8b"):
                data = gzip.decompress(data)
            if raw.suffix == ".pdf" and not data.startswith(b"%PDF-"):
                raise ValueError("Publisher response is not a PDF")
            raw.parent.mkdir(parents=True, exist_ok=True)
            raw.write_bytes(data)
            entry.update(bytes=len(data), sha256=digest(data))
            entry.update(extract(entry, data))
            print(f"Saved {entry['id']}: {len(data)} bytes, "
                  f"{entry.get('textCharacters', 0)} text characters", flush=True)
        except Exception as error:
            entry.update(error=str(error), attemptedAt=datetime.now(timezone.utc).isoformat())
            print(f"Failed {entry['id']}: {error}", flush=True)
        saved[source["id"]] = entry
        manifest_file.write_text(json.dumps({
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "scope": "Public materials for local research. Public access does not "
                     "imply permission for commercial adaptation or redistribution.",
            "assets": list(saved.values()), "levels": catalog.get("levels", []),
            "excluded": catalog.get("excluded", []),
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Refresh review metadata even if all downloaded assets were cached.
    result = json.loads(manifest_file.read_text())
    result["levels"] = catalog.get("levels", [])
    result["excluded"] = catalog.get("excluded", [])
    views = []
    for view in catalog.get("textViews", []):
        asset = saved[view["assetId"]]
        body = (ROOT / asset["textFile"]).read_text(encoding="utf-8")
        start = body.index(view["start"])
        end = body.index(view["end"], start + len(view["start"])) if view.get("end") else len(body)
        text = body[start:end]
        target = ROOT / view["file"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        views.append(dict(view, sourceTextFile=asset["textFile"],
                          sourceSha256=asset["sha256"],
                          sourceStartLine=body[:start].count("\n") + 1,
                          sourceEndLine=body[:end].count("\n") + 1,
                          sha256=digest(text.encode("utf-8")), characters=len(text)))
    result["textViews"] = views
    for external_manifest in catalog.get("externalManifests", []):
        external_file = ROOT / external_manifest
        external = json.loads(external_file.read_text(encoding="utf-8"))
        for source in external["assets"]:
            entry = dict(source)
            for key in ("file", "textFile"):
                entry[key] = str((external_file.parent / source[key]).relative_to(ROOT))
            if digest((ROOT / entry["file"]).read_bytes()) != entry["sha256"]:
                raise ValueError(f"External asset checksum mismatch: {entry['id']}")
            entry["importedFromManifest"] = external_manifest
            entry["textSha256"] = digest((ROOT / entry["textFile"]).read_bytes())
            count = entry.pop("pages")
            entry["pageCount"] = count
            entry["pages"] = []
            for number in range(1, count + 1):
                path = external_file.parent / source["id"] / "pages" / f"page_{number:04d}.txt"
                data = path.read_bytes()
                entry["pages"].append({
                    "page": number, "textFile": str(path.relative_to(ROOT)),
                    "characters": len(data.decode("utf-8")), "sha256": digest(data),
                })
            entry["extraction"] = "Parent crawler: pypdf; imported read-only, checksums verified"
            saved[entry["id"]] = entry
    required = {asset_id for level in result["levels"] for asset_id in level["assetIds"]}
    result["assets"] = [entry for key, entry in saved.items() if key in required]
    result["candidateAssets"] = [entry for key, entry in saved.items() if key not in required]
    for level in result["levels"]:
        missing = []
        for asset_id in level["assetIds"]:
            asset = saved.get(asset_id, {})
            if asset.get("error") or not asset.get("sha256") or not asset.get("retrievedAt"):
                missing.append(asset_id)
            elif digest((ROOT / asset["file"]).read_bytes()) != asset["sha256"]:
                missing.append(asset_id + ": checksum mismatch")
        if not (ROOT / level["textFile"]).exists():
            missing.append(level["textFile"])
        level["missingMaterials"] = missing
        level["complete"] = level["reviewComplete"] and not missing
    result["summary"] = {
        "distinctStories": len({level["storyId"] for level in result["levels"]}),
        "completeLevels": sum(level["complete"] for level in result["levels"]),
        "definition": "All published play materials acquired and manually reviewed. "
                      "Native format gaps are disclosed, never filled with invented source content.",
    }
    result["generatedAt"] = datetime.now(timezone.utc).isoformat()
    manifest_file.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
    print(json.dumps(result["summary"], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
