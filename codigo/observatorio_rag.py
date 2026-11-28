# =============================================================================
# Observatorio estadístico + consulta RAG (un solo archivo HTML, sin servidor)
# Uso de tecnologías digitales y participación laboral femenina, Colombia 2019–2024
#
# Entradas:
#   1. resultados/observatorio_datos.json  (lo produce metodos_confrontados_ecv.py)
#   2. Carpeta CORPUS con los documentos que se pueden consultar: el artículo final
#      en español y en inglés (.docx, .pdf, .md o .txt) y, si se desea, la
#      propuesta y otros documentos del proyecto. Para marcar el idioma, el nombre
#      del archivo puede terminar en _es o _en; si no, se detecta por el texto.
# Salida:
#   observatorio_participacion_digital.html  (se abre en cualquier navegador)
#
# La consulta RAG funciona sin internet: (i) recuperación BM25 de los pasajes
# más pertinentes en el idioma elegido y (ii) respuesta extractiva que solo usa
# frases de esos pasajes, con la cita [n] de cada una. No inventa contenido.
# Uso en Colab:  !pip -q install pypdf   y luego   %run observatorio_rag.py
# =============================================================================
import os, re, sys, json, zipfile, html, unicodedata, datetime

DATOS = os.environ.get("OBS_DATOS", "resultados_entrega_final/observatorio_datos.json")
if os.path.isdir("/content/drive/MyDrive/ECV_entrega_final"):
    DATOS = os.environ.get("OBS_DATOS", "/content/drive/MyDrive/ECV_entrega_final/resultados/observatorio_datos.json")
CORPUS = os.environ.get("OBS_CORPUS", os.path.join(os.path.dirname(DATOS) or ".", "..", "corpus"))
SALIDA = os.environ.get("OBS_SALIDA", "observatorio_participacion_digital.html")
PALABRAS_PASAJE = 140
# Geometría de departamentos (MGN-DANE vía gist público de J. Guerra). Se descarga al generar el HTML
# y queda incrustada; si no hay conexión, el observatorio usa un mapa de mosaico.
GEO_URLS = [
    "https://gist.githubusercontent.com/john-guerra/43c7656821069d00dcbc/raw/3aadedf47badbdac823b00dbe259f6bc6d9e1899/colombia.geo.json",
    "https://gist.github.com/john-guerra/43c7656821069d00dcbc/raw/3aadedf47badbdac823b00dbe259f6bc6d9e1899/colombia.geo.json",
]
GEO_LOCAL = os.environ.get("OBS_GEO", "")          # ruta opcional a un GeoJSON de departamentos
AUTORES = [("Jennifer Valentina Chicaiza Obando", "0009-0006-4417-7571"),
           ("María Camila Guerrero Martínez", "0009-0001-5245-1191"),
           ("Andrés Rodrigo Meneses Ortega", "0009-0000-5077-2736")]
DEPTOS = {5: "Antioquia", 8: "Atlántico", 11: "Bogotá D. C.", 13: "Bolívar", 15: "Boyacá", 17: "Caldas",
          18: "Caquetá", 19: "Cauca", 20: "Cesar", 23: "Córdoba", 25: "Cundinamarca", 27: "Chocó",
          41: "Huila", 44: "La Guajira", 47: "Magdalena", 50: "Meta", 52: "Nariño",
          54: "Norte de Santander", 63: "Quindío", 66: "Risaralda", 68: "Santander", 70: "Sucre",
          73: "Tolima", 76: "Valle del Cauca", 81: "Arauca", 85: "Casanare", 86: "Putumayo",
          88: "San Andrés", 91: "Amazonas", 94: "Guainía", 95: "Guaviare", 97: "Vaupés", 99: "Vichada"}

META = {
    "titulo_es": "Observatorio de tecnologías digitales y participación laboral femenina en Colombia, 2019–2024",
    "titulo_en": "Observatory of digital technologies and female labor force participation in Colombia, 2019–2024",
    "autores": "Chicaiza Obando, J. V., Guerrero Martínez, M. C., y Meneses Ortega, A. R.",
    "afiliacion_es": "Programa de Economía, Universidad de Nariño · Seminario de Investigación Regional II",
    "afiliacion_en": "Economics Program, Universidad de Nariño · Regional Research Seminar II",
    "fuente": "DANE, Encuesta Nacional de Calidad de Vida (ECV) 2019–2024, microdatos anonimizados. Cálculos de los autores con factores de expansión.",
    "fuente_en": "DANE, National Quality of Life Survey (ECV) 2019–2024, anonymized microdata. Authors' calculations with expansion factors.",
}


# ----------------------------- lectura del corpus -----------------------------
def leer_docx(ruta):
    """Párrafos de un .docx sin dependencias (document.xml). Detecta títulos por estilo."""
    with zipfile.ZipFile(ruta) as z:
        xml = z.read("word/document.xml").decode("utf8")
    salida = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
        estilo = re.search(r'<w:pStyle w:val="([^"]+)"', p)
        texto = "".join(re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", p, flags=re.S))
        texto = html.unescape(texto).strip()
        if texto:
            es_titulo = bool(estilo and re.match(r"(Heading|Ttulo|Titulo|Título)", estilo.group(1), re.I))
            salida.append((texto, es_titulo))
    return salida


def leer_pdf(ruta):
    from pypdf import PdfReader
    lineas = []
    for pag in PdfReader(ruta).pages:
        lineas += (pag.extract_text() or "").splitlines()
    # Reconstruye párrafos: une líneas cortadas; una línea corta numerada es título
    salida, buf = [], []
    for ln in lineas:
        ln = ln.strip()
        if not ln or re.fullmatch(r"\d{1,3}", ln) or re.search(r"\.{5,}", ln):   # vacía, n.º de página o índice
            continue
        titulo = len(ln) < 90 and re.match(r"^(\d+(\.\d+)*\.?\s+\S|Resumen$|Abstract$|Referencias$|References$)", ln)
        if titulo:
            if buf: salida.append((" ".join(buf), False)); buf = []
            salida.append((ln, True))
        else:
            buf.append(ln)
            if ln.endswith((".", ":", "?")) and len(" ".join(buf)) > 400:
                salida.append((" ".join(buf), False)); buf = []
    if buf: salida.append((" ".join(buf), False))
    return salida


def leer_texto(ruta):
    salida = []
    for bloque in re.split(r"\n\s*\n", open(ruta, encoding="utf8").read()):
        b = bloque.strip()
        if b:
            salida.append((b.lstrip("# ").strip(), b.startswith("#")))
    return salida


ES = set("de la que el en y los las del se por un una con para es al lo como más su sus entre sobre este esta".split())
EN = set("the of and to in is that for on with as by this are from be an at which their was".split())


def idioma(nombre, textos):
    base = os.path.splitext(os.path.basename(nombre))[0].lower()
    if base.endswith(("_en", "-en", " en", "_english", "_ingles", "_inglés")): return "en"
    if base.endswith(("_es", "-es", " es", "_espanol", "_español")): return "es"
    pal = re.findall(r"[a-záéíóúñ]+", " ".join(textos[:200]).lower())
    return "en" if sum(p in EN for p in pal) > sum(p in ES for p in pal) else "es"


def pasajes(ruta):
    ext = os.path.splitext(ruta)[1].lower()
    pars = leer_docx(ruta) if ext == ".docx" else leer_pdf(ruta) if ext == ".pdf" else leer_texto(ruta)
    lang = idioma(ruta, [t for t, _ in pars])
    doc = os.path.splitext(os.path.basename(ruta))[0]
    out, sec, buf = [], "", []

    def cerrar():
        if buf:
            txt = " ".join(buf)
            out.append({"doc": doc, "lang": idioma("", [txt]) if len(txt.split()) > 25 else lang, "sec": sec, "text": txt})
            buf.clear()
    for texto, es_titulo in pars:
        if es_titulo:
            cerrar(); sec = texto[:120]; continue
        if len(" ".join(buf + [texto]).split()) > PALABRAS_PASAJE and buf:
            cerrar()
        buf.append(texto)
    cerrar()
    return out


def construir_corpus(carpeta):
    if not os.path.isdir(carpeta):
        print(f"AVISO: no existe la carpeta de corpus {carpeta}; la consulta quedará vacía.")
        return []
    corpus = []
    for f in sorted(os.listdir(carpeta)):
        if f.lower().endswith((".docx", ".pdf", ".md", ".txt")) and not f.startswith("~$"):
            p = pasajes(os.path.join(carpeta, f))
            corpus += p
            print(f"  corpus: {f} → {len(p)} pasajes ({p[0]['lang'] if p else '—'})")
    for i, c in enumerate(corpus):
        c["id"] = i
    return corpus


# ------------------------------- geometría -----------------------------------
def _norm(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", t)


def _simplificar(geom, dec=3):
    """Redondea coordenadas y quita puntos repetidos para aligerar el HTML."""
    def anillo(r):
        out = []
        for x, y in r:
            p = [round(x, dec), round(y, dec)]
            if not out or p != out[-1]:
                out.append(p)
        return out
    if geom["type"] == "Polygon":
        return {"type": "Polygon", "coordinates": [anillo(r) for r in geom["coordinates"]]}
    if geom["type"] == "MultiPolygon":
        return {"type": "MultiPolygon", "coordinates": [[anillo(r) for r in pol] for pol in geom["coordinates"]]}
    return None


def geometria():
    texto = None
    if GEO_LOCAL and os.path.exists(GEO_LOCAL):
        texto = open(GEO_LOCAL, encoding="utf8").read()
    else:
        import urllib.request
        for url in GEO_URLS:
            try:
                texto = urllib.request.urlopen(url, timeout=30).read().decode("utf8")
                break
            except Exception as e:
                print(f"  geometría no descargada de {url[:60]}…: {type(e).__name__}")
    if not texto:
        print("  AVISO: sin geometría; el mapa será de mosaico.")
        return []
    nombres = {_norm(v): k for k, v in DEPTOS.items()}
    nombres.update({"bogota": 11, "sanandres": 88, "guajira": 44, "valle": 76, "nortesantander": 54})
    out = []
    for f in json.loads(texto).get("features", []):
        p, code = f.get("properties", {}) or {}, None
        for k, v in p.items():
            if k.upper() in ("DPTO", "DPTO_CCDGO", "COD_DPTO", "CODIGO_DPTO", "DPTO_CODE"):
                try:
                    code = int(str(v)); break
                except ValueError:
                    pass
        if code not in DEPTOS:
            code = None
            for v in p.values():
                if isinstance(v, str) and len(_norm(v)) > 3:
                    n = _norm(v)
                    cand = [nn for nn in nombres if nn == n or nn in n]
                    if cand:
                        code = nombres[max(cand, key=len)]; break
        g = _simplificar(f.get("geometry") or {"type": ""}) if code else None
        if g:
            out.append({"code": code, "g": g})
    print(f"  geometría: {len(out)} departamentos ({len({o['code'] for o in out})} códigos distintos)")
    return out


def incrustar(obj):
    """JSON seguro dentro de <script type="application/json">."""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


# --------------------------------- plantilla ----------------------------------
PLANTILLA = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Observatorio · participación laboral femenina y tecnologías digitales</title>
<style>
:root{--ink:#1d2433;--ink2:#4a5568;--line:#dfe3ea;--bg:#ffffff;--soft:#f4f6f9;
--a:#1f5f8b;--b:#c2672b;--c:#5b7f3a;--d:#7a5c99;--neg:#a33b3b}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{padding:22px 28px 10px;border-bottom:1px solid var(--line)}
.kick{font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:var(--ink2)}
h1{font-size:22px;margin:4px 0 6px;line-height:1.25}
.top{display:flex;justify-content:space-between;gap:16px;align-items:flex-start;flex-wrap:wrap}
.lang button,.tabs a{font:inherit;border:1px solid var(--line);background:#fff;padding:5px 12px;border-radius:6px;cursor:pointer;color:var(--ink)}
.lang button[aria-pressed=true]{background:var(--ink);color:#fff;border-color:var(--ink)}
nav.tabs{display:flex;gap:6px;padding:10px 28px;border-bottom:1px solid var(--line);flex-wrap:wrap}
.tabs a{text-decoration:none}.tabs a[aria-current=page]{background:var(--soft);border-color:var(--ink2);font-weight:600}
main{padding:18px 28px 40px;max-width:1180px}
section[hidden]{display:none}
h2{font-size:17px;margin:22px 0 4px}.sub{color:var(--ink2);margin:0 0 10px;font-size:14px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:8px 0 4px}
.kpi{border:1px solid var(--line);border-radius:8px;padding:12px 14px}.kpi b{display:block;font-size:26px;font-variant-numeric:tabular-nums}
.kpi span{font-size:13px;color:var(--ink2)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}@media(max-width:860px){.grid2{grid-template-columns:1fr}}
.chart{width:100%;height:300px;position:relative}.chart svg{width:100%;height:100%;display:block}
.leg{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:var(--ink2);margin:4px 0}.leg i{display:inline-block;width:14px;height:3px;vertical-align:middle;margin-right:5px}
.tip{position:absolute;pointer-events:none;background:var(--ink);color:#fff;font-size:12px;padding:6px 8px;border-radius:5px;white-space:nowrap}
table{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:right}th:first-child,td:first-child{text-align:left}#t-m th:nth-child(2){text-align:left}
th{cursor:pointer;background:var(--soft);font-weight:600}td.low{color:var(--ink2);font-style:italic}
select,input[type=search]{font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:6px}
.note{font-size:12.5px;color:var(--ink2);margin-top:6px}
.q{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}.q input{flex:1;min-width:260px}
.q button{font:inherit;padding:6px 14px;border-radius:6px;border:1px solid var(--ink);background:var(--ink);color:#fff;cursor:pointer}
.ans{border-left:3px solid var(--a);background:var(--soft);padding:10px 14px;margin:10px 0;border-radius:0 6px 6px 0}
.card{border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin:8px 0}
.card .meta{font-size:12px;color:var(--ink2);margin-bottom:4px}.card mark{background:#fde9a8}
.bar{height:3px;background:var(--line);border-radius:2px;margin-bottom:6px}.bar i{display:block;height:100%;background:var(--a);border-radius:2px}
dl dt{font-weight:600;margin-top:10px}dl dd{margin:2px 0 0 0;color:var(--ink2)}
.form label{display:block;margin:8px 0 2px;font-size:13px;color:var(--ink2)}.form select,.form input{width:100%}
.dep{stroke:#fff;stroke-width:.6;cursor:pointer}.dep:hover,.dep.sel{stroke:var(--ink);stroke-width:1.6}
.au a{color:var(--a)}
footer{padding:16px 28px;border-top:1px solid var(--line);font-size:12.5px;color:var(--ink2)}
</style>
</head>
<body>
<header><div class="top"><div><div class="kick" data-t="kick"></div><h1 data-t="titulo"></h1><div class="sub" data-t="afil"></div></div>
<div class="lang"><button data-l="es">ES</button> <button data-l="en">EN</button></div></div></header>
<nav class="tabs"><a href="#obs" data-t="tab1"></a><a href="#autores" data-t="tabA"></a><a href="#mapa" data-t="tabM"></a><a href="#est" data-t="tabE"></a><a href="#met" data-t="tab2"></a><a href="#sim" data-t="tabS"></a><a href="#rag" data-t="tab3"></a><a href="#ficha" data-t="tab4"></a></nav>
<main>
<section id="obs">
  <div class="kpis" id="kpis"></div>
  <div class="grid2">
    <div><h2 data-t="h_ev"></h2><p class="sub" data-t="s_ev"></p><div class="leg" id="leg-ev"></div><div class="chart" id="g-ev"></div></div>
    <div><h2 data-t="h_br"></h2><p class="sub" data-t="s_br"></p><div class="leg" id="leg-br"></div><div class="chart" id="g-br"></div></div>
  </div>
</section>
<section id="autores" hidden><h2 data-t="h_au"></h2><p class="sub" data-t="s_au"></p><div class="kpis" id="au"></div></section>
<section id="mapa" hidden>
  <h2 data-t="h_map"></h2><p class="sub" data-t="s_map"></p>
  <div class="q"><label><span data-t="ind"></span> <select id="map-ind"><option value="TGP_mujeres" data-t="tgp"></option><option value="uso_digital" data-t="uso"></option></select></label>
  <label><span data-t="anio"></span> <select id="sel-anio"></select></label></div>
  <div class="grid2"><div><div class="chart" id="g-map" style="height:520px"></div><div class="leg" id="leg-map"></div></div>
  <div><div class="q"><label><span data-t="depto"></span> <select id="sel-dep"></select></label></div>
  <div class="leg" id="leg-dep"></div><div class="chart" id="g-dep"></div>
  <div style="max-height:300px;overflow:auto"><table id="t-dep"></table></div></div></div>
  <p class="note" data-t="n_prec"></p><p class="note" id="map-src"></p>
</section>
<section id="est" hidden>
  <h2 data-t="h_est"></h2><p class="sub" data-t="s_est"></p>
  <div class="q"><label><span data-t="dim"></span> <select id="est-dim"></select></label>
  <label><span data-t="ind"></span> <select id="est-ind"><option value="TGP_mujeres" data-t="tgp"></option><option value="uso_digital" data-t="uso"></option></select></label></div>
  <div class="leg" id="leg-est"></div><div class="chart" id="g-est" style="height:340px"></div>
</section>
<section id="sim" hidden>
  <h2 data-t="h_sim"></h2><p class="sub" data-t="s_sim"></p>
  <div class="grid2"><div id="sim-form"></div><div><div class="kpis" id="sim-out"></div><p class="note" data-t="n_sim"></p></div></div>
</section>
<section id="met" hidden>
  <h2 data-t="h_m"></h2><p class="sub" data-t="s_m"></p><div class="chart" id="g-m" style="height:340px"></div>
  <h2 data-t="h_p"></h2><p class="sub" data-t="s_p"></p><div class="leg" id="leg-p"></div><div class="chart" id="g-p" style="height:320px"></div>
  <h2 data-t="h_tab"></h2><div style="overflow:auto"><table id="t-m"></table></div>
  <p class="note" data-t="n_m"></p>
</section>
<section id="rag" hidden>
  <h2 data-t="h_q"></h2><p class="sub" data-t="s_q"></p>
  <div class="q"><input type="search" id="q" data-ph="ph"><select id="q-lang"><option value="auto" data-t="auto"></option><option value="es">Español</option><option value="en">English</option></select>
  <select id="q-k"><option>3</option><option selected>5</option><option>8</option></select><button id="q-go" data-t="ask"></button></div>
  <div id="q-out"></div>
</section>
<section id="ficha" hidden><dl id="dl"></dl></section>
</main>
<footer id="foot"></footer>
<script type="application/json" id="datos">__DATOS__</script>
<script type="application/json" id="corpus">__CORPUS__</script>
<script type="application/json" id="meta">__META__</script>
<script>
"use strict";
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const D=JSON.parse($("#datos").textContent),C=JSON.parse($("#corpus").textContent),M=JSON.parse($("#meta").textContent);
const esc=v=>String(v).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let L="es";try{const s=localStorage.getItem("obs-ld");if(s==="en"||s==="es")L=s}catch(e){}
const T={es:{kick:"Universidad de Nariño · Programa de Economía",titulo:M.titulo_es,afil:M.afiliacion_es,tab1:"Inicio",tabA:"Autores",tabM:"Mapa",tabE:"Estadística",tab2:"Métodos confrontados",tabS:"Simulador",tab3:"Asistente (RAG)",tab4:"Ficha técnica",
h_au:"Autores",s_au:"Programa de Economía, Universidad de Nariño. Seminario de Investigación Regional II. Docente: Julio César Riascos Hermoza.",
h_map:"Mapa departamental",s_map:"Indicador por departamento en el año elegido. Al hacer clic en un departamento se actualiza su serie.",ind:"Indicador",
h_est:"Estadística por grupos",s_est:"Indicador anual por categoría, mujeres de 15 años o más (%).",dim:"Dimensión",
dims:{educacion:"Nivel educativo",cargas_cuidado:"Niños de 0 a 5 años en el hogar",urbana:"Zona (1 = cabecera)"},
h_sim:"Simulador de probabilidad de participación",s_sim:"Probabilidad de participar predicha por el logit con efectos fijos (enfoque 1) para un perfil de mujer, con y sin uso de internet.",
n_sim:"Predicción del enfoque 1: es una asociación condicionada, no un efecto causal. Las variables que no se eligen toman su valor promedio.",
edad:"Edad",educ:"Nivel educativo",civil:"Estado civil",cuid:"Niños de 0 a 5 años en el hogar",zona:"Zona",si:"Sí",no:"No",cab:"Cabecera",rur:"Rural",
p0:"Sin internet",p1:"Con internet",dif:"Diferencia",nosim:"Este archivo de resultados no trae los coeficientes del logit. Ejecute la versión actual de metodos_confrontados_ecv.py.",
mosaico:"Mapa de mosaico: cada cuadro es un departamento en una posición aproximada.",mgn:"Geometría: Marco Geoestadístico Nacional (DANE), vía gist público de J. Guerra.",
h_ev:"Evolución anual",s_ev:"Tasa global de participación (TGP) femenina y uso de tecnologías digitales, mujeres de 15 años o más (%).",
h_br:"Participación según uso digital",s_br:"TGP de usuarias y no usuarias de tecnologías digitales (%). Diferencia descriptiva, sin controles.",
h_tr:"Rastreador departamental",s_tr:"TGP femenina y uso digital por departamento y año, frente al total nacional.",depto:"Departamento",anio:"Año",
n_prec:"Celdas con menos de 100 casos muestrales en cursiva: baja precisión. La ECV no está diseñada para todos los cruces departamento-año.",
h_m:"Asociación estimada con cada método",s_m:"Cambio en la probabilidad de participar asociado al uso digital (puntos porcentuales), con intervalo de confianza del 95 % (errores agrupados por departamento, t con G − 1 grados de libertad).",
h_p:"Evolución por periodo",s_p:"Estimación de cada método en los periodos pre (2019), pandemia (2020–21) y pos (2022–24).",h_tab:"Tabla de resultados",
n_m:"M1: logit con efectos fijos de departamento y año (efecto marginal promedio). M1b: modelo lineal de probabilidad. M2: estimador doblemente robusto AIPW. M3: variables instrumentales con la intensidad digital departamento-año sin la propia persona. Los coeficientes son asociaciones condicionadas; solo M3 intenta corregir la endogeneidad, bajo un supuesto de exclusión discutible.",
h_q:"Pregúntele al artículo",s_q:"Recuperación aumentada (RAG) sin servidor: el buscador BM25 recupera los pasajes más pertinentes del corpus y la respuesta se compone solo con frases de esos pasajes, cada una con su cita [n].",
ph:"Ej.: ¿qué método corrige la endogeneidad?",ask:"Consultar",auto:"Idioma de la pregunta",ans:"Respuesta extractiva",pas:"Pasajes recuperados",none:"No se encontraron pasajes pertinentes. Reformule la pregunta.",empty:"El corpus está vacío.",
k1:"TGP femenina",k2:"Uso digital",k3:"Brecha usuarias − no usuarias",k4:"Población femenina 15+",pp:"pp",vs:"frente a",tgp:"TGP",uso:"Uso digital",nac:"Nacional",us:"Usuarias",nous:"No usuarias",
cols:["Departamento","n","TGP","Uso digital"],mcols:["Método","Estimando","Estimación","EE","IC 95 %","p","n"],
fuente:"Fuente",fx:M.fuente},
en:{kick:"Universidad de Nariño · Economics Program",titulo:M.titulo_en,afil:M.afiliacion_en,tab1:"Home",tabA:"Authors",tabM:"Map",tabE:"Statistics",tab2:"Methods compared",tabS:"Simulator",tab3:"Assistant (RAG)",tab4:"Technical notes",
h_au:"Authors",s_au:"Economics Program, Universidad de Nariño. Regional Research Seminar II. Instructor: Julio César Riascos Hermoza.",
h_map:"Department map",s_map:"Indicator by department in the selected year. Click a department to update its series.",ind:"Indicator",
h_est:"Statistics by group",s_est:"Annual indicator by category, women aged 15 and over (%).",dim:"Dimension",
dims:{educacion:"Educational level",cargas_cuidado:"Children aged 0–5 in the household",urbana:"Area (1 = urban)"},
h_sim:"Participation probability simulator",s_sim:"Probability of participating predicted by the fixed-effects logit (approach 1) for a woman's profile, with and without internet use.",
n_sim:"Approach 1 prediction: a conditional association, not a causal effect. Variables not chosen take their average value.",
edad:"Age",educ:"Educational level",civil:"Marital status",cuid:"Children aged 0–5 in the household",zona:"Area",si:"Yes",no:"No",cab:"Urban",rur:"Rural",
p0:"Without internet",p1:"With internet",dif:"Difference",nosim:"This results file has no logit coefficients. Run the current version of metodos_confrontados_ecv.py.",
mosaico:"Tile map: each square is a department in an approximate position.",mgn:"Geometry: DANE National Geostatistical Framework, via J. Guerra's public gist.",
h_ev:"Annual trend",s_ev:"Female labor force participation rate (LFPR) and use of digital technologies, women aged 15 and over (%).",
h_br:"Participation by digital use",s_br:"LFPR of digital users and non-users (%). Descriptive difference, no controls.",
h_tr:"Department tracker",s_tr:"Female LFPR and digital use by department and year, against the national total.",depto:"Department",anio:"Year",
n_prec:"Cells with fewer than 100 sample cases in italics: low precision. The ECV is not designed for every department-year cell.",
h_m:"Estimated association by method",s_m:"Change in the probability of participating associated with digital use (percentage points), 95% confidence interval (standard errors clustered by department, t with G − 1 degrees of freedom).",
h_p:"Trend by period",s_p:"Estimate of each method in the pre (2019), pandemic (2020–21) and post (2022–24) periods.",h_tab:"Results table",
n_m:"M1: logit with department and year fixed effects (average marginal effect). M1b: linear probability model. M2: doubly robust AIPW estimator. M3: instrumental variables using department-year digital intensity excluding the woman herself. Coefficients are conditional associations; only M3 attempts to correct endogeneity, under a debatable exclusion restriction.",
h_q:"Ask the article",s_q:"Serverless retrieval-augmented answers: BM25 retrieves the most relevant passages of the corpus and the answer is built only from sentences of those passages, each with its citation [n].",
ph:"E.g.: which method corrects for endogeneity?",ask:"Ask",auto:"Question language",ans:"Extractive answer",pas:"Retrieved passages",none:"No relevant passages found. Rephrase the question.",empty:"The corpus is empty.",
k1:"Female LFPR",k2:"Digital use",k3:"Users − non-users gap",k4:"Female population 15+",pp:"pp",vs:"vs.",tgp:"LFPR",uso:"Digital use",nac:"National",us:"Users",nous:"Non-users",
cols:["Department","n","LFPR","Digital use"],mcols:["Method","Estimand","Estimate","SE","95% CI","p","n"],
fuente:"Source",fx:M.fuente_en}};
const t=k=>T[L][k];
const nf=d=>new Intl.NumberFormat(L==="es"?"es-CO":"en-US",{minimumFractionDigits:d,maximumFractionDigits:d});
const fx=(v,d=1)=>v==null||isNaN(v)?"—":nf(d).format(v);
const desc=(D.descriptivos||[]).slice().sort((a,b)=>a.anio-b.anio),anios=desc.map(r=>r.anio),ult=desc[desc.length-1]||{};
const COL={a:"var(--a)",b:"var(--b)",c:"var(--c)",d:"var(--d)"};

/* ---------- gráfico de líneas genérico ---------- */
function lineas(box,series,xs,{ymin,ymax,unit="%",dec=1}={}){
  const W=box.clientWidth,H=box.clientHeight;if(!W)return;
  const vals=series.flatMap(s=>s.v).filter(v=>v!=null);if(!vals.length){box.innerHTML="";return}
  let lo=ymin??Math.floor(Math.min(...vals)/5)*5,hi=ymax??Math.ceil(Math.max(...vals)/5)*5;if(hi===lo)hi=lo+5;
  const m={t:12,r:50,b:26,l:40},X=i=>m.l+(xs.length<2?0.5:i/(xs.length-1))*(W-m.l-m.r),Y=v=>H-m.b-(v-lo)/(hi-lo)*(H-m.t-m.b);
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img">`;
  for(let k=0;k<=4;k++){const v=lo+k*(hi-lo)/4;s+=`<line x1="${m.l}" x2="${W-m.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${m.l-6}" y="${Y(v)+4}" font-size="11" text-anchor="end" fill="var(--ink2)">${fx(v,0)}</text>`}
  xs.forEach((x,i)=>{s+=`<text x="${X(i)}" y="${H-8}" font-size="11" text-anchor="middle" fill="var(--ink2)">${x}</text>`});
  series.forEach(se=>{const pts=se.v.map((v,i)=>v==null?null:[X(i),Y(v)]);let d="";pts.forEach((p,i)=>{if(p)d+=(d&&pts[i-1]?"L":"M")+p[0]+","+p[1]});
    s+=`<path d="${d}" fill="none" stroke="${se.c}" stroke-width="2.2" ${se.dash?'stroke-dasharray="5 4"':""}/>`;
    pts.forEach(p=>{if(p)s+=`<circle cx="${p[0]}" cy="${p[1]}" r="3" fill="${se.c}"/>`});
    const li=pts.map((p,i)=>p?i:-1).filter(i=>i>=0).pop();if(li!=null)s+=`<text x="${pts[li][0]+6}" y="${pts[li][1]+4}" font-size="11.5" fill="${se.c}">${fx(se.v[li],dec)}</text>`});
  xs.forEach((x,i)=>{s+=`<rect class="hit" data-i="${i}" x="${X(i)-(W-m.l-m.r)/Math.max(1,xs.length-1)/2}" y="${m.t}" width="${(W-m.l-m.r)/Math.max(1,xs.length-1)}" height="${H-m.t-m.b}" fill="transparent"/>`});
  box.innerHTML=s+"</svg>";
  const tip=document.createElement("div");tip.className="tip";tip.hidden=true;box.appendChild(tip);
  box.querySelectorAll("rect.hit").forEach(r=>{r.addEventListener("pointermove",e=>{const i=+r.dataset.i,b=box.getBoundingClientRect();
    tip.innerHTML=`<b>${xs[i]}</b><br>`+series.map(se=>`${esc(se.n)}: ${fx(se.v[i],dec)}${unit}`).join("<br>");tip.hidden=false;
    tip.style.left=Math.min(e.clientX-b.left+12,W-160)+"px";tip.style.top=(e.clientY-b.top-10)+"px"});r.addEventListener("pointerleave",()=>tip.hidden=true)});
}
const leyenda=(el,series)=>{el.innerHTML=series.map(s=>`<span><i style="background:${s.c}"></i>${esc(s.n)}</span>`).join("")};

/* ---------- pestaña 1 ---------- */
function kpis(){const p=desc[desc.length-2]||{};if(ult.poblacion_expandida==null)ult.poblacion_expandida=NaN;const ch=(k)=>p[k]==null?"":`${(ult[k]-p[k]>=0?"+":"−")}${fx(Math.abs(ult[k]-p[k]))} ${t("pp")} ${t("vs")} ${p.anio}`;
  $("#kpis").innerHTML=[[t("k1"),fx(ult.TGP_mujeres)+" %",ch("TGP_mujeres")],[t("k2"),fx(ult.uso_digital)+" %",ch("uso_digital")],
  [t("k3"),fx(ult.brecha_usuarias_menos_no)+" "+t("pp"),ch("brecha_usuarias_menos_no")],[t("k4"),fx(ult.poblacion_expandida/1e6,2)+" M",""]]
  .map(([a,b,c])=>`<div class="kpi"><span>${esc(a)} · ${ult.anio??""}</span><b>${b}</b><span>${esc(c)}</span></div>`).join("")}
function evolucion(){const s=[{n:t("tgp"),c:COL.a,v:desc.map(r=>r.TGP_mujeres)},{n:t("uso"),c:COL.b,v:desc.map(r=>r.uso_digital)}];leyenda($("#leg-ev"),s);lineas($("#g-ev"),s,anios,{ymin:0,ymax:100})}
function brecha(){const s=[{n:t("us"),c:COL.a,v:desc.map(r=>r.TGP_usuarias)},{n:t("nous"),c:COL.b,v:desc.map(r=>r.TGP_no_usuarias),dash:1}];leyenda($("#leg-br"),s);lineas($("#g-br"),s,anios)}
const R=D.rastreador||[],deps=[...new Set(R.map(r=>r.departamento))].sort((a,b)=>a.localeCompare(b,"es"));
let ordenT={k:2,asc:false};
function tracker(){const dep=$("#sel-dep").value,an=+$("#sel-anio").value;
  const s=[{n:dep+" · "+t("tgp"),c:COL.a,v:anios.map(a=>(R.find(r=>r.departamento===dep&&r.anio===a)||{}).TGP_mujeres??null)},
           {n:t("nac")+" · "+t("tgp"),c:"var(--d)",dash:1,v:desc.map(r=>r.TGP_mujeres)},
           {n:dep+" · "+t("uso"),c:COL.b,v:anios.map(a=>(R.find(r=>r.departamento===dep&&r.anio===a)||{}).uso_digital??null)},
           {n:t("nac")+" · "+t("uso"),c:"var(--c)",dash:1,v:desc.map(r=>r.uso_digital)}];
  leyenda($("#leg-dep"),s);lineas($("#g-dep"),s,anios,{ymin:0,ymax:100});
  const filas=R.filter(r=>r.anio===an).map(r=>[r.departamento,r.n,r.TGP_mujeres,r.uso_digital,r.precision]);
  filas.sort((a,b)=>{const x=a[ordenT.k],y=b[ordenT.k];return (typeof x==="string"?x.localeCompare(y,"es"):x-y)*(ordenT.asc?1:-1)});
  $("#t-dep").innerHTML=`<thead><tr>${t("cols").map((c,i)=>`<th data-k="${i}">${esc(c)}</th>`).join("")}</tr></thead><tbody>`+
   filas.map(f=>`<tr${f[0]===dep?' style="background:var(--soft)"':""}><td>${esc(f[0])}</td><td>${fx(f[1],0)}</td><td class="${f[4]==="baja"?"low":""}">${fx(f[2])}</td><td class="${f[4]==="baja"?"low":""}">${fx(f[3])}</td></tr>`).join("")+"</tbody>";
  $$("#t-dep th").forEach(th=>th.onclick=()=>{const k=+th.dataset.k;ordenT={k,asc:ordenT.k===k?!ordenT.asc:k===0};tracker()})}

/* ---------- pestaña 2 ---------- */
const MET=(D.metodos||[]).filter(r=>/uso_digital/.test(r.estimando)&&!/recorte/.test(r.estimando));
function bosque(){const box=$("#g-m"),W=box.clientWidth,H=box.clientHeight;if(!W||!MET.length)return;
  const rows=MET,lo=Math.min(0,...rows.map(r=>r.ic95_inf??r.estimacion))*100,hi=Math.max(...rows.map(r=>r.ic95_sup??r.estimacion))*100;
  const m={t:10,r:30,b:28,l:Math.min(300,W*0.45)},X=v=>m.l+(v-lo)/(hi-lo||1)*(W-m.l-m.r),bh=(H-m.t-m.b)/rows.length;
  let s=`<svg viewBox="0 0 ${W} ${H}"><line x1="${X(0)}" x2="${X(0)}" y1="${m.t}" y2="${H-m.b}" stroke="var(--ink2)" stroke-dasharray="3 3"/>`;
  for(let k=0;k<=4;k++){const v=lo+k*(hi-lo)/4;s+=`<text x="${X(v)}" y="${H-8}" font-size="11" text-anchor="middle" fill="var(--ink2)">${fx(v,1)}</text>`}
  rows.forEach((r,i)=>{const y=m.t+i*bh+bh/2,c=/^M1/.test(r.metodo)?COL.a:/^M2/.test(r.metodo)?COL.c:COL.b;
    s+=`<text x="${m.l-10}" y="${y+4}" font-size="12" text-anchor="end" fill="var(--ink)">${esc(r.metodo)} · ${esc(r.estimando.replace(" uso_digital",""))}</text>`;
    if(r.ic95_inf!=null)s+=`<line x1="${X(r.ic95_inf*100)}" x2="${X(r.ic95_sup*100)}" y1="${y}" y2="${y}" stroke="${c}" stroke-width="2.5"/>`;
    s+=`<circle cx="${X(r.estimacion*100)}" cy="${y}" r="5" fill="${c}"/><text x="${X(r.estimacion*100)}" y="${y-8}" font-size="11" text-anchor="middle" fill="${c}">${fx(r.estimacion*100,1)}</text>`});
  box.innerHTML=s+"</svg>"}
function periodos(){const P=D.periodos||[],per=[...new Set(P.map(r=>(r.estimando.match(/(\d) (Pre|Pandemia|Pos)[^)]*\)/)||[""])[0]).filter(Boolean))].sort();
  const fam=[["M1 Logit EF",/^M1/,COL.a],["M2 AIPW · ATE",/^M2.*ATE/,COL.c],["M3 VI-MC2E",/^M3/,COL.b]];
  const s=fam.map(([n,re,c])=>({n,c,v:per.map(p=>{const r=P.find(r=>re.test(r.metodo+" "+r.estimando)&&r.estimando.includes(p));return r?r.estimacion*100:null})}));
  leyenda($("#leg-p"),s);lineas($("#g-p"),s,per.map(p=>p.replace(/^\d /,"")),{unit:" pp"})}
function tablaM(){const rows=(D.metodos||[]).concat(D.periodos||[]);
  $("#t-m").innerHTML=`<thead><tr>${t("mcols").map(c=>`<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>`+rows.map(r=>`<tr><td>${esc(r.metodo)}</td><td style="text-align:left">${esc(r.estimando)}</td><td>${fx(r.estimacion,4)}</td><td>${fx(r.ee,4)}</td><td>[${fx(r.ic95_inf,4)}; ${fx(r.ic95_sup,4)}]</td><td>${fx(r.p_valor,3)}</td><td>${fx(r.n,0)}</td></tr>`).join("")+"</tbody>"}

/* ---------- pestaña 3: RAG ---------- */
const STOP=new Set(("de la que el en y a los las del se por un una con no para es al lo como mas pero sus su le ya o este esta entre cuando muy sin sobre tambien me hasta hay donde quien desde todo nos durante todos uno les ni contra otros ese eso ante ellos e esto mi antes algunos que unos yo otro otras otra el tanto esa estos mucho quienes nada muchos cual poco ella estar estas algunas algo nosotros cual como cuales son fue ser han ha "+
 "the of and to in is that for on with as by this are from be an at which their was were it its or not but have has had these those than into such can may also more most other we our they there what how why does do").split(" "));
const norm=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const tok=s=>norm(s).match(/[a-z0-9]+/g)?.filter(w=>w.length>1&&!STOP.has(w)).map(w=>w.length>5?w.replace(/(es|s)$/,""):w)||[];
const IDX=C.map(c=>{const tk=tok(c.sec+" "+c.text),tf={};tk.forEach(w=>tf[w]=(tf[w]||0)+1);return{len:tk.length,tf}});
const DF={};IDX.forEach(d=>Object.keys(d.tf).forEach(w=>DF[w]=(DF[w]||0)+1));
const AVG=IDX.reduce((a,d)=>a+d.len,0)/Math.max(1,IDX.length);
function detecta(q){const w=norm(q).split(/\W+/);const en=w.filter(x=>["what","how","which","does","the","is","are","why","effect","method"].includes(x)).length;
  const es=w.filter(x=>["que","como","cual","el","la","los","por","efecto","metodo","cuales"].includes(x)).length;return en>es?"en":"es"}
function buscar(q,lang,k){const qt=[...new Set(tok(q))];const N=IDX.length;
  const sc=IDX.map((d,i)=>{if(lang!=="both"&&C[i].lang!==lang)return[i,0];let s=0;qt.forEach(w=>{const f=d.tf[w];if(!f)return;const idf=Math.log(1+(N-DF[w]+.5)/(DF[w]+.5));s+=idf*f*2.2/(f+1.2*(1-.75+.75*d.len/AVG))});return[i,s]});
  const top=sc.filter(x=>x[1]>0).sort((a,b)=>b[1]-a[1]).slice(0,k);const mx=top[0]?.[1]||1;return{qt,hits:top.map(([i,s])=>({...C[i],score:s/mx}))}}
function resaltar(txt,qt){const e=esc(txt);return e.replace(/[A-Za-zÁÉÍÓÚáéíóúÑñÜü0-9]+/g,w=>{const n=tok(w)[0];return n&&qt.includes(n)?`<mark>${w}</mark>`:w})}
function responder(hits,qt){const cands=[];hits.forEach((h,j)=>{(h.text.split(/(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿(])/)).forEach(f=>{const ws=tok(f),hit=new Set(ws.filter(w=>qt.includes(w)));
  if(hit.size)cands.push({f:f.trim(),j,s:hit.size/Math.sqrt(ws.length+4)+.2*h.score})})});
  cands.sort((a,b)=>b.s-a.s);const sel=[],vist=new Set();for(const c of cands){if(sel.length>=3)break;if(vist.has(c.f))continue;vist.add(c.f);sel.push(c)}
  return sel.map(c=>`${esc(c.f)} <b>[${c.j+1}]</b>`).join(" ")}
function consultar(){const q=$("#q").value.trim();if(!q)return;const out=$("#q-out");if(!C.length){out.innerHTML=`<p>${t("empty")}</p>`;return}
  let lang=$("#q-lang").value;if(lang==="auto")lang=detecta(q);const {qt,hits}=buscar(q,lang,+$("#q-k").value);
  if(!hits.length){out.innerHTML=`<p>${t("none")}</p>`;return}
  out.innerHTML=`<div class="ans"><b>${t("ans")}.</b> ${responder(hits,qt)||t("none")}</div><h2>${t("pas")}</h2>`+hits.map((h,j)=>`<div class="card"><div class="bar"><i style="width:${Math.round(h.score*100)}%"></i></div><div class="meta">[${j+1}] ${esc(h.doc)} · ${esc(h.sec||"—")} · ${h.lang.toUpperCase()}</div>${resaltar(h.text,qt)}</div>`).join("")}

/* ---------- pestaña 4 ---------- */
function ficha(){const es=L==="es";const items=es?[
 ["Fuente",M.fuente],["Población","Mujeres de 15 años o más residentes en Colombia, cortes transversales repetidos 2019–2024."],
 ["Participación laboral","1 si la persona está ocupada o desocupada (busca y está disponible); 0 si está fuera de la fuerza de trabajo."],
 ["Uso digital","1 si usó internet en el último año; como medidas alternativas, teléfono inteligente y uso para banca, educación o trámites."],
 ["Ponderación","Factores de expansión de la ECV."],
 ["Inferencia","Errores agrupados por departamento (33 conglomerados), valores críticos t(G − 1)."],
 ["Reproducibilidad","Código: metodos_confrontados_ecv.py, observatorio_rag.py y rag_vectorial.py. Cifras del archivo resultados.zip de la corrida auditada."],
 ["Consulta RAG",`${C.length} pasajes indexados con BM25 (k1 = 1,2; b = 0,75). La respuesta es extractiva: solo copia frases de los pasajes recuperados y las cita.`]]:[
 ["Source",M.fuente_en],["Population","Women aged 15 and over living in Colombia, repeated cross-sections 2019–2024."],
 ["Labor force participation","1 if employed or unemployed (searching and available); 0 if out of the labor force."],
 ["Digital use","1 if the woman used the internet in the last year; alternative measures: smartphone and use for banking, education or procedures."],
 ["Weighting","ECV expansion factors."],
 ["Inference","Standard errors clustered by department (33 clusters), t(G − 1) critical values."],
 ["Reproducibility","Code: metodos_confrontados_ecv.py, observatorio_rag.py and rag_vectorial.py. Figures from resultados.zip of the audited run."],
 ["RAG query",`${C.length} passages indexed with BM25 (k1 = 1.2; b = 0.75). The answer is extractive: it only copies sentences from the retrieved passages and cites them.`]];
 $("#dl").innerHTML=items.map(([a,b])=>`<dt>${esc(a)}</dt><dd>${esc(b)}</dd>`).join("")}

/* ---------- autores ---------- */
function autores(){$("#au").innerHTML=(M.autores_lista||[]).map(([n,o])=>`<div class="kpi au"><b style="font-size:17px">${esc(n)}</b><span><a href="https://orcid.org/${esc(o)}" target="_blank" rel="noopener">ORCID ${esc(o)}</a></span></div>`).join("")}

/* ---------- mapa ---------- */
const GEO=D.geo||[],NOMBRES=Object.fromEntries(R.map(r=>[r.depto,r.departamento]));
const TILE={88:[0,0],44:[5,0],8:[3,1],47:[4,1],20:[5,1],23:[2,2],70:[3,2],13:[4,2],54:[5,2],27:[1,3],5:[2,3],68:[4,3],81:[5,3],
 66:[2,4],17:[3,4],15:[4,4],85:[5,4],99:[6,4],76:[1,5],63:[2,5],73:[3,5],25:[4,5],50:[5,5],19:[1,6],41:[2,6],11:[3,6],95:[5,6],94:[6,6],
 52:[0,7],86:[1,7],18:[2,7],97:[5,7],91:[4,8]};
function colorEsc(v,lo,hi){if(v==null)return"#e5e7eb";const q=Math.max(0,Math.min(1,(v-lo)/((hi-lo)||1))),a=[226,236,245],b=[23,74,112];
 return`rgb(${a.map((x,i)=>Math.round(x+(b[i]-x)*q)).join(",")})`}
function mapa(){const box=$("#g-map"),W=box.clientWidth,H=box.clientHeight;if(!W)return;
  const ind=$("#map-ind").value,an=+$("#sel-anio").value,dep=$("#sel-dep").value,val={};
  R.filter(r=>r.anio===an).forEach(r=>val[r.depto]=r[ind]);
  const vs=Object.values(val).filter(v=>v!=null);if(!vs.length){box.innerHTML="";return}
  const lo=Math.min(...vs),hi=Math.max(...vs);let s=`<svg viewBox="0 0 ${W} ${H}" role="img">`;
  if(GEO.length){
    const rings=g=>(g.type==="Polygon"?[g.coordinates]:g.coordinates);
    const main=GEO.filter(f=>f.code!==88);let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;
    main.forEach(f=>rings(f.g).forEach(p=>p.forEach(r=>r.forEach(([x,y])=>{x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)}))));
    const k=Math.cos((y0+y1)/2*Math.PI/180),pad=10,sc=Math.min((W-2*pad)/((x1-x0)*k),(H-2*pad)/(y1-y0));
    const path=(g,P)=>rings(g).map(p=>p.map(r=>"M"+r.map(q=>P(q).map(v=>v.toFixed(1)).join(",")).join("L")+"Z").join("")).join("");
    const P=([x,y])=>[pad+(x-x0)*k*sc,pad+(y1-y)*sc];
    main.forEach(f=>{s+=`<path class="dep${NOMBRES[f.code]===dep?" sel":""}" data-c="${f.code}" d="${path(f.g,P)}" fill="${colorEsc(val[f.code],lo,hi)}"/>`});
    const sa=GEO.filter(f=>f.code===88);
    if(sa.length){let a0=1e9,a1=-1e9,b0=1e9,b1=-1e9;sa.forEach(f=>rings(f.g).forEach(p=>p.forEach(r=>r.forEach(([x,y])=>{a0=Math.min(a0,x);a1=Math.max(a1,x);b0=Math.min(b0,y);b1=Math.max(b1,y)}))));
      const L2=56,s2=L2/Math.max(a1-a0,b1-b0,1e-6),P2=([x,y])=>[pad+6+(x-a0)*s2,pad+6+(b1-y)*s2];
      s+=`<rect x="${pad}" y="${pad}" width="${L2+12}" height="${L2+12}" fill="none" stroke="var(--line)"/>`;
      sa.forEach(f=>{s+=`<path class="dep" data-c="88" d="${path(f.g,P2)}" fill="${colorEsc(val[88],lo,hi)}" style="stroke:var(--ink2);stroke-width:1.2"/>`})}
    $("#map-src").textContent=t("mgn");
  }else{
    const c=Math.min((W-20)/7,(H-20)/9)-4;
    Object.entries(TILE).forEach(([code,[cx,cy]])=>{const n=NOMBRES[code]||code,x=10+cx*(c+4),y=10+cy*(c+4);
      s+=`<rect class="dep${n===dep?" sel":""}" data-c="${code}" x="${x}" y="${y}" width="${c}" height="${c}" rx="4" fill="${colorEsc(val[code],lo,hi)}"/>`+
         `<text x="${x+c/2}" y="${y+c/2+4}" font-size="${Math.max(9,c/5)}" text-anchor="middle" fill="${(val[code]-lo)/((hi-lo)||1)>.55?"#fff":"var(--ink)"}" pointer-events="none">${esc(String(n).slice(0,4))}</text>`});
    $("#map-src").textContent=t("mosaico");
  }
  box.innerHTML=s+"</svg>";
  const tip=document.createElement("div");tip.className="tip";tip.hidden=true;box.appendChild(tip);
  box.querySelectorAll("[data-c]").forEach(el=>{const cd=+el.dataset.c;
    el.addEventListener("pointermove",e=>{const b=box.getBoundingClientRect();tip.textContent=`${NOMBRES[cd]||cd} · ${an}: ${fx(val[cd])} %`;tip.hidden=false;
      tip.style.left=Math.min(e.clientX-b.left+12,W-190)+"px";tip.style.top=(e.clientY-b.top-12)+"px"});
    el.addEventListener("pointerleave",()=>tip.hidden=true);
    el.addEventListener("click",()=>{if(NOMBRES[cd]){$("#sel-dep").value=NOMBRES[cd];tracker();mapa()}})});
  $("#leg-map").innerHTML=`<span>${fx(lo)} %</span><span style="display:inline-block;width:160px;height:10px;border-radius:3px;background:linear-gradient(90deg,${colorEsc(lo,lo,hi)},${colorEsc(hi,lo,hi)})"></span><span>${fx(hi)} %</span>`;
}

/* ---------- estadística por grupos ---------- */
function estadistica(){const G=D.grupos||[],sel=$("#est-dim"),prev=sel.value,dims=[...new Set(G.map(r=>r.dimension))];
  sel.innerHTML=dims.map(d=>`<option value="${esc(d)}">${esc((t("dims")||{})[d]||d)}</option>`).join("");if(prev&&dims.includes(prev))sel.value=prev;
  const dim=sel.value,ind=$("#est-ind").value,cats=[...new Set(G.filter(r=>r.dimension===dim).map(r=>r.categoria))].sort();
  const pal=[COL.a,COL.b,COL.c,COL.d,"var(--neg)","#2a8c82","#8a6d1f"];
  const s=cats.map((c,i)=>({n:c,c:pal[i%pal.length],v:anios.map(a=>(G.find(r=>r.dimension===dim&&r.categoria===c&&r.anio===a)||{})[ind]??null)}));
  leyenda($("#leg-est"),s);lineas($("#g-est"),s,anios,{ymin:0,ymax:100})}

/* ---------- simulador ---------- */
const LG=D.logit;
function simForm(){const f=$("#sim-form");if(!LG){f.innerHTML=`<p>${esc(t("nosim"))}</p>`;return}
  const v=id=>{const e=$("#"+id);return e?e.value:null};
  const old={edad:v("s-edad")||35,educ:v("s-educ"),civil:v("s-civil"),cuid:v("s-cuid")||"0",zona:v("s-zona")||"1",dep:v("s-dep")||"52",anio:v("s-anio")||String(LG.anios[LG.anios.length-1])};
  const opt=a=>a.map(x=>`<option value="${esc(x)}">${esc(x)}</option>`).join("");
  f.innerHTML=`<div class="form"><label>${t("edad")}: <b id="s-edad-v"></b></label><input type="range" id="s-edad" min="${LG.edad_min}" max="${LG.edad_max}" value="${old.edad}">
   <label>${t("educ")}</label><select id="s-educ">${opt(LG.educ)}</select>${LG.civil&&LG.civil.length?`<label>${t("civil")}</label><select id="s-civil">${opt(LG.civil)}</select>`:""}
   <label>${t("cuid")}</label><select id="s-cuid"><option value="0">${t("no")}</option><option value="1">${t("si")}</option></select>
   <label>${t("zona")}</label><select id="s-zona"><option value="1">${t("cab")}</option><option value="0">${t("rur")}</option></select>
   <label>${t("depto")}</label><select id="s-dep">${Object.entries(LG.deptos).map(([k,n])=>`<option value="${k}">${esc(n)}</option>`).join("")}</select>
   <label>${t("anio")}</label><select id="s-anio">${opt(LG.anios.map(String))}</select></div>`;
  if(old.educ)$("#s-educ").value=old.educ;if(old.civil&&$("#s-civil"))$("#s-civil").value=old.civil;
  $("#s-cuid").value=old.cuid;$("#s-zona").value=old.zona;if(LG.deptos[old.dep])$("#s-dep").value=old.dep;$("#s-anio").value=old.anio;
  f.querySelectorAll("input,select").forEach(e=>e.addEventListener("input",simular));simular()}
function simular(){if(!LG)return;const c=LG.cols,x=LG.medias.slice(),set=(n,v)=>{const i=c.indexOf(n);if(i>=0)x[i]=v};
  const edad=+$("#s-edad").value;$("#s-edad-v").textContent=edad;
  set("const",1);set("edad",edad);set("edad2_100",edad*edad/100);set("cuidado",+$("#s-cuid").value);set("urbana",+$("#s-zona").value);
  const una=(pre,val)=>c.forEach((n,i)=>{if(n.startsWith(pre))x[i]=n===pre+val?1:0});
  una("educ_",$("#s-educ").value);if($("#s-civil"))una("civil_",$("#s-civil").value);una("ef_depto_",$("#s-dep").value);una("ef_anio_",$("#s-anio").value);
  const pr=d=>{let z=0;c.forEach((n,i)=>{z+=LG.coef[i]*(n==="_d"?d:x[i])});return 100/(1+Math.exp(-z))};
  const p0=pr(0),p1=pr(1),df=p1-p0;
  $("#sim-out").innerHTML=[[t("p0"),fx(p0)+" %"],[t("p1"),fx(p1)+" %"],[t("dif"),(df>=0?"+":"−")+fx(Math.abs(df))+" "+t("pp")]]
   .map(([a,b])=>`<div class="kpi"><span>${esc(a)}</span><b>${b}</b></div>`).join("")}

/* ---------- arranque ---------- */
function textos(){document.documentElement.lang=L;$$("[data-t]").forEach(e=>{if(e.tagName==="OPTION"||e.tagName==="BUTTON"||e.tagName==="A"||true)e.textContent=t(e.dataset.t)});
  $$("[data-ph]").forEach(e=>e.placeholder=t(e.dataset.ph));$$(".lang button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.l===L));
  $("#foot").textContent=`${M.autores} ${t("fuente")}: ${t("fx")}`;simForm();todo()}
function todo(){kpis();evolucion();brecha();tracker();bosque();periodos();tablaM();ficha();autores();mapa();estadistica()}
function vista(){const h=(location.hash||"#obs").slice(1);$$("main>section").forEach(s=>s.hidden=s.id!==h);$$(".tabs a").forEach(a=>a.toggleAttribute("aria-current",a.getAttribute("href")==="#"+h));
  if(!$$("main>section").some(s=>!s.hidden))$("#obs").hidden=false;todo()}
$("#sel-dep").innerHTML=deps.map(d=>`<option${d==="Nariño"?" selected":""}>${esc(d)}</option>`).join("");
$("#sel-anio").innerHTML=anios.slice().reverse().map(a=>`<option>${a}</option>`).join("");
$("#sel-dep").onchange=$("#sel-anio").onchange=$("#map-ind").onchange=()=>{tracker();mapa()};
$("#est-dim").onchange=$("#est-ind").onchange=estadistica;
$$(".lang button").forEach(b=>b.onclick=()=>{L=b.dataset.l;try{localStorage.setItem("obs-ld",L)}catch(e){}textos()});
$$(".tabs a").forEach(a=>a.setAttribute("aria-current",""));
$("#q-go").onclick=consultar;$("#q").addEventListener("keydown",e=>{if(e.key==="Enter")consultar()});
addEventListener("hashchange",vista);addEventListener("resize",todo);
if(!(D.grupos||[]).length){const x=$('a[href="#est"]');if(x)x.remove()}
if(!D.logit){const x=$('a[href="#sim"]');if(x)x.remove()}
$$(".tabs a").forEach(a=>a.removeAttribute("aria-current"));textos();vista();
</script>
</body>
</html>
"""


def main():
    with open(DATOS, encoding="utf8") as fh:
        datos = json.load(fh)
    print(f"Datos: {DATOS}")
    corpus = construir_corpus(os.path.normpath(CORPUS))
    meta = dict(META, generado=datetime.date.today().isoformat(), autores_lista=AUTORES)
    datos["geo"] = geometria()
    out = (PLANTILLA.replace("__DATOS__", incrustar(datos))
           .replace("__CORPUS__", incrustar(corpus)).replace("__META__", incrustar(meta)))
    with open(SALIDA, "w", encoding="utf8") as fh:
        fh.write(out)
    print(f"Observatorio: {SALIDA} ({len(out)/1024:.0f} KB, {len(corpus)} pasajes)")


if __name__ == "__main__":
    main()
