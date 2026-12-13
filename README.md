# El Forn de Laia — web

Web estàtica generada a partir de fitxers JSON que Laia edita amb [Pages CMS](https://pagescms.org)
i que es publica automàticament a GitHub Pages.

```
contingut/*.json      ← el que edita Laia (avís, temporada, productes, horari/telèfon)
fotos/                ← fotos que puja Laia (originals; el build les redueix i converteix a WebP)
fixes/                ← logos, fonts i fotos fixes (només les toca el tècnic)
plantilla.html        ← plantilla Jinja2 (disseny i textos fixos: qui som, ajudes, adreça)
build.py              ← genera _site/
.pages.yml            ← formulari de Pages CMS
.github/workflows/    ← publicació automàtica
```

## Posada en marxa (una sola vegada)

1. **Repositori públic a GitHub.** GitHub Pages gratuït requereix repositori públic.
   - Opció A (adreça més neta): crea una organització gratuïta `elforndelaia` i dins un repositori
     anomenat `elforndelaia.github.io` → la web quedarà a `https://elforndelaia.github.io/`.
   - Opció B: repositori `elforndelaia` al teu compte → `https://<usuari>.github.io/elforndelaia/`.
2. Puja aquesta carpeta a la branca `main`.
3. Al repositori: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
4. Pestanya **Actions** → «Publicar la web» → *Run workflow* (o fes qualsevol push). En 1-2 minuts
   la web és en línia.
5. Entra a [app.pagescms.org](https://app.pagescms.org) amb GitHub, instal·la l'app de Pages CMS
   en el repositori i obri el projecte. Hauries de veure les quatre seccions del formulari.
6. **Collaborators → Invite** → correu de Laia. Ella no necessita compte de GitHub.
7. Fes una prova amb ella: canviar una línia de l'avís, guardar i comprovar la web en 2 minuts.

## Provar en local

```bash
pip install -r requirements.txt
python build.py                    # genera _site/
python -m http.server -d _site     # http://localhost:8000
```

## Com funciona i què pot fallar

- Cada vegada que Laia guarda, Pages CMS fa un commit → GitHub Actions executa `build.py` → es publica.
- **Errors de contingut no bloquegen la publicació**: una foto que falta o no es pot llegir s'omet
  i apareix un avís (groc) al resum de l'execució a *Actions*.
- **Un JSON trencat sí que para el build** i la web es queda com estava. Amb Pages CMS no hauria de
  passar; només si algú edita el JSON a mà.
- Si Laia diu que un canvi no apareix, mira la pestanya *Actions*. No està clar que GitHub avise
  ningú per correu quan el commit el fa l'app de Pages CMS, així que no hi confies.
- L'avís i la secció de temporada tenen una data «amagar després del dia»: s'amaguen sols amb
  JavaScript al navegador, no cal tornar a publicar.
- Les fotos de mòbil es giren segons l'EXIF, es redueixen (800 px categories, 600 px galeria) i es
  converteixen a WebP. Les HEIC d'iPhone també funcionen.
- **A llarg termini**: els originals es guarden al repositori (3-5 MB per foto de mòbil). GitHub
  recomana repositoris per davall d'1 GB, uns 200-300 fotos. Si algun dia s'hi arriba, cal netejar
  fotos antigues de `fotos/`.

## Què NO pot editar Laia (cal tocar `plantilla.html`)

Qui som, ajudes i logos, adreça, Instagram, foto de la façana i de l'obrador.
