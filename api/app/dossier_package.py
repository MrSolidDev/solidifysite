"""Lectura y validación de paquetes de dossier (formato Solidify v1).

El paquete es el ZIP que genera `npm run dossier:pack`. Las reglas de contenido replican
`tools/dossier/lib/rules.mjs`: si cambias una, cambia la otra.
"""
from __future__ import annotations

import hashlib
import json
import posixpath
import re
import shutil
import stat
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO
from urllib.parse import unquote

FORMAT = 1
KINDS = {"producto", "caso"}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ACCENT_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
THUMB_RE = re.compile(r"^thumbs/slide-\d{2,3}\.webp$")

SOURCE_EXT = {".html", ".css", ".woff2", ".woff", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif", ".avif"}
GENERATED = {"manifest.json", "dossier.pdf", "cover.webp"}
IGNORED_NAMES = {".ds_store", "thumbs.db", "desktop.ini"}

MAX_SOURCE_FILE = 8 * 1024 * 1024
MAX_SOURCE_TOTAL = 40 * 1024 * 1024
MAX_ENTRY = 32 * 1024 * 1024
MAX_TOTAL = 96 * 1024 * 1024
MAX_ENTRIES = 600
MAX_SLIDES = 80

MAGIC: dict[str, tuple[bytes, ...]] = {
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".gif": (b"GIF87a", b"GIF89a"),
    ".woff2": (b"wOF2",),
    ".woff": (b"wOFF",),
    ".pdf": (b"%PDF-",),
}


class PackageError(Exception):
    def __init__(self, errors: list[str], warnings: list[str] | None = None) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors
        self.warnings = warnings or []


@dataclass
class Package:
    manifest: dict
    files: dict[str, bytes]
    warnings: list[str] = field(default_factory=list)

    @property
    def size_bytes(self) -> int:
        return sum(len(data) for data in self.files.values())

    @property
    def source_hash(self) -> str:
        return str(self.manifest["source_hash"])

    @property
    def slide_count(self) -> int:
        return len(self.manifest["slides"])


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, message: str) -> None:
        if message not in self.errors:
            self.errors.append(message)

    def warn(self, message: str) -> None:
        if message not in self.warnings:
            self.warnings.append(message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _ext(path: str) -> str:
    name = path.rsplit("/", 1)[-1]
    return name[name.rfind("."):].lower() if "." in name else ""


def _mb(size: int) -> str:
    return f"{size / 1048576:.1f} MB"


# ---------- reglas de contenido (iguales a rules.mjs) ----------

TAG_RE = re.compile(r"<([a-z][a-z0-9:-]*)\b([^>]*)>", re.IGNORECASE)
RESOURCE_ATTR_RE = re.compile(r"""\s((?:xlink:)?href|src|srcset|poster|data)\s*=\s*["']([^"']*)["']""", re.IGNORECASE)
REFERENCE_ATTR_RE = re.compile(r"""\s((?:xlink:)?href|src|srcset|poster)\s*=\s*["']([^"']*)["']""", re.IGNORECASE)
CSS_URL_RE = re.compile(r"""url\(\s*["']?([^"')]+)["']?\s*\)""", re.IGNORECASE)
EXTERNAL_RE = re.compile(r"^\s*(https?:)?//", re.IGNORECASE)
SCHEME_RE = re.compile(r"^([a-z][a-z0-9+.-]*:|//|#)", re.IGNORECASE)
META_RE = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)


def read_metas(html: str) -> dict[str, str]:
    metas: dict[str, str] = {}
    for tag in META_RE.findall(html):
        name = re.search(r"""\bname\s*=\s*["']solidify:([a-z-]+)["']""", tag, re.IGNORECASE)
        content = re.search(r"""\bcontent\s*=\s*"([^"]*)"|\bcontent\s*=\s*'([^']*)'""", tag, re.IGNORECASE)
        if name and content:
            metas[name.group(1).lower()] = (content.group(1) if content.group(1) is not None else content.group(2)).strip()
    return metas


def check_css_text(path: str, text: str, report: Report) -> None:
    for url in CSS_URL_RE.findall(text):
        if EXTERNAL_RE.match(url.strip()):
            report.error(f"{path}: url({url}) carga un recurso externo.")
    if re.search(r"@import\b", text, re.IGNORECASE):
        report.error(f"{path}: @import no está permitido; usa <link> a archivos locales.")
    if re.search(r"expression\s*\(|behavior\s*:|-moz-binding", text, re.IGNORECASE):
        report.error(f"{path}: contiene CSS ejecutable, no permitido.")


def check_markup(path: str, text: str, report: Report) -> None:
    where = f"{path}:"
    if re.search(r"<script\b", text, re.IGNORECASE):
        report.error(f"{where} contiene <script>. El formato no admite código.")
    handler = re.search(r"<[a-z][^>]*\s(on[a-z]+)\s*=", text, re.IGNORECASE)
    if handler:
        report.error(f"{where} contiene el atributo {handler.group(1)}=. El formato no admite código.")
    embed = re.search(r"<(iframe|frame|object|embed|form|base|applet)\b", text, re.IGNORECASE)
    if embed:
        report.error(f"{where} contiene <{embed.group(1)}>, no permitido.")
    if re.search(r"<meta[^>]+http-equiv", text, re.IGNORECASE):
        report.error(f"{where} contiene <meta http-equiv>, no permitido.")
    if re.search(r"javascript:", text, re.IGNORECASE):
        report.error(f"{where} contiene un enlace javascript:.")
    placeholder = re.search(r"\{\{[A-Z_]+\}\}", text)
    if placeholder:
        report.error(f"{where} quedó el marcador {placeholder.group(0)} de la plantilla.")
    for tag, attrs in TAG_RE.findall(text):
        if tag.lower() == "a":
            continue
        for attr, value in RESOURCE_ATTR_RE.findall(attrs):
            if EXTERNAL_RE.match(value):
                report.error(f'{where} <{tag} {attr}="{value}"> carga un recurso externo.')
    check_css_text(path, text, report)


def local_references(path: str, text: str) -> list[tuple[str, str | None]]:
    base = posixpath.dirname(path)
    refs: list[tuple[str, str | None]] = []

    def add(raw: str) -> None:
        value = raw.strip().split("#")[0].split("?")[0]
        if not value or SCHEME_RE.match(raw.strip()):
            return
        if value.startswith("/"):
            refs.append((raw, None))
            return
        refs.append((raw, posixpath.normpath(posixpath.join(base, unquote(value)))))

    for tag, attrs in TAG_RE.findall(text):
        if tag.lower() == "a":
            continue
        for attr, value in REFERENCE_ATTR_RE.findall(attrs):
            if attr.lower() == "srcset":
                for part in value.split(","):
                    if part.strip():
                        add(part.strip().split()[0])
            else:
                add(value)
    for url in CSS_URL_RE.findall(text):
        add(url)
    return refs


# ---------- lectura del ZIP ----------

def _safe_name(name: str) -> str | None:
    """Devuelve la ruta normalizada o None si es peligrosa."""
    if not name or "\\" in name or name.startswith("/") or ":" in name or "\x00" in name:
        return None
    parts = name.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return None
    return name


def _read_entries(fileobj: BinaryIO, report: Report) -> dict[str, bytes]:
    try:
        archive = zipfile.ZipFile(fileobj)
    except (zipfile.BadZipFile, OSError):
        raise PackageError(["El archivo no es un ZIP válido."])

    files: dict[str, bytes] = {}
    with archive:
        infos = archive.infolist()
        if len(infos) > MAX_ENTRIES:
            raise PackageError([f"El ZIP tiene {len(infos)} archivos; el máximo es {MAX_ENTRIES}."])
        declared = sum(info.file_size for info in infos)
        if declared > MAX_TOTAL:
            raise PackageError([f"El ZIP descomprimido pesa {_mb(declared)}; el máximo es {_mb(MAX_TOTAL)}."])

        total = 0
        for info in infos:
            if info.is_dir():
                continue
            leaf = info.filename.rsplit("/", 1)[-1].lower()
            if info.filename.startswith("__MACOSX/") or leaf in IGNORED_NAMES:
                continue
            name = _safe_name(info.filename)
            if name is None:
                report.error(f'"{info.filename}": ruta no permitida dentro del ZIP.')
                continue
            if info.flag_bits & 0x1:
                report.error(f"{name}: el ZIP no puede estar cifrado.")
                continue
            if stat.S_ISLNK(info.external_attr >> 16):
                report.error(f"{name}: el ZIP no puede contener enlaces simbólicos.")
                continue
            if name in files:
                report.error(f"{name}: aparece dos veces en el ZIP.")
                continue
            if info.file_size > MAX_ENTRY:
                report.error(f"{name}: pesa {_mb(info.file_size)}; el máximo es {_mb(MAX_ENTRY)}.")
                continue
            try:
                with archive.open(info) as entry:
                    data = entry.read(MAX_ENTRY + 1)
            except (zipfile.BadZipFile, OSError, NotImplementedError, RuntimeError):
                report.error(f"{name}: no se pudo leer (ZIP dañado o compresión no soportada).")
                continue
            # El tamaño declarado puede mentir: se cuenta lo realmente leído.
            if len(data) > MAX_ENTRY:
                report.error(f"{name}: pesa más de {_mb(MAX_ENTRY)}.")
                continue
            total += len(data)
            if total > MAX_TOTAL:
                raise PackageError([f"El ZIP descomprimido pesa más de {_mb(MAX_TOTAL)}."])
            files[name] = data
    return files


def _check_magic(path: str, data: bytes, report: Report) -> None:
    ext = _ext(path)
    if ext == ".webp":
        ok = data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    elif ext == ".avif":
        ok = data[4:8] == b"ftyp"
    elif ext in MAGIC:
        ok = data.startswith(MAGIC[ext])
    else:
        return
    if not ok:
        report.error(f"{path}: el contenido no corresponde a un archivo {ext}.")


def _decode(path: str, data: bytes, report: Report) -> str | None:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        report.error(f"{path}: debe estar guardado en UTF-8.")
        return None


def _check_manifest(files: dict[str, bytes], report: Report) -> dict | None:
    raw = files.get("manifest.json")
    if raw is None:
        report.error("Falta manifest.json. Genera el paquete con npm run dossier:pack.")
        return None
    try:
        manifest = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        report.error("manifest.json no es JSON válido.")
        return None
    if not isinstance(manifest, dict):
        report.error("manifest.json debe ser un objeto.")
        return None

    if manifest.get("format") != FORMAT:
        report.error(f"Formato {manifest.get('format')!r} no soportado; este servidor acepta el formato {FORMAT}.")
    slug = manifest.get("slug")
    if not isinstance(slug, str) or not SLUG_RE.match(slug) or len(slug) > 160:
        report.error("manifest.json: slug inválido.")
    if manifest.get("kind") not in KINDS:
        report.error(f"manifest.json: kind debe ser {', '.join(sorted(KINDS))}.")
    for key, limit in (("name", 200), ("tagline", 300)):
        value = manifest.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            report.error(f"manifest.json: {key} es obligatorio (máximo {limit} caracteres).")
    accent = manifest.get("accent")
    if accent is not None and (not isinstance(accent, str) or not ACCENT_RE.match(accent)):
        report.error("manifest.json: accent debe ser un color #rrggbb.")
    for key in ("stack", "tags"):
        value = manifest.get(key, [])
        if not isinstance(value, list) or not all(isinstance(item, str) and len(item) <= 80 for item in value) or len(value) > 30:
            report.error(f"manifest.json: {key} debe ser una lista de textos.")
    for key in ("status", "audience", "title", "description"):
        value = manifest.get(key)
        if value is not None and (not isinstance(value, str) or len(value) > 500):
            report.error(f"manifest.json: {key} debe ser texto.")
    if manifest.get("entry") != "index.html" or manifest.get("pdf") != "dossier.pdf" or manifest.get("cover") != "cover.webp":
        report.error("manifest.json: entry, pdf y cover deben ser index.html, dossier.pdf y cover.webp.")
    if not isinstance(manifest.get("source_hash"), str) or not re.fullmatch(r"[0-9a-f]{64}", manifest["source_hash"]):
        report.error("manifest.json: falta source_hash.")
    if not isinstance(manifest.get("warnings", []), list):
        report.error("manifest.json: warnings debe ser una lista.")

    slides = manifest.get("slides")
    if not isinstance(slides, list) or not slides:
        report.error("manifest.json: no hay láminas.")
    elif len(slides) > MAX_SLIDES:
        report.error(f"El dossier tiene {len(slides)} láminas; el máximo es {MAX_SLIDES}.")
    else:
        for position, slide in enumerate(slides, start=1):
            if not isinstance(slide, dict) or slide.get("index") != position:
                report.error(f"manifest.json: la lámina {position} está mal numerada.")
                continue
            title = slide.get("title")
            if not isinstance(title, str) or not title.strip() or len(title) > 200:
                report.error(f"manifest.json: la lámina {position} no tiene título.")
            thumb = slide.get("thumb")
            if not isinstance(thumb, str) or not THUMB_RE.match(thumb) or thumb not in files:
                report.error(f"La miniatura de la lámina {position} no está en el paquete.")

    listed = manifest.get("files")
    if not isinstance(listed, list) or not all(
        isinstance(item, dict) and isinstance(item.get("path"), str) and isinstance(item.get("sha256"), str) and isinstance(item.get("size"), int)
        for item in listed
    ):
        report.error("manifest.json: la lista de archivos es inválida.")
        return None
    return manifest


def read_package(fileobj: BinaryIO) -> Package:
    report = Report()
    files = _read_entries(fileobj, report)
    if report.errors:
        raise PackageError(report.errors, report.warnings)

    manifest = _check_manifest(files, report)
    if manifest is None or report.errors:
        raise PackageError(report.errors, report.warnings)

    # Integridad: cada archivo fuente coincide con lo que registró el empaquetado.
    generated = set(GENERATED) | {slide["thumb"] for slide in manifest["slides"]}
    for name in sorted(generated):
        if name not in files:
            report.error(f"Falta {name} en el paquete.")
    listed = {item["path"]: item for item in manifest["files"]}
    sources = {name: data for name, data in files.items() if name not in generated}
    for name, data in sources.items():
        item = listed.get(name)
        if item is None:
            report.error(f"{name}: no viene del empaquetado. Vuelve a correr npm run dossier:pack.")
        elif item["sha256"] != sha256(data) or item["size"] != len(data):
            report.error(f"{name}: cambió después de empaquetar. Vuelve a correr npm run dossier:pack.")
    for name in listed:
        if name not in sources:
            report.error(f"{name}: está en el manifiesto pero no en el ZIP.")
    expected_hash = sha256("\n".join(f"{item['path']}:{item['sha256']}" for item in manifest["files"]).encode("utf-8"))
    if manifest["source_hash"] != expected_hash:
        report.error("manifest.json: source_hash no coincide con la lista de archivos.")

    # Contenido.
    source_total = 0
    for name, data in sources.items():
        ext = _ext(name)
        source_total += len(data)
        if ext not in SOURCE_EXT:
            report.error(f"{name}: tipo de archivo no permitido ({ext or 'sin extensión'}).")
            continue
        if len(data) > MAX_SOURCE_FILE:
            report.error(f"{name}: pesa {_mb(len(data))}; el máximo por archivo es {_mb(MAX_SOURCE_FILE)}.")
        if re.search(r"\s", name):
            report.error(f"{name}: el nombre tiene espacios.")
        if ext == ".html" and name != "index.html":
            report.error(f"{name}: solo se admite un HTML, index.html.")
        if name.startswith("thumbs/"):
            report.error(f"{name}: thumbs/ está reservado para las miniaturas.")
        _check_magic(name, data, report)
        if ext in {".html", ".svg"}:
            text = _decode(name, data, report)
            if text is not None:
                check_markup(name, text, report)
        elif ext == ".css":
            text = _decode(name, data, report)
            if text is not None:
                check_css_text(name, text, report)
    if source_total > MAX_SOURCE_TOTAL:
        report.error(f"El dossier pesa {_mb(source_total)}; el máximo es {_mb(MAX_SOURCE_TOTAL)}.")
    for name in generated & files.keys():
        _check_magic(name, files[name], report)

    # Referencias locales (distinguen mayúsculas, como el servidor).
    for name, data in sources.items():
        if _ext(name) not in {".html", ".css", ".svg"}:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        for raw, resolved in local_references(name, text):
            if resolved is None:
                report.error(f'{name}: "{raw}" es una ruta absoluta; usa rutas relativas.')
            elif resolved.startswith(".."):
                report.error(f'{name}: "{raw}" sale de la carpeta del dossier.')
            elif resolved not in sources:
                report.error(f'{name}: "{raw}" no existe en el paquete.')

    # Metadatos del HTML contra el manifiesto.
    index = sources.get("index.html")
    if index is None:
        report.error("Falta index.html.")
    else:
        metas = read_metas(index.decode("utf-8", errors="replace"))
        if metas.get("format") != str(FORMAT):
            report.error(f'index.html: falta <meta name="solidify:format" content="{FORMAT}">.')
        for key in ("slug", "kind", "name", "tagline"):
            if metas.get(key) != manifest.get(key):
                report.error(f"index.html: solidify:{key} no coincide con manifest.json.")
        if not re.search(r"""<link[^>]+href=["']dossier\.css["']""", index.decode("utf-8", errors="replace"), re.IGNORECASE):
            report.error("index.html no enlaza dossier.css.")

    if report.errors:
        raise PackageError(report.errors, report.warnings)

    warnings = [str(item) for item in manifest.get("warnings", [])][:50] + report.warnings
    return Package(manifest=manifest, files=files, warnings=warnings)


def write_package(package: Package, target: Path) -> None:
    """Escribe el paquete en `target` (que no debe existir) de forma atómica."""
    staging = target.with_name(f".{target.name}.staging")
    shutil.rmtree(staging, ignore_errors=True)
    try:
        for name, data in package.files.items():
            path = staging.joinpath(*name.split("/"))
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as output:
                output.write(data)
        target.parent.mkdir(parents=True, exist_ok=True)
        staging.rename(target)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise
