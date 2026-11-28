# =============================================================================
# Uso de tecnologías digitales y participación laboral femenina en Colombia,
# 2019–2024 (ECV-DANE) · ENTREGA FINAL · SCRIPT ÚNICO PARA GOOGLE COLAB
#
# Autores: Chicaiza Obando, Guerrero Martínez y Meneses Ortega
# Seminario de Investigación Regional II · Universidad de Nariño
#
# Qué hace, en orden:
#   0. Carga la BASE ANALÍTICA que construye construir_base_ecv.py desde los
#      microdatos públicos (mujeres de 15+ años, variables armonizadas).
#   1. AUDITORÍA: verifica que la base reproduce la corrida nueva del equipo
#      (N = 541.759; tablas A0, A1, A2, 1, 4, 6 y 7). Si una verificación
#      crítica falla, se marca en auditoria_verificaciones.csv y el cuaderno
#      no completa el artículo con esas cifras.
#   2. Descriptivos anuales y rastreador departamento-año (observatorio).
#   3. MÉTODO 1 · Logit ponderado con efectos fijos de departamento y año
#      (selección en observables, forma paramétrica). EMP con método delta.
#      Variante: modelo lineal de probabilidad (MLP) con los mismos EF.
#   4. MÉTODO 2 · Estimador doblemente robusto AIPW (puntaje de propensión +
#      modelos de resultado): ATE y ATT, soporte común y balance.
#   5. MÉTODO 3 · Variables instrumentales: intensidad digital del
#      departamento-año sin el propio hogar (leave-one-out). MC2E lineal y
#      función de control en el logit (Rivers y Vuong, 1988), con prueba de
#      exogeneidad.
#   6. Evolución por periodo (pre 2019, pandemia 2020–21, pos 2022–24) con
#      los tres métodos, heterogeneidad (H2) y sensibilidad de Oster (2019).
#   7. Guarda CSV + JSON del observatorio + resultados.zip.
#
# Uso: lo ejecuta el cuaderno único (no hay que copiar ni pegar nada).
# No usa datos simulados ni imputaciones. Todas las cifras salen de la base.
# =============================================================================
import os, sys, json, time, zipfile, glob, warnings
import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore", category=RuntimeWarning)

# ----------------------------- CONFIGURACIÓN ---------------------------------
# (a) Ruta de la base analítica si NO se corre en la misma sesión del notebook.
#     Formatos: .pkl, .parquet o .csv. Vacío = usar la variable `df` en memoria.
RUTA_BASE = os.environ.get("ECV_BASE", "")
NOMBRE_DF_EN_MEMORIA = "df"          # nombre del DataFrame en el notebook

# (b) Nombres de columnas en la base. AJUSTAR a los del notebook.
#     Los marcados con (*) son los documentados en las notas de armonización.
COL = dict(
    y="fep",                  # (*) 1 = ocupada o desocupada; 0 = fuera de la FT
    d="uso_digital",          # 1 = usó internet en el último año (definición de la 2.ª entrega)
    internet="internet",      # 1 = usa internet (P1084 1–4). Robustez
    smartphone="smartphone",  # 1 = tiene smartphone (P1082S2). Robustez
    edad="edad",              # P6040
    educ="nivel_educ",        # 4 niveles (P8587). Categórica
    civil=None,               # la corrida nueva no incluye estado civil
    cuidado="cargas_cuidado", # 1 = otra persona del hogar menor de 6 años o de 80+
    urbana="urbana",          # 1 = cabecera (CLASE = 1)
    depto="depto",            # P1_DEPARTAMENTO (código DANE)
    anio="anio",              # año de la encuesta
    fex="fex_c",              # (*) factor de expansión de la ECV
    hogar=None,               # None: el instrumento excluye solo a la propia persona (corrida nueva)
    mujer=None,               # si la base trae hombres: columna 1 = mujer
    region="region",          # región DANE (9 categorías, variable REGION) para heterogeneidad
)
EDAD_CENTRO = 0               # si la columna de edad está centrada (p. ej. edad_c = edad − 40), poner 40
CONTROLES_EXTRA = []          # 2.ª entrega: estrato y servicios de la vivienda, p. ej. ["estrato", "servicios"]
                              # (no incluir ingreso laboral: se determina con la participación)

# (c) Cifras de la 2.ª entrega para la auditoría. Formato:
#     "nombre": (valor_publicado, tolerancia). Vacío = la auditoría solo informa.
#     Ejemplos (reemplazar por las cifras reales de la 2.ª entrega):
#       "TGP_mujeres_2019": (xx.xx, 0.05),   # en %
#       "uso_digital_2024": (xx.xx, 0.05),   # en %
#       "EMP_logit_base":   (0.xxxx, 0.0005) # efecto marginal promedio
ESPERADO = {
    # Corrida nueva del equipo (tablas A1, A2, 1, 4, 6 y 7 de resultados.zip)
    "n_muestra": (541759, 0),
    "TGP_mujeres_2019": (50.88, 0.05), "TGP_mujeres_2020": (45.97, 0.05), "TGP_mujeres_2021": (48.31, 0.05),
    "TGP_mujeres_2022": (49.43, 0.05), "TGP_mujeres_2023": (49.97, 0.05), "TGP_mujeres_2024": (51.76, 0.05),
    "uso_digital_2019": (62.33, 0.05), "uso_digital_2020": (67.47, 0.05), "uso_digital_2021": (70.82, 0.05),
    "uso_digital_2022": (71.98, 0.05), "uso_digital_2023": (77.30, 0.05), "uso_digital_2024": (79.96, 0.05),
    "EMP_logit_base": (0.074112, 0.0015),
    # No críticas (informan si la réplica es exacta en otros resultados)
    "EMP_MLP": (0.077187, 0.0005), "EMP_probit": (0.073714, 0.0005),
    "pct_fep": (49.405, 0.05), "pct_uso_digital": (71.828, 0.05), "pct_cargas": (25.352, 0.05),
    "pct_urbana": (78.784, 0.05), "pct_educ_primaria": (29.305, 0.05), "pct_educ_secundaria": (12.668, 0.05),
    "pct_educ_media": (30.011, 0.05), "pct_educ_superior": (28.017, 0.05), "edad_media": (45.145, 0.05),
    "IV_coef_primera_etapa_pp": (0.0084, 0.0005), "IV_F_primera_etapa": (1739.97, 87.0),
    "IV_MC2E": (-0.051356, 0.005), "IV_FC_EMP": (-0.067895, 0.005),
}
NO_CRITICAS = {"EMP_MLP", "EMP_probit", "pct_fep", "pct_uso_digital", "pct_cargas", "pct_urbana",
               "pct_educ_primaria", "pct_educ_secundaria", "pct_educ_media", "pct_educ_superior", "edad_media",
               "IV_coef_primera_etapa_pp", "IV_F_primera_etapa", "IV_MC2E", "IV_FC_EMP"}
ANIOS = list(range(2019, 2025))
IV_POBLACION = "muestra"      # intensidad digital calculada en la muestra de estimación (corrida nueva)

PERIODOS = {2018: "1 Pre (2019)", 2019: "1 Pre (2019)",
            2020: "2 Pandemia (2020–21)", 2021: "2 Pandemia (2020–21)",
            2022: "3 Pos (2022–24)", 2023: "3 Pos (2022–24)", 2024: "3 Pos (2022–24)"}
RECORTE_PS = (0.01, 0.99)     # soporte común del puntaje de propensión
B_BOOT = int(os.environ.get("ECV_B", 0))    # réplicas bootstrap por departamento (función de control); 0 = EE condicional
SEMILLA = 2026
SALIDA = os.environ.get("ECV_SALIDA", os.path.abspath("resultados"))
os.makedirs(SALIDA, exist_ok=True)
R = SALIDA + "/"

REGIONES = {1: "Caribe", 2: "Oriental", 3: "Central", 4: "Pacífica", 5: "Bogotá", 6: "Antioquia",
            7: "Valle del Cauca", 8: "San Andrés", 9: "Orinoquía-Amazonía"}
DEPTOS = {5: "Antioquia", 8: "Atlántico", 11: "Bogotá D. C.", 13: "Bolívar", 15: "Boyacá", 17: "Caldas",
          18: "Caquetá", 19: "Cauca", 20: "Cesar", 23: "Córdoba", 25: "Cundinamarca", 27: "Chocó",
          41: "Huila", 44: "La Guajira", 47: "Magdalena", 50: "Meta", 52: "Nariño",
          54: "Norte de Santander", 63: "Quindío", 66: "Risaralda", 68: "Santander", 70: "Sucre",
          73: "Tolima", 76: "Valle del Cauca", 81: "Arauca", 85: "Casanare", 86: "Putumayo",
          88: "San Andrés", 91: "Amazonas", 94: "Guainía", 95: "Guaviare", 97: "Vaupés", 99: "Vichada"}
BITACORA = []


def log(**kw):
    BITACORA.append(kw)
    print("  ·", ", ".join(f"{k}={v}" for k, v in kw.items()), flush=True)


# =============================================================================
# 0. CARGA Y PREPARACIÓN DE LA BASE
# =============================================================================
def cargar_base():
    if RUTA_BASE:
        ext = os.path.splitext(RUTA_BASE)[1].lower()
        lector = {".pkl": pd.read_pickle, ".parquet": pd.read_parquet, ".csv": pd.read_csv}[ext]
        base = lector(RUTA_BASE)
        log(fuente=RUTA_BASE)
    else:
        g = globals().get(NOMBRE_DF_EN_MEMORIA)
        try:                                   # en Colab/Jupyter, la sesión del notebook
            import __main__
            g = g if g is not None else getattr(__main__, NOMBRE_DF_EN_MEMORIA, None)
        except Exception:
            pass
        if g is None:
            raise SystemExit(f"No hay RUTA_BASE ni un DataFrame '{NOMBRE_DF_EN_MEMORIA}' en memoria.")
        base = g.copy()
        log(fuente=f"DataFrame en memoria '{NOMBRE_DF_EN_MEMORIA}'")
    necesarias = [v for k, v in COL.items() if v and k not in ("internet", "smartphone", "hogar", "mujer", "region")]
    faltan = [c for c in necesarias + CONTROLES_EXTRA if c not in base.columns]
    if faltan:
        raise SystemExit(f"Faltan columnas {faltan}. Ajuste el diccionario COL. "
                         f"Columnas disponibles: {sorted(base.columns)[:80]}")
    return base


def preparar(base):
    """Muestra de estimación: mujeres de 15+ años con datos completos.
    Devuelve la muestra de mujeres y, si la base trae hombres, la base completa
    (sirve para calcular la intensidad digital departamento-año)."""
    b = base.copy()
    b["_anio"] = pd.to_numeric(b[COL["anio"]], errors="coerce").astype("Int64")
    b["_depto"] = pd.to_numeric(b[COL["depto"]], errors="coerce").astype("Int64")
    b["_w"] = pd.to_numeric(b[COL["fex"]], errors="coerce")
    b["_y"] = pd.to_numeric(b[COL["y"]], errors="coerce")
    b["_d"] = pd.to_numeric(b[COL["d"]], errors="coerce")
    b["_edad"] = pd.to_numeric(b[COL["edad"]], errors="coerce") + EDAD_CENTRO
    if COL["hogar"] and COL["hogar"] in b.columns:
        b["_hogar"] = b[COL["hogar"]].astype(str) + "_" + b["_anio"].astype(str)
    else:
        b["_hogar"] = np.arange(len(b)).astype(str)     # sin hogar: deja fuera a la propia persona
        log(aviso="sin identificador de hogar: el instrumento excluye solo a la propia persona")
    b = b[(b["_edad"] >= 15) & (b["_w"] > 0) & b["_anio"].isin(ANIOS)]
    completa = b.copy()
    if COL["mujer"]:
        b = b[pd.to_numeric(b[COL["mujer"]], errors="coerce") == 1]
    usadas = ["_anio", "_depto", "_w", "_y", "_d", "_edad", COL["educ"],
              COL["cuidado"], COL["urbana"]] + ([COL["civil"]] if COL.get("civil") else []) + CONTROLES_EXTRA
    n0 = len(b)
    b = b.dropna(subset=usadas).copy()
    log(muestra_mujeres_15mas=n0, con_datos_completos=len(b), descartadas=n0 - len(b))
    for c in ("_y", "_d"):
        vals = set(np.unique(b[c]))
        if not vals <= {0, 1}:
            raise SystemExit(f"{c} debe ser 0/1; valores encontrados: {sorted(vals)[:10]}")
    b["_periodo"] = b["_anio"].astype(int).map(PERIODOS)
    b["_wn"] = b["_w"] / b["_w"].mean()                 # factor normalizado (media 1)
    b = b.reset_index(drop=True)
    return b, completa


# =============================================================================
# Herramientas de estimación (numpy puro, ponderadas, errores por conglomerado)
# =============================================================================
def dummies(s, prefijo):
    return pd.get_dummies(s.astype(str), prefix=prefijo, drop_first=True, dtype=float)


def controles(b):
    """Matriz de controles sin la variable digital: edad, edad², educación,
    estado civil, cargas de cuidado, zona y extras + EF de departamento y año."""
    partes = [pd.DataFrame({"edad": b["_edad"], "edad2_100": b["_edad"] ** 2 / 100,
                            "cuidado": pd.to_numeric(b[COL["cuidado"]]),
                            "urbana": pd.to_numeric(b[COL["urbana"]])}),
              dummies(b[COL["educ"]], "educ")] + ([dummies(b[COL["civil"]], "civil")] if COL.get("civil") else [])
    for c in CONTROLES_EXTRA:
        partes.append(dummies(b[c], c) if b[c].dtype == object else pd.DataFrame({c: pd.to_numeric(b[c])}))
    partes += [dummies(b["_depto"], "ef_depto"), dummies(b["_anio"], "ef_anio")]
    Xc = pd.concat(partes, axis=1)
    Xc.insert(0, "const", 1.0)
    return Xc


def logit_w(X, y, w, iters=100, tol=1e-9):
    """Logit ponderado por Newton-Raphson. Devuelve coeficientes."""
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -35, 35)))
        H = X.T @ (X * (w * p * (1 - p))[:, None])
        paso = np.linalg.solve(H + 1e-9 * np.eye(len(b)), X.T @ (w * (y - p)))
        b += paso
        if np.max(np.abs(paso)) < tol:
            break
    return b


def sandwich(H_inv, scores, g):
    """Varianza robusta por conglomerados con corrección de muestra finita."""
    G = len(np.unique(g))
    S = pd.DataFrame(scores).groupby(g).sum().values
    n, k = scores.shape
    c = G / (G - 1) * (n - 1) / (n - k)
    return c * H_inv @ (S.T @ S) @ H_inv


def logit_cluster(X, y, w, g):
    b = logit_w(X, y, w)
    p = 1 / (1 + np.exp(-np.clip(X @ b, -35, 35)))
    H_inv = np.linalg.pinv(X.T @ (X * (w * p * (1 - p))[:, None]))
    V = sandwich(H_inv, (w * (y - p))[:, None] * X, g)
    return b, V


def wls_cluster(X, y, w, g):
    XtWX_inv = np.linalg.pinv(X.T @ (X * w[:, None]))
    b = XtWX_inv @ (X.T @ (w * y))
    e = y - X @ b
    V = sandwich(XtWX_inv, (w * e)[:, None] * X, g)
    return b, V, e


def t_crit(G):
    return stats.t.ppf(0.975, G - 1)          # valores críticos t(G−1), G = n.º de departamentos


def fila(metodo, estimando, est, ee, G, n, extra=None):
    t = est / ee if ee > 0 else np.nan
    pv = 2 * (1 - stats.t.cdf(abs(t), G - 1)) if np.isfinite(t) else np.nan
    tc = t_crit(G)
    r = dict(metodo=metodo, estimando=estimando, estimacion=est, ee=ee, t=t, p_valor=pv,
             ic95_inf=est - tc * ee, ic95_sup=est + tc * ee, n=int(n), conglomerados=int(G))
    r.update(extra or {})
    return r


def emp_logit(Xbuilder, b, V, w, mascara=None):
    """EMP de la variable digital: media ponderada de Λ(x·b | d=1) − Λ(x·b | d=0).
    Xbuilder(dval) devuelve la matriz con d fijado (y sus interacciones).
    Gradiente analítico para el método delta."""
    X1, X0 = Xbuilder(1.0), Xbuilder(0.0)
    m = np.ones(len(w), bool) if mascara is None else mascara
    p1, p0 = 1 / (1 + np.exp(-X1[m] @ b)), 1 / (1 + np.exp(-X0[m] @ b))
    ww = w[m] / w[m].sum()
    emp = float(ww @ (p1 - p0))
    grad = (X1[m] * (ww * p1 * (1 - p1))[:, None]).sum(0) - (X0[m] * (ww * p0 * (1 - p0))[:, None]).sum(0)
    return emp, float(np.sqrt(grad @ V @ grad)), grad


# =============================================================================
# 1. AUDITORÍA Y 2. DESCRIPTIVOS
# =============================================================================
CHECKS = []


def chk(nombre, obtenido, critico=None):
    critico = (nombre not in NO_CRITICAS) if critico is None else critico
    if nombre not in ESPERADO:
        CHECKS.append(dict(verificacion=nombre, obtenido=round(float(obtenido), 6), esperado=None,
                           ok=None, critica=critico, nota="sin cifra de referencia en ESPERADO"))
        return
    v, tol = ESPERADO[nombre]
    ok = abs(obtenido - v) <= tol
    CHECKS.append(dict(verificacion=nombre, obtenido=round(float(obtenido), 6), esperado=v,
                       tolerancia=tol, diferencia=round(float(obtenido - v), 6), ok=bool(ok), critica=critico))


def media_w(x, w):
    """Media ponderada; NaN si la celda está vacía (p. ej., variable ausente ese año)."""
    w = np.asarray(w, float)
    return float(np.average(x, weights=w)) if len(w) and w.sum() > 0 else np.nan


def descriptivos(b):
    filas = []
    extra = [c for c in (COL["internet"], COL["smartphone"]) if c and c in b.columns]
    for a, x in b.groupby("_anio"):
        r = {"anio": int(a), "n": len(x), "poblacion_expandida": float(x["_w"].sum()),
             "TGP_mujeres": 100 * media_w(x["_y"], x["_w"]),
             "uso_digital": 100 * media_w(x["_d"], x["_w"]),
             "TGP_usuarias": 100 * media_w(x.loc[x["_d"] == 1, "_y"], x.loc[x["_d"] == 1, "_w"]),
             "TGP_no_usuarias": 100 * media_w(x.loc[x["_d"] == 0, "_y"], x.loc[x["_d"] == 0, "_w"]),
             "n_no_usuarias": int((x["_d"] == 0).sum())}
        for c in extra:
            z = x.dropna(subset=[c])
            r[f"{c}_pct"] = 100 * media_w(pd.to_numeric(z[c]), z["_w"])
        for zona, lab in ((1, "urbana"), (0, "rural")):
            z = x[pd.to_numeric(x[COL["urbana"]]) == zona]
            r[f"TGP_{lab}"] = 100 * media_w(z["_y"], z["_w"]) if len(z) else np.nan
            r[f"uso_digital_{lab}"] = 100 * media_w(z["_d"], z["_w"]) if len(z) else np.nan
        filas.append(r)
    t = pd.DataFrame(filas)
    t["brecha_usuarias_menos_no"] = t["TGP_usuarias"] - t["TGP_no_usuarias"]
    for _, r in t.iterrows():
        chk(f"TGP_mujeres_{int(r.anio)}", r.TGP_mujeres)
        chk(f"uso_digital_{int(r.anio)}", r.uso_digital)
    return t


def rastreador(b):
    """Indicadores por departamento y año para el observatorio.
    Celdas con menos de 100 casos se marcan como de baja precisión."""
    filas = []
    for (a, dp), x in b.groupby(["_anio", "_depto"]):
        filas.append({"anio": int(a), "depto": int(dp), "departamento": DEPTOS.get(int(dp), str(dp)),
                      "n": len(x), "TGP_mujeres": 100 * media_w(x["_y"], x["_w"]),
                      "uso_digital": 100 * media_w(x["_d"], x["_w"]),
                      "precision": "baja" if len(x) < 100 else "adecuada"})
    return pd.DataFrame(filas)


def por_grupo(b, col, nombre):
    filas = []
    for (a, gval), x in b.groupby(["_anio", col]):
        filas.append({"anio": int(a), "dimension": nombre, "categoria": str(gval), "n": len(x),
                      "TGP_mujeres": 100 * media_w(x["_y"], x["_w"]),
                      "uso_digital": 100 * media_w(x["_d"], x["_w"])})
    return pd.DataFrame(filas)


# =============================================================================
# 3. MÉTODO 1 · LOGIT CON EFECTOS FIJOS (+ MLP)
# =============================================================================
def metodo1(b, Xc, dcol="_d", etiqueta="uso_digital"):
    w, y, g = b["_wn"].values, b["_y"].values.astype(float), b["_depto"].values
    G, n = len(np.unique(g)), len(b)
    C = Xc.values
    build = lambda dv: np.column_stack([np.full(n, dv), C])
    X = np.column_stack([b[dcol].values.astype(float), C])
    bl, Vl = logit_cluster(X, y, w, g)
    emp, ee, _ = emp_logit(build, bl, Vl, w)
    out = [fila("M1 Logit EF", f"EMP {etiqueta}", emp, ee, G, n,
                {"coef_logodds": bl[0], "ee_logodds": np.sqrt(Vl[0, 0]), "odds_ratio": np.exp(bl[0])})]
    bm, Vm, e = wls_cluster(X, y, w, g)
    r2 = 1 - (w * e ** 2).sum() / (w * (y - np.average(y, weights=w)) ** 2).sum()
    out.append(fila("M1b MLP EF", f"efecto {etiqueta}", bm[0], np.sqrt(Vm[0, 0]), G, n, {"R2": r2}))
    return out, (bl, Vl, bm, r2)


def metodo1_interaccion(b, Xc, grupo, nombre):
    """Logit con d × grupo: EMP de d dentro de cada categoría del grupo y
    prueba de Wald (delta) de igualdad de EMP entre categorías."""
    w, y, g = b["_wn"].values, b["_y"].values.astype(float), b["_depto"].values
    G, n = len(np.unique(g)), len(b)
    niveles = sorted(b[grupo].astype(str).unique())
    M = np.column_stack([(b[grupo].astype(str) == lv).values.astype(float) for lv in niveles])
    C = Xc.values
    # d × indicadoras de cada categoría. Los efectos principales del grupo ya están en
    # los controles (cuidado, zona, educación) o absorbidos por los EF de año (periodo, año).
    build = lambda dv: np.column_stack([dv * M, C])
    X = np.column_stack([b["_d"].values[:, None] * M, C])
    bl, Vl = logit_cluster(X, y, w, g)
    filas, grads, emps = [], [], []
    for j, lv in enumerate(niveles):
        m = (b[grupo].astype(str) == lv).values
        emp, ee, gr = emp_logit(build, bl, Vl, w, m)
        emps.append(emp); grads.append(gr)
        filas.append(fila("M1 Logit EF", f"EMP uso_digital | {nombre} = {lv}", emp, ee, G, int(m.sum())))
    Gm = np.array(grads)
    Rm = np.column_stack([np.ones(len(niveles) - 1), -np.eye(len(niveles) - 1)])   # e1 − ej
    dif = Rm @ np.array(emps)
    Vd = Rm @ Gm @ Vl @ Gm.T @ Rm.T
    W = float(dif @ np.linalg.pinv(Vd) @ dif)
    q = len(dif)
    pF = 1 - stats.f.cdf(W / q, q, G - 1)
    for f_ in filas:
        f_.update({"wald_igualdad_F": W / q, "wald_gl": f"({q}, {G-1})", "wald_p": pF})
    # Diferencias por pares (categoría j − categoría i), método delta
    Vg = Gm @ Vl @ Gm.T
    for i_ in range(len(niveles)):
        for j_ in range(i_ + 1, len(niveles)):
            d_ = emps[j_] - emps[i_]
            se_ = float(np.sqrt(max(Vg[j_, j_] + Vg[i_, i_] - 2 * Vg[i_, j_], 0)))
            filas.append(fila("M1 Logit EF · diferencia", f"Diferencia {nombre}: {niveles[j_]} − {niveles[i_]}",
                              d_, se_, G, n))
    return filas


# =============================================================================
# 4. MÉTODO 2 · AIPW (DOBLEMENTE ROBUSTO)
# =============================================================================
def metodo2(b, Xc, recorte=RECORTE_PS, etiqueta=""):
    w, y, d, g = b["_wn"].values, b["_y"].values.astype(float), b["_d"].values.astype(float), b["_depto"].values
    C = Xc.values
    bps = logit_w(C, d, w)                                   # puntaje de propensión
    e = 1 / (1 + np.exp(-C @ bps))
    sop = (e >= recorte[0]) & (e <= recorte[1])
    pct_fuera = 100 * (1 - w[sop].sum() / w.sum())
    w, y, d, g, e, C = w[sop], y[sop], d[sop], g[sop], e[sop], C[sop]
    G, n = len(np.unique(g)), len(y)
    b1 = logit_w(C[d == 1], y[d == 1], w[d == 1])            # modelos de resultado
    b0 = logit_w(C[d == 0], y[d == 0], w[d == 0])
    mu1, mu0 = 1 / (1 + np.exp(-C @ b1)), 1 / (1 + np.exp(-C @ b0))
    # ATE: función de influencia del estimador AIPW
    psi = mu1 - mu0 + d * (y - mu1) / e - (1 - d) * (y - mu0) / (1 - e)
    ate = float(np.average(psi, weights=w))
    # ATT
    pbar = np.average(d, weights=w)
    num = d * (y - mu0) - (1 - d) * e / (1 - e) * (y - mu0)
    att = float(np.average(num, weights=w) / pbar)
    phi_att = (num - d * att) / pbar

    def ee_if(phi, theta):
        S = pd.Series(w * (phi - theta) / w.sum()).groupby(g).sum().values
        return float(np.sqrt(G / (G - 1) * (S ** 2).sum()))
    extra = {"recorte_ps": f"{recorte}", "pct_pob_fuera_soporte": pct_fuera,
             "ps_min": float(e.min()), "ps_max": float(e.max())}
    out = [fila("M2 AIPW", f"ATE uso_digital{etiqueta}", ate, ee_if(psi, ate), G, n, extra),
           fila("M2 AIPW", f"ATT uso_digital{etiqueta}", att, ee_if(phi_att, 0.0), G, n, extra)]
    # Balance: diferencias estandarizadas antes y después de ponderar (pesos ATT)
    cov = [c for c in Xc.columns if not c.startswith(("ef_", "const"))]
    Xb = Xc.loc[sop, cov].values
    wt = np.where(d == 1, w, w * e / (1 - e))
    bal = []
    for j, c in enumerate(cov):
        x = Xb[:, j]
        s = np.sqrt((np.var(x[d == 1]) + np.var(x[d == 0])) / 2)
        if s == 0:
            continue
        smd0 = (np.average(x[d == 1], weights=w[d == 1]) - np.average(x[d == 0], weights=w[d == 0])) / s
        smd1 = (np.average(x[d == 1], weights=wt[d == 1]) - np.average(x[d == 0], weights=wt[d == 0])) / s
        bal.append({"covariable": c, "dif_estandarizada_sin_ponderar": smd0, "dif_estandarizada_ponderada": smd1})
    return out, pd.DataFrame(bal)


# =============================================================================
# 5. MÉTODO 3 · VARIABLES INSTRUMENTALES (leave-one-out departamento-año)
# =============================================================================
def instrumento(b, completa):
    if IV_POBLACION == "muestra":
        completa = b
    """Z = proporción ponderada de usuarias(os) digitales en el departamento-año,
    sin el propio hogar. Si la base trae hombres, Z se calcula con toda la
    población de 15+ años y se asigna a cada mujer."""
    c = completa.dropna(subset=["_d", "_anio", "_depto"]).copy()
    c["_wd"] = c["_w"] * c["_d"]
    celda = c.groupby(["_anio", "_depto"])[["_wd", "_w"]].sum().rename(columns={"_wd": "S_c", "_w": "W_c"})
    hog = c.groupby(["_anio", "_depto", "_hogar"])[["_wd", "_w"]].sum().rename(columns={"_wd": "S_h", "_w": "W_h"})
    z = b.merge(celda, left_on=["_anio", "_depto"], right_index=True, how="left") \
         .merge(hog, left_on=["_anio", "_depto", "_hogar"], right_index=True, how="left")
    return ((z["S_c"] - z["S_h"]) / (z["W_c"] - z["W_h"])).values


def tsls(y, D, Z, C, w, g):
    """MC2E ponderado con un regresor endógeno D, un instrumento Z y controles C."""
    Wz = np.column_stack([Z, C])
    pi, Vpi, v = wls_cluster(Wz, D, w, g)                      # primera etapa
    F = float(pi[0] ** 2 / Vpi[0, 0])                          # F robusto (un instrumento)
    Dhat = Wz @ pi
    Xh, X = np.column_stack([Dhat, C]), np.column_stack([D, C])
    A_inv = np.linalg.pinv(Xh.T @ (Xh * w[:, None]))
    beta = A_inv @ (Xh.T @ (w * y))
    u = y - X @ beta
    V = sandwich(A_inv, (w * u)[:, None] * Xh, g)
    return beta, V, pi, Vpi, F, v


def control_function(y, D, C, v, w, g):
    """Logit con el residuo de la primera etapa (Rivers y Vuong, 1988).
    EMP por la función estructural promedio (se promedia sobre v)."""
    X = np.column_stack([D, C, v])
    bcf, Vcf = logit_cluster(X, y, w, g)
    n = len(y)
    build = lambda dv: np.column_stack([np.full(n, dv), C, v])
    emp, ee_cond, _ = emp_logit(build, bcf, Vcf, w)
    control_function.ee_condicional = ee_cond          # EE condicional a la primera etapa (como la corrida nueva)
    return emp, bcf[-1], float(np.sqrt(Vcf[-1, -1]))


def metodo3(b, Xc, Z, etiqueta="", boot=True):
    ok = np.isfinite(Z)
    w, y, D, g = b["_wn"].values[ok], b["_y"].values[ok].astype(float), b["_d"].values[ok].astype(float), b["_depto"].values[ok]
    C, Zs = Xc.values[ok], Z[ok]
    G, n = len(np.unique(g)), len(y)
    beta, V, pi, Vpi, F, v = tsls(y, D, Zs, C, w, g)
    out = [fila("M3 VI-MC2E", f"efecto uso_digital{etiqueta}", beta[0], np.sqrt(V[0, 0]), G, n,
                {"primera_etapa_coef_Z": pi[0], "primera_etapa_ee": np.sqrt(Vpi[0, 0]), "F_primera_etapa": F})]
    emp, rho, ee_rho = control_function(y, D, C, v, w, g)
    ee_emp = control_function.ee_condicional            # sin bootstrap: EE condicional a la primera etapa
    if boot and B_BOOT > 0:
        rng, deps, reps = np.random.default_rng(SEMILLA), np.unique(g), []
        idx_por = {dp: np.where(g == dp)[0] for dp in deps}
        t0 = time.time()
        for r in range(B_BOOT):
            elegidos = rng.choice(deps, len(deps), replace=True)
            ii = np.concatenate([idx_por[dp] for dp in elegidos])
            nuevo_g = np.concatenate([np.full(len(idx_por[dp]), k) for k, dp in enumerate(elegidos)])
            # Los EF de departamento se recalculan con la etiqueta nueva (duplicados = conglomerados distintos)
            Cb = C[ii][:, [j for j, c in enumerate(Xc.columns) if not c.startswith("ef_depto")]]
            Cb = np.column_stack([Cb, pd.get_dummies(nuevo_g, drop_first=True, dtype=float).values])
            try:
                _, _, _, _, _, vb = tsls(y[ii], D[ii], Zs[ii], Cb, w[ii], nuevo_g)
                reps.append(control_function(y[ii], D[ii], Cb, vb, w[ii], nuevo_g)[0])
            except np.linalg.LinAlgError:
                continue
        ee_emp = float(np.std(reps, ddof=1))
        log(bootstrap_funcion_control=f"{len(reps)} réplicas en {time.time()-t0:.0f}s{etiqueta}")
    pv_rho = 2 * (1 - stats.t.cdf(abs(rho / ee_rho), G - 1))
    out.append(fila("M3 VI-Función de control (logit)", f"EMP uso_digital{etiqueta}", emp, ee_emp, G, n,
                    {"rho_residuo": rho, "ee_rho": ee_rho, "p_exogeneidad": pv_rho, "F_primera_etapa": F,
                     "B_bootstrap": B_BOOT if boot else 0}))
    return out


# =============================================================================
# 6. SENSIBILIDAD DE OSTER (2019) PARA EL MLP
# =============================================================================
def oster(b, Xc, bm_largo, r2_largo):
    """Aproximaciones de Oster (2019): δ que anula el efecto y β* con δ = 1,
    para Rmax = min(1,3·R̃; 1). El modelo corto solo incluye la constante."""
    w, y, d = b["_wn"].values, b["_y"].values.astype(float), b["_d"].values.astype(float)
    Xs = np.column_stack([d, np.ones(len(d))])
    bs = np.linalg.solve(Xs.T @ (Xs * w[:, None]), Xs.T @ (w * y))
    e = y - Xs @ bs
    r2c = 1 - (w * e ** 2).sum() / (w * (y - np.average(y, weights=w)) ** 2).sum()
    b0, bt, R0, Rt = bs[0], bm_largo, r2c, r2_largo
    Rmax = min(1.3 * Rt, 1.0)
    delta = bt * (Rt - R0) / ((b0 - bt) * (Rmax - Rt)) if (b0 - bt) * (Rmax - Rt) != 0 else np.nan
    bstar = bt - (b0 - bt) * (Rmax - Rt) / (Rt - R0) if Rt != R0 else np.nan
    return pd.DataFrame([{"beta_corto": b0, "R2_corto": R0, "beta_largo": bt, "R2_largo": Rt,
                          "Rmax": Rmax, "delta_que_anula_efecto": delta, "beta_ajustado_delta1": bstar}])


# =============================================================================
# 7. ROBUSTEZ DEL MÉTODO 1 (réplica de la Tabla 7 de la corrida nueva) Y APROPIACIÓN
# =============================================================================
def probit_cluster(X, y, w, g, iters=100, tol=1e-9):
    """Probit ponderado (Newton con información esperada) y varianza por conglomerados."""
    from scipy.stats import norm
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        xb = np.clip(X @ b, -30, 30)
        p, f = np.clip(norm.cdf(xb), 1e-12, 1 - 1e-12), norm.pdf(xb)
        H = X.T @ (X * (w * f ** 2 / (p * (1 - p)))[:, None])
        paso = np.linalg.solve(H + 1e-9 * np.eye(len(b)), X.T @ (w * (y - p) * f / (p * (1 - p))))
        b += paso
        if np.max(np.abs(paso)) < tol:
            break
    xb = X @ b
    p, f = np.clip(norm.cdf(xb), 1e-12, 1 - 1e-12), norm.pdf(xb)
    H_inv = np.linalg.pinv(X.T @ (X * (w * f ** 2 / (p * (1 - p)))[:, None]))
    V = sandwich(H_inv, (w * (y - p) * f / (p * (1 - p)))[:, None] * X, g)
    return b, V


def emp_probit(X1, X0, b, V, w):
    from scipy.stats import norm
    ww = w / w.sum()
    emp = float(ww @ (norm.cdf(X1 @ b) - norm.cdf(X0 @ b)))
    grad = (X1 * (ww * norm.pdf(X1 @ b))[:, None]).sum(0) - (X0 * (ww * norm.pdf(X0 @ b))[:, None]).sum(0)
    return emp, float(np.sqrt(grad @ V @ grad))


def robustez_m1(b, Xc):
    """Especificaciones (2)–(7) de la Tabla 7 de la corrida nueva."""
    filas = []
    g, y, n = b["_depto"].values, b["_y"].values.astype(float), len(b)
    G = len(np.unique(g))
    C = Xc.values
    X = np.column_stack([b["_d"].values.astype(float), C])
    bp, Vp = probit_cluster(X, y, b["_wn"].values, g)
    X1, X0 = X.copy(), X.copy(); X1[:, 0], X0[:, 0] = 1.0, 0.0
    e, ee = emp_probit(X1, X0, bp, Vp, b["_wn"].values)
    filas.append(fila("M1 Robustez", "(2) Probit ponderado", e, ee, G, n))
    chk("EMP_probit", e)
    bb = b.copy(); bb["_wn"] = 1.0
    filas.append(dict(metodo1(bb, Xc)[0][0], metodo="M1 Robustez", estimando="(4) Logit sin factor de expansión"))
    for nombre, m in (("(5) Logit, mujeres de 25 a 54 años", b["_edad"].between(25, 54).values),
                      ("(6) Logit sin 2020-2021", ~b["_anio"].isin([2020, 2021]).values)):
        bs = b[m].reset_index(drop=True)
        Xs = controles(bs); Xs = Xs.loc[:, (Xs.std() > 0) | (Xs.columns == "const")]
        filas.append(dict(metodo1(bs, Xs)[0][0], metodo="M1 Robustez", estimando=nombre))
    t = b["_anio"].astype(float).to_numpy() - 2019.0
    dep = b["_depto"].astype(int).to_numpy()
    tend = pd.DataFrame({f"tend_{d}": (dep == d).astype(float) * t for d in sorted(np.unique(dep))[1:]})
    Xt = pd.concat([Xc, tend], axis=1)
    filas.append(dict(metodo1(b, Xt)[0][0], metodo="M1 Robustez", estimando="(7) Logit + tendencias por departamento"))
    return filas


def apropiacion(b, Xc):
    """Uso de internet con fines de banca, educación o trámites (P1083S5–S7) frente a
    uso sin esos fines; categoría base: no usa internet. EMP de cada categoría y diferencia."""
    if "uso_con_fines" not in b.columns or b["uso_con_fines"].isna().all():
        return []
    bb = b.dropna(subset=["uso_con_fines", "uso_sin_fines"]).reset_index(drop=True)
    Xb = controles(bb)
    w, y, g = bb["_wn"].values, bb["_y"].values.astype(float), bb["_depto"].values
    G, n = len(np.unique(g)), len(bb)
    C = Xb.values
    X = np.column_stack([bb["uso_con_fines"].values, bb["uso_sin_fines"].values, C])
    bl, Vl = logit_cluster(X, y, w, g)
    ww = w / w.sum()
    def pr(a, c):
        Xs = np.column_stack([np.full(n, a), np.full(n, c), C]); p = 1 / (1 + np.exp(-Xs @ bl))
        return Xs, p
    X00, p00 = pr(0., 0.); X10, p10 = pr(1., 0.); X01, p01 = pr(0., 1.)
    gr = lambda Xs, p: (Xs * (ww * p * (1 - p))[:, None]).sum(0)
    g10, g01, g00 = gr(X10, p10), gr(X01, p01), gr(X00, p00)
    out = []
    for nom, est, grad in (("EMP uso con fines (banca, educación o trámites)", ww @ (p10 - p00), g10 - g00),
                           ("EMP uso sin esos fines", ww @ (p01 - p00), g01 - g00),
                           ("Diferencia: con fines − sin fines", ww @ (p10 - p01), g10 - g01)):
        out.append(fila("M1 Apropiación", nom, float(est), float(np.sqrt(grad @ Vl @ grad)), G, n,
                        {"pct_uso_con_fines": 100 * media_w(bb["uso_con_fines"], bb["_w"])}))
    return out


# =============================================================================
# 8. FIGURAS Y CIFRAS PARA EL ARTÍCULO
# =============================================================================
def figuras(per, het, R, desc=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False})
    hechas = []
    # Figura 3: asociación por periodo y enfoque (p.p., IC 95 %)
    P = pd.DataFrame(per)
    if len(P):
        P["periodo"] = P["estimando"].str.extract(r"(?:= |\| )(\d [^|]+)$")[0].str.strip()
        P = P[P["metodo"].isin(["M1 Logit EF", "M2 AIPW", "M3 VI-MC2E"]) &
              ~P["estimando"].str.startswith("ATT")]
        etiquetas = {"M1 Logit EF": "Enfoque 1: logit (EMP)", "M2 AIPW": "Enfoque 2: AIPW (ATE)",
                     "M3 VI-MC2E": "Enfoque 3: MC2E"}
        periodos = sorted(P["periodo"].dropna().unique())
        fig, ax = plt.subplots(1, 2, figsize=(9.0, 3.6), gridspec_kw={"width_ratios": [1.15, 1]})
        colores = {"M1 Logit EF": "#1f4e79", "M2 AIPW": "#c55a11", "M3 VI-MC2E": "#7f7f7f"}
        for k, (met, sub) in enumerate(P.groupby("metodo", sort=True)):
            if met == "M3 VI-MC2E":
                continue
            xs = [periodos.index(p_) + (k - 0.5) * 0.18 for p_ in sub["periodo"]]
            ax[0].errorbar(xs, 100 * sub["estimacion"], yerr=[100 * (sub["estimacion"] - sub["ic95_inf"]),
                           100 * (sub["ic95_sup"] - sub["estimacion"])], fmt="o", capsize=3,
                           color=colores[met], label=etiquetas[met])
        ax[0].set_xticks(range(len(periodos)))
        ax[0].set_xticklabels([p_[2:] for p_ in periodos], fontsize=9)
        ax[0].axhline(0, color="black", lw=0.6)
        ax[0].set_ylabel("Puntos porcentuales")
        ax[0].set_title("(a) Enfoques 1 y 2", fontsize=10)
        ax[0].legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
        m3 = P[P["metodo"] == "M3 VI-MC2E"]
        if len(m3):
            ax[1].errorbar(range(len(m3)), 100 * m3["estimacion"], yerr=[100 * (m3["estimacion"] - m3["ic95_inf"]),
                           100 * (m3["ic95_sup"] - m3["estimacion"])], fmt="s", capsize=3, color=colores["M3 VI-MC2E"])
            ax[1].set_xticks(range(len(m3)))
            ax[1].set_xticklabels([p_[2:] for p_ in m3["periodo"]], fontsize=9)
        ax[1].axhline(0, color="black", lw=0.6)
        ax[1].set_title("(b) Enfoque 3: MC2E", fontsize=10)
        fig.tight_layout()
        fig.savefig(R + "figura_periodos_enfoques.png", dpi=220)
        plt.close(fig); hechas.append("figura_periodos_enfoques.png")
    # Figura 4: heterogeneidad con el enfoque 1. (a) educación y área; (b) región
    H = pd.DataFrame(het)
    if len(H):
        H["dim"] = H["estimando"].str.extract(r"\| (\w+) =")[0]
        H["cat"] = H["estimando"].str.extract(r"= (.+)$")[0]
        nombres_area = {"0.0": "Rural", "1.0": "Cabecera", "0": "Rural", "1": "Cabecera"}
        def panel(ax, sub, titulo):
            ypos = np.arange(len(sub))[::-1]
            ax.errorbar(100 * sub["estimacion"], ypos, xerr=[100 * (sub["estimacion"] - sub["ic95_inf"]),
                        100 * (sub["ic95_sup"] - sub["estimacion"])], fmt="o", capsize=3, color="#1f4e79")
            for yy, v in zip(ypos, sub["estimacion"]):
                ax.annotate(f"{100 * v:.1f}".replace(".", ","), (100 * v, yy), xytext=(0, 6),
                            textcoords="offset points", ha="center", fontsize=8)
            ax.set_yticks(ypos); ax.set_yticklabels(sub["lab"], fontsize=9)
            ax.axvline(0, color="black", lw=0.6)
            ax.set_xlabel("EMP del uso de TD (p.p.)"); ax.set_title(titulo, fontsize=10)
        a = H[H["dim"].isin(["educacion", "urbana"])].copy()
        a["lab"] = [str(c_)[2:] if d_ == "educacion" else nombres_area.get(c_, c_) for d_, c_ in zip(a["dim"], a["cat"])]
        a = pd.concat([a[a["dim"] == "educacion"], a[a["dim"] == "urbana"]])
        r_ = H[H["dim"] == "region"].copy()
        r_["lab"] = r_["cat"]
        r_ = r_.sort_values("estimacion")
        dos = len(r_) > 0
        fig, ax = plt.subplots(1, 2 if dos else 1, figsize=(9.0, 4.0) if dos else (6.0, 3.6))
        ax = np.atleast_1d(ax)
        panel(ax[0], a, "(a) Educación y área")
        if dos:
            panel(ax[1], r_, "(b) Región del DANE")
        fig.tight_layout()
        fig.savefig(R + "figura_heterogeneidad.png", dpi=220)
        plt.close(fig); hechas.append("figura_heterogeneidad.png")
    return hechas


def cifras_articulo(tabla, per, anual, het, ost, apro, bal, desc, rob, R, difs=()):
    """Cifras con las que el cuaderno completa los marcadores {{…}} del artículo."""
    T = pd.DataFrame(tabla)
    def busca(df, met, est_ini):
        df = pd.DataFrame(df)
        if not len(df):
            return None
        r = df[df["metodo"].str.startswith(met) & df["estimando"].str.startswith(est_ini)]
        return r.iloc[0] if len(r) else None
    c = {}
    def put(k, r, escala=100):
        if r is None:
            return
        c[k] = escala * r["estimacion"]; c[k + "_LI"] = escala * r["ic95_inf"]; c[k + "_LS"] = escala * r["ic95_sup"]
        c[k + "_P"] = r["p_valor"]; c[k + "_EE"] = escala * r["ee"]; c[k + "_N"] = r["n"]
    put("M1", busca(T, "M1 Logit EF", "EMP uso_digital"))
    put("MLP", busca(T, "M1b MLP EF", "efecto uso_digital"))
    put("ATE", T[(T["metodo"] == "M2 AIPW") & (T["estimando"] == "ATE uso_digital")].iloc[0])
    put("ATT", T[(T["metodo"] == "M2 AIPW") & (T["estimando"] == "ATT uso_digital")].iloc[0])
    put("ATE05", busca(T, "M2 AIPW", "ATE uso_digital (recorte"))
    r = T[(T["metodo"] == "M2 AIPW") & (T["estimando"] == "ATE uso_digital")].iloc[0]
    c["PCT_FUERA"] = r["pct_pob_fuera_soporte"]
    c["SMD_ANTES"] = float(bal.iloc[:, 1].abs().max()); c["SMD_DESPUES"] = float(bal.iloc[:, 2].abs().max())
    c["N_COV_BAL"] = len(bal)
    c["N_SMD_ANTES_01"] = int((bal.iloc[:, 1].abs() > 0.1).sum()); c["N_SMD_DESPUES_01"] = int((bal.iloc[:, 2].abs() > 0.1).sum())
    put("MC2E", busca(T, "M3 VI-MC2E", "efecto uso_digital"))
    put("FC", busca(T, "M3 VI-Función de control", "EMP uso_digital"))
    r = busca(T, "M3 VI-MC2E", "efecto uso_digital")
    c["F1"] = r["F_primera_etapa"]; c["PI_PP"] = r["primera_etapa_coef_Z"] / 100
    r = busca(T, "M3 VI-Función de control", "EMP uso_digital")
    c["P_EXOG"] = r["p_exogeneidad"]; c["B_BOOT"] = r["B_bootstrap"]
    P = pd.DataFrame(per)
    for k_, lab in (("PRE", "1 Pre"), ("PAN", "2 Pandemia"), ("POS", "3 Pos")):
        put(f"M1_{k_}", next((x for _, x in P.iterrows() if x["metodo"] == "M1 Logit EF" and lab in x["estimando"]), None))
        put(f"ATE_{k_}", next((x for _, x in P.iterrows() if x["metodo"] == "M2 AIPW" and x["estimando"].startswith("ATE") and lab in x["estimando"]), None))
        put(f"MC2E_{k_}", next((x for _, x in P.iterrows() if x["metodo"] == "M3 VI-MC2E" and lab in x["estimando"]), None))
    r = next((x for _, x in P.iterrows() if x["metodo"] == "M1 Logit EF"), None)
    if r is not None:
        c["WALD_PER_P"] = r["wald_p"]
    A = pd.DataFrame(anual)
    A = A[A["metodo"] == "M1 Logit EF"] if len(A) else A
    for _, x in A.iterrows():
        c[f"M1_A{x['estimando'][-4:]}"] = 100 * x["estimacion"]
    if len(A):
        c["WALD_ANIO_P"] = A.iloc[0]["wald_p"]
        mx = A.loc[A["estimacion"].idxmax()]; mn = A.loc[A["estimacion"].idxmin()]
        c["ANIO_MAX"], c["M1_MAX"] = int(mx["estimando"][-4:]), 100 * mx["estimacion"]
        c["ANIO_MIN"], c["M1_MIN"] = int(mn["estimando"][-4:]), 100 * mn["estimacion"]
    Hh = pd.DataFrame(het)
    claves = {"educacion = 1 Primaria o menos": "HET_PRIM", "educacion = 2 Secundaria": "HET_SEC",
              "educacion = 3 Media": "HET_MED", "educacion = 4 Superior": "HET_SUP",
              "urbana = 1.0": "HET_URB", "urbana = 0.0": "HET_RUR", "urbana = 1": "HET_URB", "urbana = 0": "HET_RUR",
              "cargas_cuidado = 1.0": "HET_CON", "cargas_cuidado = 0.0": "HET_SIN",
              "cargas_cuidado = 1": "HET_CON", "cargas_cuidado = 0": "HET_SIN"}
    for _, x in Hh.iterrows():
        for k_, v in claves.items():
            if x["estimando"].endswith(k_):
                put(v, x); c[v.split("_")[0] + "_" + {"HET_PRIM": "EDUC", "HET_SEC": "EDUC", "HET_MED": "EDUC",
                    "HET_SUP": "EDUC", "HET_URB": "AREA", "HET_RUR": "AREA", "HET_CON": "CUID", "HET_SIN": "CUID"}[v] + "_P"] = x["wald_p"]
    Dd = pd.DataFrame(list(difs))
    pares = {"periodo: 2 Pandemia (2020–21) − 1 Pre (2019)": "DIF_PAN_PRE",
             "periodo: 3 Pos (2022–24) − 2 Pandemia (2020–21)": "DIF_POS_PAN",
             "periodo: 3 Pos (2022–24) − 1 Pre (2019)": "DIF_POS_PRE",
             "educacion: 4 Superior − 1 Primaria o menos": "DIF_SUP_PRIM",
             "urbana: 1.0 − 0.0": "DIF_URB_RUR", "urbana: 1 − 0": "DIF_URB_RUR",
             "cargas_cuidado: 1.0 − 0.0": "DIF_CON_SIN", "cargas_cuidado: 1 − 0": "DIF_CON_SIN"}
    for _, x in Dd.iterrows():
        k_ = pares.get(x["estimando"].replace("Diferencia ", ""))
        if k_:
            put(k_, x)
    reg = Hh[Hh["estimando"].str.contains(r"\| region = ")] if len(Hh) else Hh
    if len(reg):
        reg = reg.assign(nom=reg["estimando"].str.extract(r"region = (.+)$")[0])
        reg_ok = reg[reg["nom"] != "San Andrés"]
        mx, mn = reg_ok.loc[reg_ok["estimacion"].idxmax()], reg_ok.loc[reg_ok["estimacion"].idxmin()]
        c["REG_MAX_NOM"], c["REG_MIN_NOM"] = mx["nom"], mn["nom"]
        put("REG_MAX", mx); put("REG_MIN", mn)
        pac = reg[reg["nom"] == "Pacífica"]
        if len(pac):
            put("HET_PAC", pac.iloc[0])
        c["REG_P"] = reg.iloc[0]["wald_p"]
    o = ost.iloc[0]
    c["OSTER_DELTA"], c["OSTER_BSTAR"], c["OSTER_RMAX"] = o["delta_que_anula_efecto"], 100 * o["beta_ajustado_delta1"], o["Rmax"]
    c["OSTER_BCORTO"], c["OSTER_BLARGO"] = 100 * o["beta_corto"], 100 * o["beta_largo"]
    c["OSTER_R2C"], c["OSTER_R2L"] = o["R2_corto"], o["R2_largo"]
    for nom, k_ in (("EMP uso con", "APRO_CON"), ("EMP uso sin", "APRO_SIN"), ("Diferencia", "APRO_DIF")):
        put(k_, next((x for x in apro if x["estimando"].startswith(nom)), None))
    if apro:
        c["PCT_FINES"] = apro[0]["pct_uso_con_fines"]
    for x in rob:
        if x["estimando"].startswith("(2)"): put("PROBIT", x)
        if x["estimando"].startswith("(8)"): put("AMPL", x)
    put("SMART", busca(T, "M1 Logit EF", "EMP solo_smartphone"))
    put("INTERNET", busca(T, "M1 Logit EF", "EMP solo_internet"))
    c = {k: (None if v is None or (isinstance(v, float) and not np.isfinite(v)) else
             (int(v) if isinstance(v, (np.integer,)) else float(v) if isinstance(v, (float, np.floating)) else v))
         for k, v in c.items()}
    with open(R + "cifras_articulo.json", "w", encoding="utf-8") as fh:
        json.dump(c, fh, ensure_ascii=False, indent=1)
    return c


# =============================================================================
# EJECUCIÓN
# =============================================================================
if __name__ == "__main__":
    t_ini = time.time()
    print("=== 0. Base analítica ===", flush=True)
    b, completa = preparar(cargar_base())
    Xc = controles(b)
    G = b["_depto"].nunique()
    chk("n_muestra", len(b))
    log(n=len(b), departamentos=G, anios=sorted(b["_anio"].astype(int).unique().tolist()),
        controles=Xc.shape[1])
    # Tabla 1 de la corrida nueva (promedios ponderados del periodo completo)
    chk("pct_fep", 100 * media_w(b["_y"], b["_w"])); chk("pct_uso_digital", 100 * media_w(b["_d"], b["_w"]))
    chk("pct_cargas", 100 * media_w(pd.to_numeric(b[COL["cuidado"]]), b["_w"]))
    chk("pct_urbana", 100 * media_w(pd.to_numeric(b[COL["urbana"]]), b["_w"]))
    chk("edad_media", media_w(b["_edad"], b["_w"]))
    for k_, lab in (("primaria", "1 "), ("secundaria", "2 "), ("media", "3 "), ("superior", "4 ")):
        chk(f"pct_educ_{k_}", 100 * media_w(b[COL["educ"]].astype(str).str.startswith(lab).astype(float), b["_w"]))

    print("\n=== 1–2. Descriptivos, rastreador y auditoría ===", flush=True)
    desc = descriptivos(b); desc.to_csv(R + "descriptivos_anuales.csv", index=False)
    rast = rastreador(b); rast.to_csv(R + "rastreador_depto_anio.csv", index=False)
    grupos = pd.concat([por_grupo(b, COL["educ"], "educacion"), por_grupo(b, COL["cuidado"], "cargas_cuidado"),
                        por_grupo(b, COL["urbana"], "urbana")])
    grupos.to_csv(R + "descriptivos_por_grupo.csv", index=False)
    print(desc.round(2).to_string(index=False))

    print("\n=== 3. Método 1 · Logit EF, MLP y robustez ===", flush=True)
    res, (bl, Vl, bm, r2) = metodo1(b, Xc)
    chk("EMP_logit_base", res[0]["estimacion"]); chk("EMP_MLP", res[1]["estimacion"])
    robust = []
    for c, lab in ((COL["internet"], "solo_internet"), (COL["smartphone"], "solo_smartphone")):
        if c and c in b.columns:
            bb = b[b[c].notna()].reset_index(drop=True)
            bb["_alt"] = pd.to_numeric(bb[c])
            if len(bb) and set(np.unique(bb["_alt"])) <= {0, 1}:
                robust += metodo1(bb, controles(bb), "_alt", lab)[0]
    rob = robustez_m1(b, Xc)
    if "nivel_educ_ampliado" in completa.columns:          # incluye a quienes estudian (nivel en curso)
        cx = completa.copy()
        cx[COL["educ"]] = cx["nivel_educ_ampliado"]
        cx = cx.dropna(subset=["_anio", "_depto", "_w", "_y", "_d", "_edad", COL["educ"], COL["cuidado"],
                               COL["urbana"]]).reset_index(drop=True)
        cx["_periodo"] = cx["_anio"].astype(int).map(PERIODOS); cx["_wn"] = cx["_w"] / cx["_w"].mean()
        rob.append(dict(metodo1(cx, controles(cx))[0][0], metodo="M1 Robustez",
                        estimando="(8) Logit incluye a quienes estudian (nivel en curso)"))
    apro = apropiacion(b, Xc)
    pd.DataFrame(res[:2] + rob + robust + apro).to_csv(R + "m1_robustez_apropiacion.csv", index=False)
    print(pd.DataFrame(rob + apro)[["estimando", "estimacion", "ic95_inf", "ic95_sup", "n"]].round(4).to_string(index=False))

    print("\n=== 4. Método 2 · AIPW ===", flush=True)
    r2_, bal = metodo2(b, Xc)
    res += r2_
    res += metodo2(b, Xc, (0.05, 0.95), " (recorte 0,05–0,95)")[0]
    bal.to_csv(R + "m2_balance.csv", index=False)
    print(f"  máx. |dif. estandarizada|: sin ponderar {bal.iloc[:,1].abs().max():.3f} · ponderada {bal.iloc[:,2].abs().max():.3f}")

    print("\n=== 5. Método 3 · Variables instrumentales ===", flush=True)
    Z = instrumento(b, completa)
    m3 = metodo3(b, Xc, Z)
    res += m3
    chk("IV_coef_primera_etapa_pp", m3[0]["primera_etapa_coef_Z"] / 100)
    chk("IV_F_primera_etapa", m3[0]["F_primera_etapa"])
    chk("IV_MC2E", m3[0]["estimacion"]); chk("IV_FC_EMP", m3[1]["estimacion"])

    tabla = pd.DataFrame(res + robust)
    tabla.to_csv(R + "comparacion_metodos.csv", index=False)
    print(tabla[["metodo", "estimando", "estimacion", "ee", "ic95_inf", "ic95_sup", "p_valor", "n"]].round(4).to_string(index=False))

    print("\n=== 6. Evolución por periodo, heterogeneidad y sensibilidad ===", flush=True)
    per = metodo1_interaccion(b, Xc, "_periodo", "periodo")
    for p_ in sorted(b["_periodo"].unique()):
        m = (b["_periodo"] == p_).values
        bp = b[m].reset_index(drop=True)
        Xp = controles(bp)
        Xp = Xp.loc[:, (Xp.std() > 0) | (Xp.columns == "const")]
        per += metodo2(bp, Xp, etiqueta=f" | {p_}")[0]
        # Con un solo año, el instrumento departamento-año queda absorbido por los EF de departamento
        if bp["_anio"].nunique() >= 2:
            per += [r for r in metodo3(bp, Xp, Z[m], f" | {p_}", boot=False) if r["metodo"] == "M3 VI-MC2E"]
        else:
            log(aviso=f"M3 no se estima en {p_}: un solo año, el instrumento no varía dentro del departamento")
    pd.DataFrame(per).to_csv(R + "comparacion_por_periodo.csv", index=False)
    anual = metodo1_interaccion(b, Xc, "_anio", "año")
    pd.DataFrame(anual).to_csv(R + "m1_por_anio.csv", index=False)
    het = []
    dims = [(COL["cuidado"], "cargas_cuidado"), (COL["urbana"], "urbana"), (COL["educ"], "educacion")]
    if COL.get("region") and COL["region"] in b.columns and b[COL["region"]].notna().all():
        b["_region"] = pd.to_numeric(b[COL["region"]]).astype(int).map(REGIONES).fillna("Otra")
        dims.append(("_region", "region"))
    for col, nom in dims:
        het += metodo1_interaccion(b, Xc, col, nom)
    es_dif = lambda r: r["metodo"].endswith("diferencia")
    difs = [r for r in per + anual + het if es_dif(r)]
    per, anual, het = [r for r in per if not es_dif(r)], [r for r in anual if not es_dif(r)], [r for r in het if not es_dif(r)]
    pd.DataFrame(difs).to_csv(R + "m1_diferencias.csv", index=False)
    pd.DataFrame(het).to_csv(R + "m1_heterogeneidad.csv", index=False)
    ost = oster(b, Xc, bm[0], r2); ost.to_csv(R + "oster_sensibilidad.csv", index=False)
    print(pd.DataFrame(per)[["metodo", "estimando", "estimacion", "ee", "p_valor"]].round(4).to_string(index=False))
    print(ost.round(4).to_string(index=False))

    print("\n=== 7. Auditoría, figuras y cifras del artículo ===", flush=True)
    cd = pd.DataFrame(CHECKS); cd.to_csv(R + "auditoria_verificaciones.csv", index=False)
    ev = cd[cd["ok"].notna()]
    AUDITORIA_OK = bool(len(ev) and ev.loc[ev["critica"].astype(bool), "ok"].astype(bool).all())
    print(cd[["verificacion", "obtenido", "esperado", "ok", "critica"]].to_string(index=False))
    print("AUDITORÍA:", "SUPERADA: la base reproduce la corrida nueva" if AUDITORIA_OK else
          "NO SUPERADA en alguna verificación crítica (ver arriba)")
    figs = figuras(per, het, R)
    cif = cifras_articulo(tabla, per, anual, het, ost, apro, bal, desc, rob, R, difs)
    cif["AUDITORIA_OK"] = AUDITORIA_OK
    with open(R + "cifras_articulo.json", "w", encoding="utf-8") as fh:
        json.dump(cif, fh, ensure_ascii=False, indent=1)

    print("\n=== 8. Exportación ===", flush=True)
    def recs(t):
        """Registros JSON válidos: NaN → null y tipos numpy → tipos de Python."""
        def lim(v):
            if isinstance(v, (np.integer,)): return int(v)
            if isinstance(v, (float, np.floating)): return None if not np.isfinite(v) else float(v)
            if isinstance(v, (np.bool_,)): return bool(v)
            return v
        return [{k: lim(v) for k, v in r.items()} for r in pd.DataFrame(t).to_dict("records")]
    obs = {"descriptivos": recs(desc), "rastreador": recs(rast), "grupos": recs(grupos),
           "metodos": recs(pd.DataFrame(res + rob + robust + apro)), "periodos": recs(per), "anual": recs(anual),
           "heterogeneidad": recs(het), "oster": recs(ost), "balance": recs(bal),
           "auditoria": recs(pd.DataFrame(CHECKS)),
           # Coeficientes del logit base (Método 1) para el simulador del observatorio
           "logit": {"cols": ["_d"] + list(Xc.columns), "coef": [float(x) for x in bl],
                     "medias": [float(np.average(b["_d"], weights=b["_wn"]))] +
                               [float(x) for x in np.average(Xc.values, axis=0, weights=b["_wn"])],
                     "educ": sorted(b[COL["educ"]].astype(str).unique().tolist()),
                     "civil": [],
                     "deptos": {str(k): DEPTOS.get(int(k), str(k)) for k in sorted(b["_depto"].astype(int).unique())},
                     "anios": sorted(b["_anio"].astype(int).unique().tolist()),
                     "edad_min": int(b["_edad"].min()), "edad_max": int(min(b["_edad"].max(), 99))}}
    with open(R + "observatorio_datos.json", "w", encoding="utf-8") as fh:
        json.dump(obs, fh, ensure_ascii=False)
    with open(R + "bitacora.json", "w", encoding="utf-8") as fh:
        json.dump(BITACORA, fh, ensure_ascii=False, indent=1, default=str)
    with open(R + "entorno.json", "w") as fh:
        json.dump({"python": sys.version, "numpy": np.__version__, "pandas": pd.__version__,
                   "B_bootstrap": B_BOOT, "recorte_ps": RECORTE_PS, "semilla": SEMILLA,
                   "columnas": COL, "controles_extra": CONTROLES_EXTRA}, fh, indent=1, ensure_ascii=False)
    print(f"LISTO en {time.time()-t_ini:.0f}s. Resultados en {SALIDA}")
