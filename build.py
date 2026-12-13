#!/usr/bin/env python3
"""Genera la web estàtica d'El Forn de Laia a partir de contingut/*.json.

Ús:  python build.py            -> genera _site/
     SITE_URL=https://... python build.py   (per a les etiquetes de previsualització de WhatsApp)

Principi de disseny: un error en el contingut (una foto que falta, un camp buit)
NO ha de bloquejar la publicació. Es mostra un avís i la web es genera igualment.
"""
import datetime as dt
import hashlib
import html
import json
import os
import re
import shutil
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup
from PIL import Image, ImageOps

try:  # fotos HEIC d'iPhone
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

ARREL = Path(__file__).resolve().parent
EIXIDA = ARREL / "_site"
AVISOS = []


def avis(msg):
    AVISOS.append(msg)
    # Format d'anotació de GitHub Actions: apareix destacat al resum de l'execució
    print(f"::warning::{msg}" if os.environ.get("GITHUB_ACTIONS") else f"AVÍS: {msg}")


def llegir_json(nom, per_defecte):
    ruta = ARREL / "contingut" / f"{nom}.json"
    try:
        dades = json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        avis(f"No existeix {ruta.name}; s'usen valors buits.")
        return dict(per_defecte)
    except json.JSONDecodeError as e:
        # Açò sí que és greu: no sabem què publicar. Parem i es manté la versió anterior.
        sys.exit(f"ERROR: {ruta.name} no és JSON vàlid ({e}). No es publica res.")
    return {**per_defecte, **(dades or {})}


def neta_llista(xs):
    return [x.strip() for x in (xs or []) if isinstance(x, str) and x.strip()]


def troba_foto(valor):
    """Pages CMS guarda rutes públiques tipus '/fotos/x.jpg'. Les resolem dins del repositori."""
    if not valor or not isinstance(valor, str):
        return None
    rel = valor.strip().lstrip("/")
    for candidat in (ARREL / rel, ARREL / "fotos" / Path(rel).name):
        if candidat.is_file():
            return candidat
    avis(f"No trobe la foto '{valor}'. Es publica sense ella.")
    return None


def processa_foto(valor, amplaria_max, qualitat):
    ruta = troba_foto(valor)
    if ruta is None:
        return None
    dades = ruta.read_bytes()
    h = hashlib.sha1(dades + f"{amplaria_max}-{qualitat}".encode()).hexdigest()[:8]
    nom = f"{re.sub(r'[^a-z0-9-]+', '-', ruta.stem.lower()).strip('-') or 'foto'}-{h}.webp"
    desti = EIXIDA / "img" / nom
    try:
        with Image.open(ruta) as im:
            im = ImageOps.exif_transpose(im)  # fotos de mòbil: respecta l'orientació
            im = im.convert("RGB")
            if im.width > amplaria_max:
                im = im.resize((amplaria_max, round(im.height * amplaria_max / im.width)), Image.LANCZOS)
            if not desti.exists():
                im.save(desti, "WEBP", quality=qualitat, method=6)
            return {"src": f"img/{nom}", "w": im.width, "h": im.height}
    except Exception as e:  # fitxer corrupte o format no suportat
        avis(f"No s'ha pogut processar la foto '{valor}' ({e}). Es publica sense ella.")
        return None


def imatge_og():
    """Imatge 1200x630 per a la previsualització en WhatsApp/xarxes."""
    font = ARREL / "fixes" / "facana-original.jpg"
    with Image.open(font) as im:
        im = ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"), (1200, 630), Image.LANCZOS, centering=(0.3, 0.55))
        im.save(EIXIDA / "img" / "og.jpg", "JPEG", quality=82, optimize=True, progressive=True)


def enllac_telefon(t):
    digits = re.sub(r"[^\d+]", "", t or "")
    if digits and not digits.startswith("+"):
        digits = "+34" + digits
    return digits


def nl2br(text):
    return Markup("<br>".join(html.escape(l) for l in str(text or "").strip().splitlines()))


def main():
    if EIXIDA.exists():
        shutil.rmtree(EIXIDA)
    (EIXIDA / "img").mkdir(parents=True)
    shutil.copytree(ARREL / "fixes" / "fonts", EIXIDA / "fonts")
    for f in (ARREL / "fixes" / "img").iterdir():
        shutil.copy2(f, EIXIDA / "img" / f.name)
    imatge_og()

    avis_ = llegir_json("avis", {"mostrar": False, "titol": "", "linies": [], "fins": ""})
    avis_["linies"] = [l for l in (avis_.get("linies") or []) if (l.get("text") or l.get("negreta"))]
    if avis_["mostrar"] and not avis_["linies"] and not avis_["titol"]:
        avis_["mostrar"] = False

    temporada = llegir_json("temporada", {"mostrar": False, "titol": "", "text": "", "productes": [], "fins": ""})
    temporada["productes"] = neta_llista(temporada.get("productes"))

    productes = llegir_json("productes", {"intro": "", "categories": [], "galeria": []})
    for c in productes["categories"]:
        c["productes"] = neta_llista(c.get("productes"))
        c["img"] = processa_foto(c.get("foto"), 800, 78)
    productes["categories"] = [c for c in productes["categories"] if (c.get("nom") or "").strip()]
    galeria = []
    for g in productes.get("galeria") or []:
        img = processa_foto(g.get("foto"), 600, 76)
        if img:
            galeria.append({**g, "img": img})
    productes["galeria"] = galeria

    contacte = llegir_json("contacte", {"horari": "", "telefon": "", "nota_encarrecs": ""})

    for clau in ("avis", "temporada"):
        d = avis_ if clau == "avis" else temporada
        if d.get("fins") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d["fins"])):
            avis(f"Data '{d['fins']}' de {clau} no reconeguda; no s'amagarà automàticament.")
            d["fins"] = ""

    site_url = os.environ.get("SITE_URL", "").strip()
    if site_url and not site_url.endswith("/"):
        site_url += "/"

    env = Environment(loader=FileSystemLoader(ARREL), autoescape=select_autoescape(["html"]))
    env.filters["nl2br"] = nl2br
    pagina = env.get_template("plantilla.html").render(
        avis=avis_, temporada=temporada, productes=productes, contacte=contacte,
        tel_link=enllac_telefon(contacte.get("telefon")),
        descripcio="Panaderia, pastisseria i cafeteria artesanal a Vilanova d’Alcolea. Sense additius, millorants ni conservants.",
        site_url=site_url, any=dt.date.today().year,
    )
    (EIXIDA / "index.html").write_text(pagina, encoding="utf-8")

    pes = sum(f.stat().st_size for f in EIXIDA.rglob("*") if f.is_file())
    print(f"Web generada a {EIXIDA} ({pes / 1024:.0f} KB, {len(AVISOS)} avisos)")


if __name__ == "__main__":
    main()
