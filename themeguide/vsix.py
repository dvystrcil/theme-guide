"""Read a colour theme out of a local VS Code extension (.vsix). A port of the reading half of
web/vsix.js, with the same limits: members capped in size and count, theme paths kept inside
extension/, the theme's "include" chain followed at most MAX_INCLUDES deep, nothing run."""
from __future__ import annotations

import json
import posixpath
import zipfile

from themeguide.roles import strip_jsonc

MAX_MEMBER = 4 << 20
MAX_INCLUDES = 8
MAX_ENTRIES = 10000


class VsixError(ValueError):
    pass


def _read_json(z: zipfile.ZipFile, name: str):
    try:
        info = z.getinfo(name)
    except KeyError:
        raise VsixError(f"{name} is not in the extension") from None
    if info.file_size > MAX_MEMBER:
        raise VsixError(f"{name} is too large")
    with z.open(info) as f:
        data = f.read(MAX_MEMBER + 1)
    if len(data) > MAX_MEMBER:
        raise VsixError(f"{name} is too large")
    try:
        return json.loads(strip_jsonc(data.decode("utf-8-sig")))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise VsixError(f"{name}: not JSON ({e})") from None


def _member(base: str, rel) -> str:
    if not isinstance(rel, str) or not rel or "\\" in rel or "\0" in rel or rel.startswith("/"):
        raise VsixError(f"bad path {json.dumps(rel)}")
    p = posixpath.normpath(f"{base}/{rel}")
    if not p.startswith("extension/"):
        raise VsixError(f"path {json.dumps(rel)} points outside the extension")
    return p


def _open(path) -> zipfile.ZipFile:
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        raise VsixError("not a .vsix (zip)") from None
    if len(z.infolist()) > MAX_ENTRIES:
        raise VsixError("not a .vsix (zip): too many entries")
    return z


def list_themes(path) -> list[dict]:
    with _open(path) as z:
        pkg = _read_json(z, "extension/package.json")
    themes = pkg.get("contributes", {}).get("themes") if isinstance(pkg, dict) else None
    if not isinstance(themes, list) or not themes:
        raise VsixError("this extension has no colour themes")
    return [{"index": i, "label": str(t.get("label") or t.get("id") or f"theme {i + 1}")[:200],
             "uiTheme": str(t.get("uiTheme") or ""), "path": t.get("path")}
            for i, t in enumerate(themes) if isinstance(t, dict)]


def load_theme(path, index: int) -> dict:
    """the VS Code theme object for contributes.themes[index], include chain merged"""
    themes = list_themes(path)
    t = next((x for x in themes if x["index"] == index), None)
    if t is None:
        raise VsixError("no such theme in this extension")
    chain, seen = [], set()
    with _open(path) as z:
        p = _member("extension", t["path"])
        while p:
            if p in seen or len(chain) >= MAX_INCLUDES:
                raise VsixError("theme include chain loops or is too long")
            seen.add(p)
            doc = _read_json(z, p)
            if not isinstance(doc, dict):
                raise VsixError(f"{p}: not a theme object")
            chain.append(doc)
            p = _member(posixpath.dirname(p), doc["include"]) if doc.get("include") else None
    colors = {}
    for doc in reversed(chain):
        c = doc.get("colors")
        if isinstance(c, dict):
            colors.update({k: v for k, v in c.items() if isinstance(v, str) and len(v) <= 64})
    top = chain[0]
    ty = str(top.get("type") or "").lower()
    if ty not in ("light", "dark", "hc-light", "hc-black"):
        ty = {"vs": "light", "vs-dark": "dark", "hc-black": "dark", "hc-light": "light"}.get(t["uiTheme"], "")
    ty = "light" if ty in ("light", "hc-light") else "dark"
    return {"name": str(top.get("name") or t["label"])[:200], "type": ty, "colors": colors}
