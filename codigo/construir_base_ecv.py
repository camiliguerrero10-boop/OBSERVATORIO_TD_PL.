# =============================================================================
# Construcción de la base analítica desde los microdatos públicos de la ECV-DANE
# 2019–2024 (carpeta pública "ECV 2018-2024" en Google Drive).
#
# Autores: Chicaiza Obando, Guerrero Martínez y Meneses Ortega
# Seminario de Investigación Regional II · Universidad de Nariño
#
# Qué hace:
#   1. Descarga, por identificador de archivo y sin pedir acceso a Drive, solo
#      los cinco módulos que usa el estudio en cada año: Características y
#      composición del hogar, Educación, Fuerza de trabajo, Tecnologías de
#      información y comunicación (TIC) y Datos de la vivienda.
#   2. Lee cada módulo (CSV; si no hay CSV, .dta o .sav), solo con las columnas
#      necesarias, y los une por la llave de persona DIRECTORIO + SECUENCIA_P +
#      ORDEN (la vivienda se une por DIRECTORIO).
#   3. Construye las variables de la corrida nueva (notas de armonización):
#        fep            1 = ocupada o desocupada (P6240, P6250, P6260, P6270,
#                       P6280, P6351)
#        uso_digital    1 = usa internet (P1084 = 1–4) o tiene teléfono
#                       inteligente (P1082S2 = 1; P5504S2 = 1 cuando existe)
#        nivel_educ     P8587: 1–3 primaria o menos; 4 secundaria; 5 media;
#                       6–13 superior (técnica, tecnológica, universitaria,
#                       posgrado). P8587 no se pregunta a quien estudia hoy
#                       (P8586 = 1): esas personas quedan fuera de la muestra
#                       de casos completos, como en la corrida nueva.
#        cargas_cuidado 1 = en el hogar vive otra persona menor de 6 años o de
#                       80 años o más
#        urbana         CLASE = 1 (cabecera)
#        depto          P1_DEPARTAMENTO; fex_c = FEX_C del módulo de personas
#   4. Guarda base_mujeres15.parquet (todas las mujeres de 15+ años) y el flujo
#      muestral. La muestra de estimación (casos completos) la define el script
#      de métodos.
# No usa datos simulados ni imputaciones.
# =============================================================================
import os, re, io, sys, json, time, zipfile, shutil, tempfile
import numpy as np
import pandas as pd

CARPETA_PUBLICA = "https://drive.google.com/drive/folders/1G5t0vk1jsdTkppLvS5LdrqfqK1V0QABR"

# Identificadores de archivo de cada módulo en la carpeta pública (un .zip por módulo y año)
IDS = {
    2019: dict(car="1ZXqKAa9-Jd2I9kfGy9eA9i3kLZSFutMc", edu="1N95NxMRUqewzQe5WV8Gq9YhP-21yFRgM",
               ft="1B3AObxsoE9LmVVm0g1YnVeCx_BeqcSAo", tic="1UQlBPqF09iwtlBMIvFWM1U1Jwa_mDOj8",
               viv="1tboGt0TB0-GTruPvGO0-OFa_fKwfH_rP"),
    2020: dict(car="1GcagMjXg6a9LNj-jmbppoIN1_Ld5QMBg", edu="19rsJLEpDgOjNeukfFVFgAJPKVVxGdaq4",
               ft="1DH-eb6DvkkoggiEueQnPr0stAs6c1AcD", tic="1NEHJhdEF1yE9h476Eu0ZsPwMEfxoCHNd",
               viv="12sUxix1JDf0r15e1-RLIVuhvYyrdcVp2"),
    2021: dict(car="1BcM8w2Gm-8jdASQUHZHdaWtOsbJlyy0D", edu="1kEEhnJWqy20ULJ5wZYD1wpeLU7CDFsVf",
               ft="1IyJ0aFr8FLQ0kdXkKtiUKq62ZB2xe2QE", tic="1Yyyl6TBYg1-qxgniD9g5wq2SpzYElsFa",
               viv="1Z1u3PZFyVR3iqYqvI2uKoOmflelmSXeH"),
    2022: dict(car="1T_qEd1givWhlwr1xzBgAUcUPbjC3eNkl", edu="1SeF41djx1RNMr6HXohDr7pIKlttMZ__2",
               ft="1mUQC6EcZyuxdil2f6zY8v6hVnL-yjmoW", tic="1kqwmb16Ua-qXyGHNcrlEcQRejiv9YmLb",
               viv="17VA8GyyFXSmQt8IiN899HVTwxOviqryX"),
    2023: dict(car="1tudsHiLLrHIbnEgGOyhiKXepKAzxDuuk", edu="1lF7ux_j_bJu-nEHM-sXaGrtvgaR2y7Jp",
               ft="1jwzGwWiuMeWws0bYcaT2qF2_Df7sMBxO", tic="1rvlYfd_ETluz26A9MkEv90DwyxV4CC1O",
               viv="1QuWRi4y6a1ZCohmTbwC_f80e_CToIlU4"),
    2024: dict(car="1Ae0P6n9TdTB5WHPCuJ0HzWztztVZZmYO", edu="1edbbRuuxX55VxMznYwrsglPLk0ckeyom",
               ft="105p9686Z0qOxeOQ1O4ehPSUXx1bvSOF2", tic="1rN7eXa2TUTHnK3j4B9RHn6oW32OCsgkz",
               viv="1vbrmIJLFbUaj9mezRa_jXo5vTqpWE-LD"),
}
NOMBRES = dict(car="Características y composición del hogar", edu="Educación", ft="Fuerza de trabajo",
               tic="Tecnologías de información y comunicación", viv="Datos de la vivienda")

LLAVE = ["DIRECTORIO", "SECUENCIA_P", "ORDEN"]          # persona (verificado: única en cada módulo)
VARS = dict(
    car=["P6020", "P6040", "P6051", "P5502", "FEX_C"],
    edu=["P8586", "P8587", "P1088"],
    ft=["P6240", "P6250", "P6260", "P6270", "P6280", "P6340", "P6351"],
    tic=["P1084", "P1082S2", "P5504S2", "P1083S5", "P1083S6", "P1083S7", "P1083S12"],
    viv=["P1_DEPARTAMENTO", "CLASE", "REGION"],
)
OBLIGATORIAS = dict(car=["P6020", "P6040", "FEX_C"], edu=["P8587"], ft=["P6240"],
                    tic=["P1084"], viv=["P1_DEPARTAMENTO", "CLASE"])


# ----------------------------------------------------------------------------- descarga
def _zip_valido(ruta):
    try:
        return os.path.getsize(ruta) > 1000 and zipfile.is_zipfile(ruta)
    except OSError:
        return False


def descargar(fid, destino, intentos=3):
    """Descarga un archivo público de Drive por su identificador. No pide acceso:
    usa el enlace de descarga directa y, si falla, gdown."""
    if _zip_valido(destino):
        return destino
    import requests
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    ultimo = None
    for k in range(intentos):
        try:
            s = requests.Session()
            url = "https://drive.usercontent.google.com/download"
            par = {"id": fid, "export": "download", "confirm": "t"}
            r = s.get(url, params=par, stream=True, timeout=300)
            if "text/html" in r.headers.get("content-type", ""):
                html = r.text
                campos = dict(re.findall(r'name="([^"]+)"\s+value="([^"]*)"', html))
                accion = re.search(r'action="([^"]+)"', html)
                if not campos:
                    raise RuntimeError("Drive devolvió una página en lugar del archivo "
                                       "(posible límite de descargas del archivo).")
                r = s.get(accion.group(1) if accion else url, params={**par, **campos}, stream=True, timeout=300)
            r.raise_for_status()
            tmp = destino + ".part"
            with open(tmp, "wb") as fh:
                for trozo in r.iter_content(1 << 20):
                    fh.write(trozo)
            os.replace(tmp, destino)
            if _zip_valido(destino):
                return destino
            raise RuntimeError("el archivo descargado no es un .zip válido")
        except Exception as e:                       # reintento y, al final, gdown
            ultimo = e
            time.sleep(3 * (k + 1))
    try:
        import gdown
        gdown.download(id=fid, output=destino, quiet=False)
        if _zip_valido(destino):
            return destino
    except Exception as e:
        ultimo = e
    raise RuntimeError(f"No se pudo descargar {fid}: {ultimo}. Abra {CARPETA_PUBLICA}, "
                       f"agregue un acceso directo a 'Mi unidad' y use FUENTE='drive' en la configuración.")


# ----------------------------------------------------------------------------- lectura remota
class ZipRemoto(io.RawIOBase):
    """Archivo de solo lectura sobre HTTP con peticiones por rangos (Range). Permite abrir el
    .zip de Drive sin descargarlo completo: zipfile lee el índice del final del archivo y luego
    solo los bytes del CSV que se necesita (cada .zip trae además .sav y .dta, que no se bajan)."""
    BLOQUE = 32 << 20

    def __init__(self, sesion, url, params, total):
        self.s, self.url, self.params, self.total, self.pos = sesion, url, params, total, 0
        self.buf, self.buf_ini = b"", 0
        self.bajados = 0

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.total + off
        return self.pos

    def _traer(self, ini, n):
        fin = min(self.total, ini + max(n, self.BLOQUE)) - 1
        for k in range(4):
            try:
                r = self.s.get(self.url, params=self.params, headers={"Range": f"bytes={ini}-{fin}"}, timeout=300)
                if r.status_code == 206:
                    self.buf, self.buf_ini = r.content, ini
                    self.bajados += len(r.content)
                    return
            except Exception:
                pass
            time.sleep(2 * (k + 1))
        raise IOError("falló la lectura por rangos")

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.total - self.pos
        n = min(n, self.total - self.pos)
        if n <= 0:
            return b""
        if not (self.buf_ini <= self.pos and self.pos + n <= self.buf_ini + len(self.buf)):
            self._traer(self.pos, n)
        i = self.pos - self.buf_ini
        out = self.buf[i:i + n]
        self.pos += len(out)
        return out

    def readinto(self, b):
        d = self.read(len(b)); b[:len(d)] = d
        return len(d)


def abrir_remoto(fid):
    """Devuelve un ZipRemoto si Drive acepta peticiones por rangos para el archivo; si no, None."""
    import requests
    s = requests.Session()
    url = "https://drive.usercontent.google.com/download"
    par = {"id": fid, "export": "download", "confirm": "t"}
    try:
        for _ in range(2):
            r = s.get(url, params=par, headers={"Range": "bytes=0-0"}, stream=True, timeout=120)
            if r.status_code == 206 and "/" in r.headers.get("Content-Range", ""):
                total = int(r.headers["Content-Range"].split("/")[-1]); r.close()
                return ZipRemoto(s, url, par, total)
            if "text/html" in r.headers.get("content-type", ""):
                html = r.text
                campos = dict(re.findall(r'name="([^"]+)"\s+value="([^"]*)"', html))
                accion = re.search(r'action="([^"]+)"', html)
                if not campos:
                    return None
                url, par = (accion.group(1) if accion else url), {**par, **campos}
                continue
            r.close()
            return None
    except Exception:
        return None
    return None


# ----------------------------------------------------------------------------- lectura
def _norm(c):
    return str(c).replace("﻿", "").replace("ï»¿", "").strip().upper()


def _a_numero(s):
    if not pd.api.types.is_numeric_dtype(s):
        s = s.astype(str).str.strip().str.replace(",", ".", regex=False).replace({"": None, "nan": None})
    return pd.to_numeric(s, errors="coerce")


def leer_modulo(ruta_zip, columnas):
    """Lee del .zip solo las columnas pedidas que existan. Prioridad: CSV, DTA, SAV."""
    quiero = set(columnas)
    with zipfile.ZipFile(ruta_zip) as z:
        miembros = [m for m in z.namelist() if not m.endswith("/") and "__MACOSX" not in m]
        por_ext = {e: [m for m in miembros if m.lower().endswith(e)] for e in (".csv", ".txt", ".dta", ".sav")}
        if por_ext[".csv"] or por_ext[".txt"]:
            m = (por_ext[".csv"] or por_ext[".txt"])[0]
            crudo = z.read(m)
            cab = crudo[:4000].decode("latin-1").splitlines()[0]
            sep = max([";", ",", "\t", "|"], key=cab.count)
            for enc in ("utf-8-sig", "latin-1"):
                try:
                    d = pd.read_csv(io.BytesIO(crudo), sep=sep, dtype=str, encoding=enc,
                                    usecols=lambda c: _norm(c) in quiero, low_memory=False)
                    break
                except UnicodeDecodeError:
                    continue
            del crudo
            fuente = m
        else:
            m = (por_ext[".dta"] or por_ext[".sav"] or [None])[0]
            if m is None:
                raise RuntimeError(f"{ruta_zip}: no hay CSV, DTA ni SAV dentro del .zip")
            tmpd = tempfile.mkdtemp()
            ruta = z.extract(m, tmpd)
            if m.lower().endswith(".dta"):
                with pd.read_stata(ruta, iterator=True, convert_categoricals=False) as rd:
                    disp = [c for c in rd.variable_labels() if _norm(c) in quiero]
                d = pd.read_stata(ruta, columns=disp, convert_categoricals=False)
            else:
                try:
                    import pyreadstat
                except ImportError:
                    import subprocess
                    subprocess.run([sys.executable, "-m", "pip", "-q", "install", "pyreadstat"], check=True)
                    import pyreadstat
                _, meta = pyreadstat.read_sav(ruta, metadataonly=True)
                disp = [c for c in meta.column_names if _norm(c) in quiero]
                d, _ = pyreadstat.read_sav(ruta, usecols=disp, apply_value_formats=False)
            shutil.rmtree(tmpd, ignore_errors=True)
            fuente = m
    d.columns = [_norm(c) for c in d.columns]
    d = d.loc[:, ~d.columns.duplicated()]
    for c in d.columns:
        d[c] = _a_numero(d[c])
    for c in columnas:                     # columnas inexistentes ese año → vacías
        if c not in d.columns:
            d[c] = np.nan
    return d[columnas], fuente


# ----------------------------------------------------------------------------- construcción
def _edu4(p):
    return pd.Series(np.select([p.between(1, 3), p == 4, p == 5, p.between(6, 13)],
                               ["1 Primaria o menos", "2 Secundaria", "3 Media", "4 Superior"], default=""),
                     index=p.index).replace("", np.nan).where(p.notna())


def _edu4_asiste(p):
    """Robustez para quien estudia hoy (P1088 = nivel al que asiste): se asigna el
    último nivel completo. 1–3 preescolar/primaria/secundaria → primaria o menos;
    4 media → secundaria; 5–8 superior → media."""
    return pd.Series(np.select([p.between(1, 3), p == 4, p.between(5, 8)],
                               ["1 Primaria o menos", "2 Secundaria", "3 Media"], default=""),
                     index=p.index).replace("", np.nan).where(p.notna())


def construir_anio(anio, rutas, log=print):
    mods, info = {}, {}
    from concurrent.futures import ThreadPoolExecutor

    def leer(k):
        cols = (["DIRECTORIO"] if k == "viv" else LLAVE) + VARS[k]
        return k, leer_modulo(rutas[k], cols)
    with ThreadPoolExecutor(5) as ex:                       # los cinco módulos del año en paralelo
        leidos = dict(ex.map(leer, ("car", "edu", "ft", "tic", "viv")))
    for k in ("car", "edu", "ft", "tic", "viv"):
        d, fuente = leidos[k]
        faltan = [c for c in OBLIGATORIAS[k] if d[c].isna().all()]
        if faltan:
            raise RuntimeError(f"{anio} · {NOMBRES[k]}: faltan columnas obligatorias {faltan} en {fuente}")
        clave = ["DIRECTORIO"] if k == "viv" else LLAVE
        dup = int(d.duplicated(clave).sum())
        if dup:
            d = d.drop_duplicates(clave)
        ausentes = [c for c in VARS[k] if d[c].isna().all()]
        info[k] = dict(archivo=fuente, filas=len(d), duplicados_eliminados=dup, variables_ausentes=ausentes)
        mods[k] = d
    car = mods["car"]
    # Composición del hogar (todas las personas del módulo de personas)
    tmp = car[["DIRECTORIO", "SECUENCIA_P"]].assign(n_menores6=(car["P6040"] < 6).astype(int),
                                                    n_menores5=(car["P6040"] < 5).astype(int),
                                                    n_80mas=(car["P6040"] >= 80).astype(int), n_personas=1)
    hog = tmp.groupby(["DIRECTORIO", "SECUENCIA_P"], as_index=False)[["n_menores6", "n_menores5", "n_80mas", "n_personas"]].sum()
    p = car.merge(hog, on=["DIRECTORIO", "SECUENCIA_P"], how="left")
    personas, mujeres = len(p), int((p["P6020"] == 2).sum())
    p = p[(p["P6020"] == 2) & (p["P6040"] >= 15)].copy()
    n_m15 = len(p)
    for k in ("edu", "ft", "tic"):
        m = mods[k].copy()
        m[f"_en_{k}"] = 1
        p = p.merge(m, on=LLAVE, how="left")
        info[k]["emparejamiento_mujeres15"] = round(float(p[f"_en_{k}"].notna().mean()), 4)
    p = p.merge(mods["viv"], on="DIRECTORIO", how="left")
    info["viv"]["emparejamiento_mujeres15"] = round(float(p["P1_DEPARTAMENTO"].notna().mean()), 4)

    b = pd.DataFrame({"anio": anio, "directorio": p["DIRECTORIO"].astype("int64"),
                      "secuencia_p": p["SECUENCIA_P"], "orden": p["ORDEN"]})
    b["hogar_id"] = b["directorio"].astype(str) + "_" + b["secuencia_p"].astype(int).astype(str)
    b["edad"] = p["P6040"].values
    b["edad_c"] = b["edad"] - 40
    b["edad_c2"] = b["edad_c"] ** 2 / 100
    b["fex_c"] = p["FEX_C"].values
    b["depto"] = p["P1_DEPARTAMENTO"].values
    b["region"] = p["REGION"].values
    b["urbana"] = np.where(p["CLASE"].isna(), np.nan, (p["CLASE"] == 1).astype(float))
    b["parentesco"] = p["P6051"].values
    b["estado_civil"] = pd.Series(np.select([p["P5502"].isin([1, 2, 6]), p["P5502"] == 5, p["P5502"].isin([3, 4])],
                                            ["En pareja", "Soltera", "Separada o viuda"], default="")).replace("", np.nan).where(
        p["P5502"].notna().values).values
    # Educación
    b["nivel_educ"] = _edu4(p["P8587"]).values
    b["estudia_actualmente"] = (p["P8586"] == 1).astype(float).where(p["P8586"].notna()).values
    b["nivel_educ_ampliado"] = b["nivel_educ"].where(b["nivel_educ"].notna(), _edu4_asiste(p["P1088"]).values)
    # Fuerza de trabajo
    ocup = (p["P6240"] == 1) | (p["P6250"] == 1) | (p["P6260"] == 1) | (p["P6270"] == 1)
    busca = (p["P6240"] == 2) | (p["P6280"] == 1)
    desoc = ~ocup & busca & (p["P6351"] == 1)
    b["ocupada"] = ocup.astype(float).values
    b["fep"] = (ocup | desoc).astype(float).where(p["_en_ft"].notna()).values
    b["fep_sin_disponibilidad"] = (ocup | busca).astype(float).where(p["_en_ft"].notna()).values
    b["fep_amplia"] = (ocup | desoc | (~ocup & (p["P6340"] == 1) & (p["P6351"] == 1))).astype(float) \
        .where(p["_en_ft"].notna()).values
    # Tecnologías digitales
    internet = p["P1084"].between(1, 4).astype(float).where(p["P1084"].notna())
    smart = ((p["P1082S2"] == 1) | (p["P5504S2"] == 1)).astype(float).where(
        p["P1082S2"].notna() | p["P5504S2"].notna())
    b["internet"] = internet.values
    b["smartphone"] = smart.values
    b["uso_digital"] = np.where(internet.isna() & smart.isna(), np.nan,
                                ((internet == 1) | (smart == 1)).astype(float))
    propio = (p["P1082S2"] == 1)
    b["uso_digital_propio"] = np.where(internet.isna() & p["P1082S2"].isna(), np.nan,
                                       ((internet == 1) | propio).astype(float))
    fines = (p[["P1083S5", "P1083S6", "P1083S7"]] == 1).any(axis=1)
    b["uso_con_fines"] = np.where(internet.isna(), np.nan, ((internet == 1) & fines).astype(float))
    b["uso_sin_fines"] = np.where(internet.isna(), np.nan, ((internet == 1) & ~fines).astype(float))
    b["empleo_en_linea"] = np.where(p["P1083S12"].isna(), np.nan, (p["P1083S12"] == 1).astype(float))
    # Cargas de cuidado (otra persona del hogar; la propia mujer tiene 15+ años)
    propia80 = (p["P6040"] >= 80).astype(int)
    b["cargas_cuidado"] = (((p["n_menores6"] + p["n_80mas"] - propia80) > 0).astype(float)).values
    b["cargas_menores6"] = (p["n_menores6"] > 0).astype(float).values
    b["cargas_menores5"] = (p["n_menores5"] > 0).astype(float).values
    b["cargas_incl_propia"] = ((p["n_menores6"] + p["n_80mas"]) > 0).astype(float).values
    b["n_personas_hogar"] = p["n_personas"].values
    flujo = dict(anio=anio, personas=personas, mujeres=mujeres, mujeres_15mas=n_m15)
    log(f"  {anio}: personas {personas:,} · mujeres {mujeres:,} · mujeres 15+ {n_m15:,} · "
        + " · ".join(f"{k} {v.get('emparejamiento_mujeres15', 1):.3f}" for k, v in info.items() if k != "car"))
    return b, flujo, info


def construir_base(anios, carpeta_zip, fuente="publica", carpeta_drive=None, log=print):
    """fuente='publica': descarga por identificador (sin acceso a Drive).
    fuente='drive': lee los .zip desde una carpeta montada (acceso directo en Mi unidad)."""
    partes, flujos, infos = [], [], {}
    for a in anios:
        rutas = {}
        for k, fid in IDS[a].items():
            destino = os.path.join(carpeta_zip, str(a), f"{k}.zip")
            if fuente == "drive" and carpeta_drive:
                cand = _buscar_en_drive(carpeta_drive, a, k)
                if cand:
                    rutas[k] = cand
                    continue
            if os.path.exists(destino) and _zip_valido(destino):
                rutas[k] = destino
                continue
            remoto = abrir_remoto(fid) if os.environ.get("ECV_DESCARGA_COMPLETA") != "1" else None
            if remoto is not None:
                rutas[k] = remoto                      # se leerá solo el CSV del .zip
                continue
            t0 = time.time()
            rutas[k] = descargar(fid, destino)
            log(f"  descargado completo {a} · {NOMBRES[k]} ({os.path.getsize(rutas[k]) / 1e6:.0f} MB, {time.time() - t0:.0f} s)")
        t0 = time.time()
        b, f, i = construir_anio(a, rutas, log)
        mb = sum(r.bajados for r in rutas.values() if isinstance(r, ZipRemoto)) / 1e6
        log(f"  {a} listo en {time.time() - t0:.0f} s" + (f" (lectura por rangos: {mb:.0f} MB)" if mb else ""))
        partes.append(b); flujos.append(f); infos[a] = i
    base = pd.concat(partes, ignore_index=True)
    return base, pd.DataFrame(flujos), infos


def _buscar_en_drive(raiz, anio, k):
    claves = dict(car="caracter", edu="educa", ft="fuerza", tic="tecnolog", viv="vivienda")
    for d, _, fs in os.walk(raiz):
        if str(anio) not in d:
            continue
        for f in fs:
            n = f.lower()
            if n.endswith(".zip") and claves[k] in n.replace("í", "i").replace("ó", "o"):
                return os.path.join(d, f)
    return None


# ----------------------------------------------------------------------------- definiciones
# Cifras de la corrida nueva del equipo (resultados.zip: tablas A2 y 1) para elegir, entre
# las definiciones documentadas, la que reproduce esa corrida. No se ajusta ningún valor:
# solo se elige entre definiciones ya escritas en las notas de armonización.
REF_CORRIDA = {
    "uso_por_anio": {2019: 62.33, 2020: 67.47, 2021: 70.82, 2022: 71.98, 2023: 77.30, 2024: 79.96},
    "tgp_por_anio": {2019: 50.88, 2020: 45.97, 2021: 48.31, 2022: 49.43, 2023: 49.97, 2024: 51.76},
    "pct_cargas": 25.352,
}
CANDIDATAS = {
    "uso_digital": {"internet_o_smartphone": "uso_digital", "internet": "internet",
                    "internet_o_smartphone_propio": "uso_digital_propio"},
    "fep": {"ocupada_o_desocupada": "fep", "incluye_desempleo_oculto": "fep_amplia",
            "ocupada_o_busca": "fep_sin_disponibilidad"},
    "cargas_cuidado": {"otra_persona_menor6_o_80mas": "cargas_cuidado", "menores6": "cargas_menores6",
                       "menores5": "cargas_menores5",
                       "menor6_u_80mas_incluida_ella": "cargas_incl_propia"},
}
DESCRIPCION = {
    "internet_o_smartphone": ("internet (P1084 = 1–4) o un teléfono celular inteligente (P1082S2 o P5504S2 = 1)",
                              "internet (P1084 = 1–4) or a smartphone (P1082S2 or P5504S2 = 1)"),
    "internet": ("internet en cualquier lugar y dispositivo (P1084 = 1–4)",
                 "the internet anywhere and on any device (P1084 = 1–4)"),
    "otra_persona_menor6_o_80mas": ("la presencia en el hogar de otra persona menor de 6 años o de 80 años o más",
                                    "the presence in the household of another person under 6 or aged 80 or over"),
    "menores6": ("la presencia en el hogar de niños de 0 a 5 años", "the presence of children aged 0 to 5 in the household"),
    "menor6_u_80mas_incluida_ella": ("la presencia en el hogar de una persona menor de 6 años o de 80 años o más",
                                     "the presence in the household of a person under 6 or aged 80 or over"),
}


def _media_w(x, w):
    x, w = np.asarray(x, float), np.asarray(w, float)
    m = np.isfinite(x) & np.isfinite(w)
    return float(np.average(x[m], weights=w[m])) if m.any() else np.nan


def elegir_definiciones(base, log=print):
    """Calcula, en la muestra de casos completos, las cifras de cada definición
    candidata y elige la que reproduce la corrida nueva (diferencia ≤ 0,05 p.p.)."""
    m = base["nivel_educ"].notna() & base["depto"].notna() & base["urbana"].notna() & (base["fex_c"] > 0)
    s = base[m]
    elegidas, informe = {}, []
    for var, cands in CANDIDATAS.items():
        mejor, err_min = None, np.inf
        for nombre, col in cands.items():
            if var == "cargas_cuidado":
                err = abs(100 * _media_w(s[col], s["fex_c"]) - REF_CORRIDA["pct_cargas"])
            else:
                ref = REF_CORRIDA["uso_por_anio" if var == "uso_digital" else "tgp_por_anio"]
                err = max(abs(100 * _media_w(g[col], g["fex_c"]) - v)
                          for a, v in ref.items() for g in [s[s["anio"] == a]] if len(g))
            informe.append(dict(variable=var, definicion=nombre, columna=col, max_dif_pp=round(err, 3)))
            if err < err_min:
                mejor, err_min = nombre, err
        elegidas[var] = dict(definicion=mejor, columna=cands[mejor], max_dif_pp=round(err_min, 3),
                             reproduce=bool(err_min <= 0.051))
        log(f"  {var}: {mejor} (máx. diferencia con la corrida nueva: {err_min:.3f} p.p.)")
    for var, e in elegidas.items():
        if e["columna"] != var:
            base[var] = base[e["columna"]]
    # Si uso_digital es solo internet, las robustez por medida usan las columnas originales
    return base, elegidas, pd.DataFrame(informe)
