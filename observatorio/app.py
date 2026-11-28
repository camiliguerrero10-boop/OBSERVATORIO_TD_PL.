#!/usr/bin/env python3
# =============================================================================
# Observatorio de tecnologías digitales y participación laboral femenina
# Colombia, 2019–2024 · ECV-DANE
#
# app.py construye los datos del sitio estático (carpeta data/) a partir de:
#   fuentes/tablas/              tablas de la corrida nueva (N = 541.759): tabla1 … tabla7, A0 … A4
#   fuentes/corrida_cuaderno/    (opcional) archivos de resultados/ del cuaderno de replicación:
#                                rastreador_depto_anio.csv, comparacion_metodos.csv,
#                                comparacion_por_periodo.csv, m1_heterogeneidad.csv,
#                                m1_por_anio.csv, oster_sensibilidad.csv
#   fuentes/corpus/              documentos para la consulta RAG (.docx, .md, .txt)
#
# Salidas:
#   data/observatorio.js   indicadores, series, panel territorial y estimaciones
#   data/corpus.js         pasajes del corpus para el buscador (BM25 en el navegador)
#   data/geo.js            límites departamentales (si hay internet al construir)
#
# Uso:
#   python app.py              construye data/
#   python app.py --servir     construye y abre una vista previa en http://localhost:8000
#
# Solo usa la biblioteca estándar de Python (3.9 o superior). No usa datos simulados:
# cada cifra proviene de un archivo de fuentes/.
# =============================================================================
import csv, glob, io, json, os, re, sys, unicodedata, zipfile, datetime, urllib.request
import xml.etree.ElementTree as ET

RAIZ = os.path.dirname(os.path.abspath(__file__))
F = lambda *p: os.path.join(RAIZ, *p)
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

AUTORES = [("Jennifer Valentina Chicaiza Obando", "0009-0006-4417-7571"),
           ("María Camila Guerrero Martínez", "0009-0001-5245-1191"),
           ("Andrés Rodrigo Meneses Ortega", "0009-0000-5077-2736")]
# Regiones de la ECV (variable REGION del DANE)
REGION = {5: "Antioquia", 8: "Caribe", 11: "Bogotá", 13: "Caribe", 15: "Oriental", 17: "Central", 18: "Central",
          19: "Pacífica", 20: "Caribe", 23: "Caribe", 25: "Oriental", 27: "Pacífica", 41: "Central", 44: "Caribe",
          47: "Caribe", 50: "Oriental", 52: "Pacífica", 54: "Oriental", 63: "Central", 66: "Central", 68: "Oriental",
          70: "Caribe", 73: "Central", 76: "Valle del Cauca", 81: "Orinoquía-Amazonía", 85: "Orinoquía-Amazonía",
          86: "Orinoquía-Amazonía", 88: "San Andrés", 91: "Orinoquía-Amazonía", 94: "Orinoquía-Amazonía",
          95: "Orinoquía-Amazonía", 97: "Orinoquía-Amazonía", 99: "Orinoquía-Amazonía"}
GEO_URL = ("https://gist.githubusercontent.com/john-guerra/43c7656821069d00dcbc/raw/"
           "3aadedf47badbdac823b00dbe259f6bc6d9e1899/colombia.geo.json")


# ----------------------------------------------------------------------------- lectura
def tabla(nombre, carpeta="tablas"):
    rutas = glob.glob(F("fuentes", carpeta, nombre))
    if not rutas:
        return None
    with open(rutas[0], encoding="utf-8-sig", newline="") as fh:
        return list(csv.reader(fh))


def dicts(nombre, carpeta="tablas"):
    t = tabla(nombre, carpeta)
    return None if t is None else [dict(zip(t[0], r)) for r in t[1:] if any(c.strip() for c in r)]


def num(x):
    try:
        return float(str(x).replace("*", "").strip())
    except ValueError:
        return None


def r1(x, d=2):
    return None if x is None else round(x, d)


# ----------------------------------------------------------------------------- datos
def construir_datos():
    a0, a2, a3 = dicts("tabla_A0_armonizacion.csv"), dicts("tabla_A2_serie_anual.csv"), dicts("tabla_A3_tasas_departamentales.csv")
    t1, t2, t4 = dicts("tabla1_descriptivas.csv"), tabla("tabla2_moran.csv"), dicts("tabla4_efectos_marginales.csv")
    t5, t6, t7 = tabla("tabla5_diagnosticos.csv"), tabla("tabla6_funcion_control.csv"), dicts("tabla7_robustez.csv")
    t3, a4 = tabla("tabla3_coeficientes_logit.csv"), tabla("tabla_A4_vif.csv")
    if not (a2 and a3 and t7):
        sys.exit("Faltan tablas de la corrida en fuentes/tablas/ (A2, A3 y tabla7 son obligatorias).")

    serie = [{"anio": int(r["anio"]), "tgp": num(r["TGP total (%)"]), "tgp_usu": num(r["TGP usan TD (%)"]),
              "tgp_no": num(r["TGP no usan TD (%)"]), "uso": num(r["Usan TD (%)"])} for r in a2]
    # Descomposición de la variación de la tasa total (entre e intra grupos, ponderación simétrica)
    i, f = serie[0], serie[-1]
    s0, s1 = i["uso"] / 100, f["uso"] / 100
    entre = (s1 - s0) * ((i["tgp_usu"] - i["tgp_no"]) + (f["tgp_usu"] - f["tgp_no"])) / 2
    intra = (s0 + s1) / 2 * (f["tgp_usu"] - i["tgp_usu"]) + (1 - (s0 + s1) / 2) * (f["tgp_no"] - i["tgp_no"])
    descomp = {"desde": i["anio"], "hasta": f["anio"], "entre": r1(entre), "intra": r1(intra),
               "total": r1(f["tgp"] - i["tgp"])}

    deptos = []
    for r in a3:
        c = int(r["depto"])
        deptos.append({"cod": c, "nombre": r["nombre"].replace("Bogotá D.C.", "Bogotá D. C."), "region": REGION.get(c, ""),
                       "tgp": num(r["tasa_fep"]), "uso": num(r["tasa_uso"]), "tgp0": num(r["tasa_fep_ini"]),
                       "uso0": num(r["tasa_uso_ini"]), "dtgp": num(r["cambio_fep"]), "duso": num(r["cambio_uso"]),
                       "pob": num(r["poblacion"]), "n": int(num(r["n"]))})

    descriptivos = [{"variable": r[""] if "" in r else r["Variable"], "total": num(r["Total"]), "usan": num(r["Usan TD"]),
                     "no_usan": num(r["No usan TD"]), "dif": num(r["Diferencia"]), "p": num(r["Valor p"])}
                    for r in (t1 or [])]
    for d in descriptivos:
        d["variable"] = d["variable"] or ""
    moran = [{"indicador": r[0], "I": num(r[1]), "EI": num(r[2]), "p": num(r[3]), "n": int(num(r[4]))}
             for r in (t2 or [])[1:]]
    ame = [{"efecto": r["Efecto"], "est": num(r["AME (p.p.)"]), "ee": num(r["EE (p.p.)"]), "li": num(r["IC 95% inf."]),
            "ls": num(r["IC 95% sup."]), "p": num(r["Valor p"]), "n": num(r["N"])} for r in (t4 or [])]
    robustez = [{"esp": r["Especificación"], "est": num(r["AME (p.p.)"]), "ee": num(r["EE (p.p.)"]),
                 "li": num(r["IC 95% inf."]), "ls": num(r["IC 95% sup."]), "p": num(r["Valor p"]), "n": int(num(r["N"]))}
                for r in t7]
    kv = lambda t: [{"k": r[0], "v": num(r[1])} for r in (t or [])[1:] if r and r[0]]
    coef = []
    if t3:
        filas = t3[1:]
        for k in range(len(filas)):
            nom = filas[k][0]
            if nom and k + 1 < len(filas) and filas[k + 1][0] == "" and "(" in (filas[k + 1][1] + filas[k + 1][2]):
                coef.append({"var": nom, "m1": filas[k][1], "m1_ee": filas[k + 1][1], "m2": filas[k][2], "m2_ee": filas[k + 1][2]})
            elif nom and not filas[k][1].startswith("("):
                if not any(c["var"] == nom for c in coef):
                    coef.append({"var": nom, "m1": filas[k][1], "m1_ee": "", "m2": filas[k][2], "m2_ee": ""})
    armon = [{"anio": int(r["Año"]), "personas": int(num(r["Personas"])), "mujeres15": int(num(r["Mujeres 15+"])),
              "pct_educ": num(r["% con educacion"]), "tgp_todas": num(r["TGP mujeres 15+ (%)"]),
              "internet_todas": num(r["Usan internet (%)"])} for r in (a0 or []) if int(r["Año"]) >= 2019]
    n_est = int(next((r["n"] for r in robustez if "principal" in r["esp"]), 0))
    flujo = [{"paso": "Personas en los microdatos, 2019–2024", "n": sum(a["personas"] for a in armon)},
             {"paso": "Mujeres de 15 años o más", "n": sum(a["mujeres15"] for a in armon)},
             {"paso": "Casos completos (muestra de estimación)", "n": n_est}]
    datos = {
        "meta": {"titulo": "Observatorio de tecnologías digitales y participación laboral femenina",
                 "subtitulo": "Colombia, 2019–2024 · Encuesta Nacional de Calidad de Vida (ECV-DANE)",
                 "autores": [{"nombre": a, "orcid": o} for a, o in AUTORES],
                 "afiliacion": "Programa de Economía, Universidad de Nariño · Seminario de Investigación Regional II",
                 "n": n_est, "departamentos": len(deptos), "periodo": [serie[0]["anio"], serie[-1]["anio"]],
                 "generado": datetime.date.today().isoformat(),
                 "fuente": "DANE, Encuesta Nacional de Calidad de Vida (ECV) 2019–2024, microdatos. Cálculos de los autores con factores de expansión."},
        "serie": serie, "descomposicion": descomp, "deptos": deptos, "descriptivos": descriptivos, "moran": moran,
        "ame": ame, "robustez": robustez, "iv": kv(t6), "diagnosticos": kv(t5), "vif": kv(a4), "coeficientes": coef,
        "armonizacion": armon, "flujo": flujo, "panel": [], "cuaderno": {},
    }
    datos["territorial"] = territorial(deptos)
    agregar_cuaderno(datos)
    return datos


def territorial(deptos):
    """Enfoque 2 del artículo: regresión entre departamentos (MCP ponderados por población, errores HC1)."""
    import math
    def mcp(y, x, w):
        n, sw = len(y), sum(w)
        w = [wi * n / sw for wi in w]
        mx = sum(wi * xi for wi, xi in zip(w, x)) / n
        my = sum(wi * yi for wi, yi in zip(w, y)) / n
        sxx = sum(wi * (xi - mx) ** 2 for wi, xi in zip(w, x))
        b = sum(wi * (xi - mx) * (yi - my) for wi, xi, yi in zip(w, x, y)) / sxx
        a_ = my - b * mx
        e = [yi - a_ - b * xi for xi, yi in zip(x, y)]
        # varianza HC1 de la pendiente
        v = sum((wi * (xi - mx) * ei) ** 2 for wi, xi, ei in zip(w, x, e)) / sxx ** 2 * n / (n - 2)
        se = math.sqrt(v)
        tc = 2.0395                       # t(0,975; 31 g.l.)
        return {"b": round(b, 4), "ee": round(se, 4), "li": round(b - tc * se, 4), "ls": round(b + tc * se, 4), "n": n}
    pob = [d["pob"] for d in deptos]
    uno = [1.0] * len(deptos)
    return {"niveles_2024": mcp([d["tgp"] for d in deptos], [d["uso"] for d in deptos], pob),
            "niveles_2019": mcp([d["tgp0"] for d in deptos], [d["uso0"] for d in deptos], pob),
            "diferencias": mcp([d["dtgp"] for d in deptos], [d["duso"] for d in deptos], pob),
            "diferencias_sin_ponderar": mcp([d["dtgp"] for d in deptos], [d["duso"] for d in deptos], uno)}


def agregar_cuaderno(datos):
    """Resultados adicionales del cuaderno de replicación (AIPW, periodos, heterogeneidad, panel anual)."""
    c = "corrida_cuaderno"
    rast = dicts("rastreador_depto_anio.csv", c)
    if rast:
        datos["panel"] = [{"anio": int(r["anio"]), "cod": int(r["depto"]), "tgp": num(r["TGP_mujeres"]),
                           "uso": num(r["uso_digital"]), "n": int(num(r["n"]))} for r in rast]
    def filas(nombre):
        d = dicts(nombre, c)
        return [{"metodo": r["metodo"], "estimando": r["estimando"], "est": 100 * num(r["estimacion"]),
                 "li": 100 * num(r["ic95_inf"]), "ls": 100 * num(r["ic95_sup"]), "p": num(r["p_valor"]),
                 "n": int(num(r["n"]))} for r in d] if d else []
    cu = {"metodos": filas("comparacion_metodos.csv"), "periodos": filas("comparacion_por_periodo.csv"),
          "heterogeneidad": filas("m1_heterogeneidad.csv"), "anual": filas("m1_por_anio.csv")}
    o = dicts("oster_sensibilidad.csv", c)
    if o:
        cu["oster"] = {k: num(v) for k, v in o[0].items()}
    datos["cuaderno"] = {k: v for k, v in cu.items() if v}


# ----------------------------------------------------------------------------- corpus
ES = set("de la que el en y los las del se por un una con para es al lo como más su sus entre sobre".split())
EN = set("the of and to in is that for on with as by this are from be an at which their was".split())


def idioma(nombre, texto):
    b = os.path.splitext(os.path.basename(nombre))[0].lower()
    if b.endswith("_en"): return "en"
    if b.endswith("_es"): return "es"
    p = re.findall(r"[a-záéíóúñ]+", texto.lower())
    return "en" if sum(x in EN for x in p) > sum(x in ES for x in p) else "es"


def parrafos_docx(ruta):
    """Párrafos del cuerpo (sin tablas) con marca de título. Quita las oraciones con marcadores {{…}}."""
    raiz = ET.fromstring(zipfile.ZipFile(ruta).read("word/document.xml"))
    cuerpo = raiz.find(W + "body")
    out = []
    for p in cuerpo.findall(W + "p"):
        t = "".join(x.text or "" for x in p.iter(W + "t")).strip()
        if not t:
            continue
        est = p.find(f"{W}pPr/{W}pStyle")
        est = est.get(W + "val") if est is not None else ""
        titulo = bool(re.search(r"heading|ttulo|title", est, re.I)) or bool(re.match(r"^\d+(\.\d+)*\s+\S", t) and len(t) < 90)
        if "{{" in t:
            t = " ".join(o for o in re.split(r"(?<=[.!?])\s+", t) if "{{" not in o)
            if not t:
                continue
        out.append((t, titulo))
    return out


def parrafos_texto(ruta):
    out = []
    for b in re.split(r"\n\s*\n", open(ruta, encoding="utf8").read()):
        b = b.strip()
        if b:
            out.append((b.lstrip("# ").strip(), b.startswith("#")))
    return out


def pasajes(ruta, max_pal=130):
    pars = parrafos_docx(ruta) if ruta.lower().endswith(".docx") else parrafos_texto(ruta)
    doc = os.path.splitext(os.path.basename(ruta))[0]
    lang0 = idioma(ruta, " ".join(t for t, _ in pars[:80]))
    out, sec, buf = [], "", []

    def cerrar():
        if buf:
            txt = " ".join(buf)
            out.append({"doc": doc, "lang": idioma("", txt) if len(txt.split()) > 30 else lang0, "sec": sec, "text": txt})
            buf.clear()
    for t, es_tit in pars:
        if es_tit:
            cerrar(); sec = t[:110]; continue
        if buf and len(" ".join(buf + [t]).split()) > max_pal:
            cerrar()
        buf.append(t)
    cerrar()
    # fuera: portadas (autores y ORCID) y pasajes muy cortos
    return [p for p in out if len(p["text"].split()) >= 12 and "orcid.org" not in p["text"]]


def ficha_tecnica(d):
    """Ficha técnica (ES y EN) escrita con las cifras de data/: el buscador la usa como documento del corpus."""
    s0, s1 = d["serie"][0], d["serie"][-1]
    rob = {r["esp"]: r for r in d["robustez"]}
    p = rob.get("(1) Logit ponderado: principal", {})
    iv = {r["k"]: r["v"] for r in d["iv"]}
    am = {r["efecto"]: r for r in d["ame"]}
    dc = d["descomposicion"]
    f = lambda x, n=1: f"{x:.{n}f}".replace(".", ",")
    g = lambda x, n=1: f"{x:.{n}f}"
    nar = next((x for x in d["deptos"] if x["cod"] == 52), None)
    cuid, pan = am.get("H2. Diferencia: con - sin cargas", {}), am.get("H3. Diferencia: pandemia - resto", {})
    es = f"""# Ficha técnica del observatorio

## Datos y muestra
Encuesta Nacional de Calidad de Vida (ECV) del DANE, {s0['anio']} a {s1['anio']}, cortes transversales repetidos con representatividad departamental. La muestra de estimación tiene {d['meta']['n']:,} mujeres de 15 años o más con información completa en {d['meta']['departamentos']} departamentos, incluido Bogotá D. C. Todas las tasas usan el factor de expansión.

## Participación y uso de tecnologías digitales
La tasa de participación laboral de las mujeres pasó de {f(s0['tgp'])} % en {s0['anio']} a {f(s1['tgp'])} % en {s1['anio']}, y la proporción que usa tecnologías digitales pasó de {f(s0['uso'])} % a {f(s1['uso'])} %. Entre las usuarias, la participación pasó de {f(s0['tgp_usu'])} % a {f(s1['tgp_usu'])} %; entre las no usuarias, de {f(s0['tgp_no'])} % a {f(s1['tgp_no'])} %. En la descomposición, el aumento de usuarias suma {f(dc['entre'])} puntos porcentuales y la caída dentro de los grupos resta {f(-dc['intra'])} puntos.

## Enfoque 1: logit con efectos fijos
El efecto marginal promedio del uso de tecnologías digitales sobre la probabilidad de participar es de {f(p.get('est', 0))} puntos porcentuales (IC 95 %: {f(p.get('li', 0))} a {f(p.get('ls', 0))}), con efectos fijos de departamento y año y errores agrupados por departamento. El probit estima {f(rob.get('(2) Probit ponderado', {}).get('est', 0))} y el modelo lineal {f(rob.get('(3) Probabilidad lineal (MPL)', {}).get('est', 0))} puntos.

## Enfoque 3: variables instrumentales
El instrumento es la intensidad digital del departamento-año sin la propia mujer. La primera etapa tiene un estadístico F de {f(iv.get('Primera etapa: estadístico F (robusto, 1 instrumento)', 0), 0)} y la prueba de exogeneidad no rechaza la hipótesis nula (p = {f(iv.get('Segunda etapa logit: valor p de v̂ (prueba de exogeneidad)', 0), 3)}). La función de control estima {f(iv.get('AME TD, función de control logit (p.p.)', 0))} puntos y MC2E {f(iv.get('Efecto TD, MC2E vía función de control MPL (p.p.)', 0))} puntos, con intervalos que incluyen cero.

## Cuidado y pandemia
La diferencia de la asociación entre mujeres con y sin cargas de cuidado es de {f(cuid.get('est', 0))} puntos (p = {f(cuid.get('p', 0), 2)}) y la diferencia entre la pandemia y el resto del periodo es de {f(pan.get('est', 0))} puntos (p = {f(pan.get('p', 0), 2)}); ninguna es estadísticamente significativa.

## Nariño
En {s1['anio']}, la participación laboral de las mujeres de Nariño fue de {f(nar['tgp'])} % y su uso de tecnologías digitales de {f(nar['uso'])} %; entre {s0['anio']} y {s1['anio']}, el uso aumentó {f(nar['duso'])} puntos porcentuales.
"""
    en = f"""# Observatory technical sheet

## Data and sample
DANE National Quality of Life Survey (ECV), {s0['anio']} to {s1['anio']}, repeated cross-sections representative at the department level. The estimation sample has {d['meta']['n']:,} women aged 15 and over with complete information in {d['meta']['departamentos']} departments, including Bogotá D.C. All rates use the expansion factor.

## Participation and digital technology use
Women's labor force participation rate went from {g(s0['tgp'])}% in {s0['anio']} to {g(s1['tgp'])}% in {s1['anio']}, and the share using digital technologies from {g(s0['uso'])}% to {g(s1['uso'])}%. Among users, participation went from {g(s0['tgp_usu'])}% to {g(s1['tgp_usu'])}%; among non-users, from {g(s0['tgp_no'])}% to {g(s1['tgp_no'])}%. In the decomposition, the increase in users adds {g(dc['entre'])} percentage points and the decline within groups subtracts {g(-dc['intra'])} points.

## Approach 1: logit with fixed effects
The average marginal effect of digital technology use on the probability of participating is {g(p.get('est', 0))} percentage points (95% CI: {g(p.get('li', 0))} to {g(p.get('ls', 0))}), with department and year fixed effects and errors clustered by department. The probit model estimates {g(rob.get('(2) Probit ponderado', {}).get('est', 0))} and the linear model {g(rob.get('(3) Probabilidad lineal (MPL)', {}).get('est', 0))} points.

## Approach 3: instrumental variables
The instrument is department-year digital intensity excluding the woman herself. The first stage has an F statistic of {g(iv.get('Primera etapa: estadístico F (robusto, 1 instrumento)', 0), 0)} and the exogeneity test does not reject the null hypothesis (p = {g(iv.get('Segunda etapa logit: valor p de v̂ (prueba de exogeneidad)', 0), 3)}). The control function estimates {g(iv.get('AME TD, función de control logit (p.p.)', 0))} points and 2SLS {g(iv.get('Efecto TD, MC2E vía función de control MPL (p.p.)', 0))} points, with intervals that include zero.

## Care and the pandemic
The difference in the association between women with and without care burdens is {g(cuid.get('est', 0))} points (p = {g(cuid.get('p', 0), 2)}) and the difference between the pandemic and the rest of the period is {g(pan.get('est', 0))} points (p = {g(pan.get('p', 0), 2)}); neither is statistically significant.

## Nariño
In {s1['anio']}, female labor force participation in Nariño was {g(nar['tgp'])}% and digital technology use {g(nar['uso'])}%; between {s0['anio']} and {s1['anio']}, use increased by {g(nar['duso'])} percentage points.
"""
    es = es.replace(f"{d['meta']['n']:,}", f"{d['meta']['n']:,}".replace(",", "."))
    sep = lambda t: re.sub(r"^(#+ .*)$", r"\1\n", t, flags=re.M)     # línea en blanco tras cada título
    return sep(es), sep(en)


def construir_corpus(datos):
    out = []
    es, en = ficha_tecnica(datos)
    tmp = F("data", "_ficha")
    os.makedirs(tmp, exist_ok=True)
    for nombre, txt in (("ficha_tecnica_es.md", es), ("ficha_tecnica_en.md", en)):
        ruta = os.path.join(tmp, nombre)
        open(ruta, "w", encoding="utf8").write(txt)
        out += pasajes(ruta)
    for ruta in sorted(glob.glob(F("fuentes", "corpus", "*"))):
        if ruta.lower().endswith((".docx", ".md", ".txt")) and not os.path.basename(ruta).startswith("~$"):
            p = pasajes(ruta)
            print(f"  corpus: {os.path.basename(ruta)} → {len(p)} pasajes")
            out += p
    for k, p in enumerate(out):
        p["id"] = k
    for f_ in glob.glob(os.path.join(tmp, "*")):
        os.remove(f_)
    os.rmdir(tmp)
    return out


# ----------------------------------------------------------------------------- geometría
def geometria():
    try:
        g = json.loads(urllib.request.urlopen(GEO_URL, timeout=30).read().decode("utf8"))
    except Exception as e:
        print(f"  geometría: no se pudo descargar ({type(e).__name__}); el navegador la intentará cargar en línea.")
        return None
    def simp(r):
        out = []
        for x, y in r:
            q = [round(x, 3), round(y, 3)]
            if not out or q != out[-1]:
                out.append(q)
        return out
    feats = []
    for f in g.get("features", []):
        geo = f.get("geometry") or {}
        if geo.get("type") == "Polygon":
            geo = {"type": "Polygon", "coordinates": [simp(r) for r in geo["coordinates"]]}
        elif geo.get("type") == "MultiPolygon":
            geo = {"type": "MultiPolygon", "coordinates": [[simp(r) for r in p] for p in geo["coordinates"]]}
        feats.append({"type": "Feature", "properties": f.get("properties", {}), "geometry": geo})
    return {"type": "FeatureCollection", "features": feats}


# ----------------------------------------------------------------------------- principal
def escribir_js(nombre, var, obj):
    os.makedirs(F("data"), exist_ok=True)
    txt = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    with open(F("data", nombre), "w", encoding="utf8") as fh:
        fh.write(f"window.{var}={txt};\n")
    print(f"  data/{nombre}: {len(txt) / 1024:.0f} KB")


def main():
    print("Construyendo el observatorio…")
    datos = construir_datos()
    escribir_js("observatorio.js", "OBS", datos)
    escribir_js("corpus.js", "CORPUS", construir_corpus(datos))
    geo = geometria()
    if geo:
        escribir_js("geo.js", "GEO", geo)
    print("Listo. Publique la carpeta completa en Netlify (index.html está en la raíz).")
    if "--servir" in sys.argv:
        import http.server, socketserver, webbrowser
        os.chdir(RAIZ)
        with socketserver.TCPServer(("", 8000), http.server.SimpleHTTPRequestHandler) as srv:
            print("Vista previa: http://localhost:8000  (Ctrl+C para salir)")
            webbrowser.open("http://localhost:8000")
            srv.serve_forever()


if __name__ == "__main__":
    main()
