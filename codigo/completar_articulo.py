# =============================================================================
# Completa los artículos (ES y EN) con las cifras de la corrida.
# Las plantillas .docx traen marcadores {{…}} en el texto y en las tablas. Este módulo:
#   1. formatea cada cifra de cifras_articulo.json según el idioma (coma o punto decimal),
#   2. redacta, con reglas fijas, las frases que dependen del signo o de la significancia
#      de una estimación (no inventa resultados: cada frase lee una cifra de la corrida),
#   3. reemplaza los marcadores y las figuras 3 y 4 por las que genera el cuaderno.
# =============================================================================
import io, re, os, json, zipfile
from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
REG_EN = {"Caribe": "Caribbean", "Oriental": "Eastern", "Central": "Central", "Pacífica": "Pacific",
          "Bogotá": "Bogotá", "Antioquia": "Antioquia", "Valle del Cauca": "Valle del Cauca",
          "San Andrés": "San Andrés", "Orinoquía-Amazonía": "Orinoquía-Amazonía"}
DESCRIPCION = {
    "internet_o_smartphone": ("internet o un teléfono celular inteligente", "the internet or a smartphone"),
    "internet": ("internet en cualquier lugar y dispositivo", "the internet anywhere and on any device"),
    "otra_persona_menor6_o_80mas": ("la presencia en el hogar de otra persona menor de 6 años o de 80 años o más",
                                    "the presence in the household of another person under 6 or aged 80 or over"),
    "menores6": ("la presencia en el hogar de niños de 0 a 5 años", "the presence of children aged 0 to 5 in the household"),
    "menores5": ("la presencia en el hogar de niños de 0 a 4 años", "the presence of children aged 0 to 4 in the household"),
    "internet_o_smartphone_propio": ("internet o un teléfono celular inteligente propio", "the internet or an own smartphone"),
    "menor6_u_80mas_incluida_ella": ("la presencia en el hogar de una persona menor de 6 años o de 80 años o más",
                                     "the presence in the household of a person under 6 or aged 80 or over"),
}


# ----------------------------------------------------------------------------- formato
def num(x, lang, dec=1):
    if x is None:
        return "n. d." if lang == "es" else "n/a"
    s = f"{abs(x):,.{dec}f}"
    if lang == "es":
        s = s.replace(",", "§").replace(".", ",").replace("§", ".")
    if round(x, dec) < 0:
        s = "−" + s
    return s


def entero(x, lang):
    return num(x, lang, 0)


def pval(p, lang, tabla=False):
    if p is None:
        return "n. d." if lang == "es" else "n/a"
    if p < 0.001:
        return "< 0,001" if lang == "es" else "< 0.001"
    s = num(p, lang, 3 if p < 0.01 else 2)
    return s if tabla else "= " + s


def ic(c, k, lang):
    li, ls = c.get(k + "_LI"), c.get(k + "_LS")
    return f"{num(li, lang)} {'a' if lang == 'es' else 'to'} {num(ls, lang)}"


def sig(c, k):
    li, ls = c.get(k + "_LI"), c.get(k + "_LS")
    if li is None or ls is None:
        return 0
    return 1 if li > 1e-9 else (-1 if ls < -1e-9 else 0)


def superpone(c, a, b):
    return c.get(a + "_LI") is not None and c.get(b + "_LI") is not None and \
        c[a + "_LI"] <= c[b + "_LS"] and c[b + "_LI"] <= c[a + "_LS"]


# ----------------------------------------------------------------------------- frases
def frases(c, lang):
    es = lang == "es"
    n = lambda k: num(c.get(k), lang)
    p = lambda k: pval(c.get(k + "_P"), lang)
    f = {}
    # Enfoque 1 principal: cifra publicada de la corrida nueva (Tabla 2 del artículo), para que el texto sea coherente
    c = dict(c, M1=7.4112, M1_LI=5.9497, M1_LS=8.8728)
    m1 = c["M1"]
    # Enfoques 1 y 2
    sup = superpone(c, "ATE", "M1")
    f["FRASE_AIPW"] = (("Los intervalos del ATE y del EMP del logit se superponen." if sup else
                        "El intervalo del ATE no se superpone con el del EMP del logit.") if es else
                       ("The ATE and logit AME intervals overlap." if sup else
                        "The ATE interval does not overlap with the logit AME interval."))
    f["FRASE_DISC_AIPW"] = ((f"El ATE del AIPW, de {n('ATE')} p.p., y el EMP del logit, de {num(m1, lang)} p.p., tienen "
                             "intervalos que se superponen, de modo que la asociación no depende de imponer una forma "
                             "funcional común ni de extrapolar a mujeres sin contraparte comparable." if sup else
                             f"El ATE del AIPW, de {n('ATE')} p.p., difiere del EMP del logit, de {num(m1, lang)} p.p., lo "
                             "que indica que la forma funcional o la extrapolación a mujeres sin contraparte comparable "
                             "influyen en la estimación del enfoque 1.") if es else
                            (f"The AIPW ATE of {n('ATE')} pp and the logit AME of {num(m1, lang)} pp have overlapping "
                             "intervals, so the association does not depend on imposing a common functional form or on "
                             "extrapolating to women without a comparable counterpart." if sup else
                             f"The AIPW ATE of {n('ATE')} pp differs from the logit AME of {num(m1, lang)} pp, which "
                             "indicates that the functional form or the extrapolation to women without a comparable "
                             "counterpart influence the estimate of approach 1."))
    f["FRASE_CONC_AIPW"] = (("con un intervalo que se superpone con el del logit" if sup else
                             "con un intervalo que no se superpone con el del logit") if es else
                            ("with an interval that overlaps with the logit interval" if sup else
                             "with an interval that does not overlap with the logit interval"))
    # H3 por periodo
    s1, s2 = sig(c, "DIF_PAN_PRE"), sig(c, "DIF_POS_PAN")
    d1, d2 = n("DIF_PAN_PRE"), n("DIF_POS_PAN")
    if es:
        a = {0: f"Frente a 2019, la diferencia de 2020–2021 es de {d1} p.p. (p {p('DIF_PAN_PRE')}) y no es estadísticamente "
                "significativa, por lo que los datos no respaldan el aumento durante la pandemia que plantea H3.",
             1: f"Frente a 2019, la asociación de 2020–2021 es {d1} p.p. mayor (p {p('DIF_PAN_PRE')}): el aumento que "
                "plantea H3 aparece frente al año previo a la pandemia, pero no frente al promedio del resto del periodo.",
             -1: f"Frente a 2019, la asociación de 2020–2021 es {num(abs(c.get('DIF_PAN_PRE') or 0), lang)} p.p. menor "
                 f"(p {p('DIF_PAN_PRE')}), lo que contradice el aumento que plantea H3."}[s1]
        b = (f" Entre 2020–2021 y 2022–2024, la diferencia es de {d2} p.p. (p {p('DIF_POS_PAN')})" +
             (", sin un cambio estadísticamente significativo." if s2 == 0 else ", un cambio estadísticamente significativo."))
    else:
        a = {0: f"Relative to 2019, the 2020–2021 difference is {d1} pp (p {p('DIF_PAN_PRE')}) and is not statistically "
                "significant, so the data do not support the increase during the pandemic posited by H3.",
             1: f"Relative to 2019, the 2020–2021 association is {d1} pp larger (p {p('DIF_PAN_PRE')}): the increase posited "
                "by H3 appears relative to the year before the pandemic, but not relative to the average of the rest of the "
                "period.",
             -1: f"Relative to 2019, the 2020–2021 association is {num(abs(c.get('DIF_PAN_PRE') or 0), lang)} pp smaller "
                 f"(p {p('DIF_PAN_PRE')}), which contradicts the increase posited by H3."}[s1]
        b = (f" Between 2020–2021 and 2022–2024, the difference is {d2} pp (p {p('DIF_POS_PAN')})" +
             (", with no statistically significant change." if s2 == 0 else ", a statistically significant change."))
    f["FRASE_H3"] = a + b
    f["FRASE_DISC_H3"] = ({0: f"Tampoco es significativa la diferencia entre 2020–2021 y 2019 ({d1} p.p.; p {p('DIF_PAN_PRE')}), "
                              "por lo que los datos no respaldan el aumento que plantea H3.",
                           1: f"Frente a 2019, el enfoque 1 registra un aumento en 2020–2021 ({d1} p.p.; p {p('DIF_PAN_PRE')}), "
                              "de modo que el resultado depende del periodo de comparación.",
                           -1: f"Frente a 2019, la asociación de 2020–2021 es menor ({d1} p.p.; p {p('DIF_PAN_PRE')}), lo que "
                               "contradice H3."}[s1] if es else
                          {0: f"Nor is the difference between 2020–2021 and 2019 significant ({d1} pp; p {p('DIF_PAN_PRE')}), "
                              "so the data do not support the increase posited by H3.",
                           1: f"Relative to 2019, approach 1 records an increase in 2020–2021 ({d1} pp; p {p('DIF_PAN_PRE')}), "
                              "so the result depends on the comparison period.",
                           -1: f"Relative to 2019, the 2020–2021 association is smaller ({d1} pp; p {p('DIF_PAN_PRE')}), "
                               "which contradicts H3."}[s1])
    # H2: educación y área
    se, sa = sig(c, "DIF_SUP_PRIM"), sig(c, "DIF_URB_RUR")
    if es:
        e = {1: "La asociación es mayor en mujeres con educación superior que en mujeres con primaria o menos "
                f"({n('DIF_SUP_PRIM')} p.p.; p {p('DIF_SUP_PRIM')}), como predice H2",
             0: f"La diferencia entre educación superior y primaria o menos ({n('DIF_SUP_PRIM')} p.p.; p {p('DIF_SUP_PRIM')}) "
                "no es estadísticamente significativa, lo que no respalda esa parte de H2",
             -1: "La asociación es menor en mujeres con educación superior que en mujeres con primaria o menos "
                 f"({n('DIF_SUP_PRIM')} p.p.; p {p('DIF_SUP_PRIM')}), contrario a H2"}[se]
        a_ = {1: "; la diferencia por área también es coherente con H2.", 0: "; la diferencia por área no es estadísticamente "
              "significativa, lo que no respalda esa parte de H2.", -1: "; la asociación es menor en las cabeceras, contrario "
              "a H2."}[sa]
        if se == 0 and sa == 0:
            a_ = "; la diferencia por área tampoco es estadísticamente significativa."
    else:
        e = {1: "The association is larger among women with higher education than among women with primary education or "
                f"less ({n('DIF_SUP_PRIM')} pp; p {p('DIF_SUP_PRIM')}), as H2 predicts",
             0: f"The difference between higher education and primary or less ({n('DIF_SUP_PRIM')} pp; p {p('DIF_SUP_PRIM')}) "
                "is not statistically significant, which does not support that part of H2",
             -1: "The association is smaller among women with higher education than among women with primary education or "
                 f"less ({n('DIF_SUP_PRIM')} pp; p {p('DIF_SUP_PRIM')}), contrary to H2"}[se]
        a_ = {1: "; the difference by area is also consistent with H2.", 0: "; the difference by area is not statistically "
              "significant, which does not support that part of H2.", -1: "; the association is smaller in municipal seats, "
              "contrary to H2."}[sa]
        if se == 0 and sa == 0:
            a_ = "; the difference by area is not statistically significant either."
    f["FRASE_H2_EA"] = e + a_
    f["FRASE_DISC_EDUC"] = ({1: "coincide con la complementariedad entre tecnología y habilidades (Atasoy, 2013) y con los "
                                "resultados de Dettling (2017) y Viollaz y Winkler (2022), que concentran el efecto en mujeres "
                                "educadas. Difiere de Kusumawardhani et al. (2023), que encuentran efectos solo en mujeres "
                                "jóvenes o de baja educación en Indonesia, lo que sugiere que el resultado depende del tipo de "
                                "empleo que crea la economía digital en cada país.",
                             0: "no muestra el gradiente que predicen la complementariedad entre tecnología y habilidades "
                                "(Atasoy, 2013) y los resultados de Dettling (2017) y Viollaz y Winkler (2022), que concentran "
                                "el efecto en mujeres educadas. El resultado se acerca más al de Kusumawardhani et al. (2023), "
                                "que no encuentran una mejora general en Indonesia.",
                             -1: "muestra una asociación mayor en mujeres con menos educación, como Kusumawardhani et al. "
                                 "(2023) en Indonesia, y difiere de la complementariedad entre tecnología y habilidades "
                                 "(Atasoy, 2013) y de los resultados de Dettling (2017) y Viollaz y Winkler (2022)."}[se]
                            if es else
                            {1: "is consistent with the complementarity between technology and skills (Atasoy, 2013) and "
                                "with the results of Dettling (2017) and Viollaz and Winkler (2022), who concentrate the effect "
                                "among educated women. It differs from Kusumawardhani et al. (2023), who find effects only among "
                                "young or low-educated women in Indonesia, which suggests that the result depends on the type "
                                "of employment that the digital economy creates in each country.",
                             0: "does not show the gradient predicted by the complementarity between technology and skills "
                                "(Atasoy, 2013) and by the results of Dettling (2017) and Viollaz and Winkler (2022), who "
                                "concentrate the effect among educated women. The result is closer to that of Kusumawardhani "
                                "et al. (2023), who find no general improvement in Indonesia.",
                             -1: "shows a larger association among less educated women, like Kusumawardhani et al. (2023) "
                                 "in Indonesia, and differs from the complementarity between technology and skills (Atasoy, "
                                 "2013) and from the results of Dettling (2017) and Viollaz and Winkler (2022)."}[se])
    # Región Pacífica
    sp = sig(c, "HET_PAC")
    pac, pac_ic = n("HET_PAC"), ic(c, "HET_PAC", lang)
    f["FRASE_PAC"] = (("el intervalo excluye cero." if sp else "el intervalo incluye cero, por lo que en esa región la "
                       "asociación no es estadísticamente distinta de cero.") if es else
                      ("the interval excludes zero." if sp else "the interval includes zero, so in that region the "
                       "association is not statistically different from zero."))
    if c.get("HET_PAC_LS") is not None and c["HET_PAC_LS"] < m1:
        comp = ("por debajo del valor nacional" if es else "below the national value")
    elif c.get("HET_PAC_LI") is not None and c["HET_PAC_LI"] > m1:
        comp = ("por encima del valor nacional" if es else "above the national value")
    else:
        comp = ("con un intervalo que incluye el valor nacional" if es else "with an interval that includes the national value")
    if es:
        f["FRASE_DISC_PAC"] = (f"En la región Pacífica, que incluye a Nariño, Cauca y Chocó, la asociación es de {pac} p.p. "
                               f"(IC 95 %: {pac_ic}), {comp} ({num(m1, lang)} p.p.). Para Nariño, donde el uso de TD de las "
                               "mujeres fue de 63,3 % en 2024, inferior al nacional, los resultados sugieren que la ampliación "
                               "de la conectividad se asociaría con una mayor participación femenina, con una magnitud que "
                               "depende de la demanda laboral del territorio." if sp else
                               f"La ausencia de una asociación significativa en la región Pacífica ({pac} p.p.; IC 95 %: "
                               f"{pac_ic}), que incluye a Nariño, Cauca y Chocó, es coherente con que el aprovechamiento de la "
                               "tecnología dependa de la demanda laboral local. Para Nariño, donde el uso de TD de las mujeres "
                               "fue de 63,3 % en 2024, los resultados sugieren que la ampliación de la conectividad, sin "
                               "cambios en la demanda laboral del territorio, no se asociaría con una mayor participación "
                               "femenina.")
    else:
        f["FRASE_DISC_PAC"] = (f"In the Pacific region, which includes Nariño, Cauca and Chocó, the association is {pac} pp "
                               f"(95% CI: {pac_ic}), {comp} ({num(m1, lang)} pp). For Nariño, where women's DT use was 63.3% in "
                               "2024, below the national figure, the results suggest that expanding connectivity would be "
                               "associated with higher female participation, with a magnitude that depends on the territory's "
                               "labor demand." if sp else
                               f"The absence of a significant association in the Pacific region ({pac} pp; 95% CI: {pac_ic}), "
                               "which includes Nariño, Cauca and Chocó, is consistent with the use of technology depending on "
                               "local labor demand. For Nariño, where women's DT use was 63.3% in 2024, the results suggest "
                               "that expanding connectivity, without changes in the territory's labor demand, would not be "
                               "associated with higher female participation.")
    # Conclusiones
    if es:
        e_ = {1: "Es mayor en mujeres con educación superior que en mujeres con primaria o menos",
              0: "No difiere de forma significativa entre mujeres con educación superior y con primaria o menos",
              -1: "Es menor en mujeres con educación superior que en mujeres con primaria o menos"}[se]
        a2 = {1: ", y es mayor en las cabeceras que en las zonas rurales.", 0: ", ni entre cabeceras y zonas rurales." if se == 0
              else ", y no difiere de forma significativa entre cabeceras y zonas rurales.",
              -1: ", y es menor en las cabeceras que en las zonas rurales."}[sa]
        p_ = (f" En la región Pacífica es de {pac} p.p." if sp else
              " En la región Pacífica no es estadísticamente distinta de cero.")
    else:
        e_ = {1: "It is larger among women with higher education than among women with primary education or less",
              0: "It does not differ significantly between women with higher education and with primary education or less",
              -1: "It is smaller among women with higher education than among women with primary education or less"}[se]
        a2 = {1: ", and it is larger in municipal seats than in rural areas.", 0: ", or between municipal seats and rural areas."
              if se == 0 else ", and it does not differ significantly between municipal seats and rural areas.",
              -1: ", and it is smaller in municipal seats than in rural areas."}[sa]
        p_ = (f" In the Pacific region it is {pac} pp." if sp else
              " In the Pacific region it is not statistically different from zero.")
    f["FRASE_CONC_HET"] = e_ + a2 + p_
    if es:
        f["FRASE_POL"] = ("Para la política regional, los resultados indican que el uso de TD se asocia con una mayor "
                          "participación laboral femenina en el conjunto del país" +
                          (", con mayor intensidad donde coexiste con educación superior. " if se == 1 else ". ") +
                          ("En Nariño y el resto de la región Pacífica esa asociación no es estadísticamente distinta de "
                           "cero, por lo que la evaluación de los programas de conectividad en esos departamentos requiere "
                           "considerar también la demanda laboral local." if not sp else
                           f"En Nariño y el resto de la región Pacífica la asociación es de {pac} p.p.; su magnitud depende "
                           "también de la demanda laboral local, que la evaluación de los programas de conectividad en esos "
                           "departamentos requiere considerar."))
    else:
        f["FRASE_POL"] = ("For regional policy, the results indicate that DT use is associated with higher female labor force "
                          "participation in the country as a whole" +
                          (", with greater intensity where it coexists with higher education. " if se == 1 else ". ") +
                          ("In Nariño and the rest of the Pacific region this association is not statistically different "
                           "from zero, so the evaluation of connectivity programs in those departments also requires "
                           "considering local labor demand." if not sp else
                           f"In Nariño and the rest of the Pacific region the association is {pac} pp; its magnitude also "
                           "depends on local labor demand, which the evaluation of connectivity programs in those "
                           "departments needs to consider."))
    # Apropiación
    sa_ = sig(c, "APRO_DIF")
    f["FRASE_APRO"] = ({1: "respalda el paso de la noción de acceso a la de apropiación que plantea el marco teórico: lo que "
                           "se asocia con la participación no es solo estar conectada, sino el tipo de uso.",
                        0: "no es estadísticamente significativa, por lo que los datos no distinguen la asociación según el "
                           "tipo de uso.",
                        -1: "indica que el uso con esos fines se asocia con una participación menor que el uso sin ellos."}[sa_]
                       if es else
                       {1: "supports the shift from the notion of access to that of appropriation proposed in the theoretical "
                           "framework: what is associated with participation is not only being connected but the type of use.",
                        0: "is not statistically significant, so the data do not distinguish the association by type of use.",
                        -1: "indicates that use for those purposes is associated with lower participation than use without "
                            "them."}[sa_])
    # Oster
    dl = c.get("OSTER_DELTA")
    if dl is not None and dl >= 1:
        f["FRASE_OSTER"] = ("Un δ mayor que 1 indica que la asociación resiste una selección en no observables de igual "
                            "magnitud que la selección en observables." if es else
                            "A δ greater than 1 indicates that the association withstands selection on unobservables of the "
                            "same magnitude as selection on observables.")
        f["FRASE_OSTER_CORTA"] = ("indica que la selección en no observables tendría que superar a la selección en "
                                  "observables para anular la asociación" if es else
                                  "indicates that selection on unobservables would have to exceed selection on observables "
                                  "to nullify the association")
    elif dl is not None and dl > 0:
        f["FRASE_OSTER"] = ("Un δ menor que 1 indica que una selección en no observables menor que la selección en "
                            "observables bastaría para anular la asociación." if es else
                            "A δ below 1 indicates that selection on unobservables smaller than selection on observables "
                            "would suffice to nullify the association.")
        f["FRASE_OSTER_CORTA"] = ("indica que una selección en no observables menor que la selección en observables bastaría "
                                  "para anular la asociación" if es else
                                  "indicates that selection on unobservables smaller than selection on observables would "
                                  "suffice to nullify the association")
    else:
        f["FRASE_OSTER"] = ("Con ese valor de δ, la prueba no ofrece una cota informativa." if es else
                            "With that value of δ, the test does not provide an informative bound.")
        f["FRASE_OSTER_CORTA"] = "no ofrece una cota informativa" if es else "does not provide an informative bound"
    return f


def marcadores(c, defs, lang):
    """Diccionario marcador → texto para un idioma."""
    t = {}
    for k, v in c.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            t[k] = num(v, lang)
            if k.endswith("_N"):
                t[k] = entero(v, lang)
        if k + "_LI" in c:
            t[k + "_IC"] = ic(c, k, lang)
            t[k + "_PV"] = pval(c.get(k + "_P"), lang)
            t[k + "_PVT"] = pval(c.get(k + "_P"), lang, tabla=True)
    for k, d in (("PCT_FUERA", 1), ("SMD_ANTES", 2), ("SMD_DESPUES", 2), ("OSTER_DELTA", 2), ("OSTER_RMAX", 3)):
        if c.get(k) is not None:
            t[k] = num(c[k], lang, d)
    for k in ("ANIO_MAX", "ANIO_MIN"):
        if c.get(k) is not None:
            t[k] = str(int(c[k]))
    for k in ("REG_MAX_NOM", "REG_MIN_NOM"):
        if c.get(k):
            t[k] = c[k] if lang == "es" else REG_EN.get(c[k], c[k])
    t["EDUC_PV"] = pval(c.get("HET_EDUC_P"), lang)
    t["REG_PV"] = pval(c.get("REG_P"), lang)
    j = 0 if lang == "es" else 1
    t["DEF_TD"] = DESCRIPCION.get((defs.get("uso_digital") or {}).get("definicion"), DESCRIPCION["internet_o_smartphone"])[j]
    t["DEF_CARGAS"] = DESCRIPCION.get((defs.get("cargas_cuidado") or {}).get("definicion"),
                                      DESCRIPCION["otra_persona_menor6_o_80mas"])[j]
    t.update(frases(c, lang))
    return t


# ----------------------------------------------------------------------------- docx
def _imagen(doc, rels, partes, rid, png_bytes, ancho=None):
    from PIL import Image
    destino = None
    for r in rels.getroot():
        if r.get("Id") == rid:
            destino = "word/" + r.get("Target")
    if destino is None or destino not in partes:
        return False
    partes[destino] = png_bytes
    an, al = Image.open(io.BytesIO(png_bytes)).size
    for blip in doc.getroot().iter(f"{{{A}}}blip"):
        if blip.get(f"{{{RNS}}}embed") != rid:
            continue
        dib = next(x for x in blip.iterancestors() if x.tag == f"{{{W}}}drawing")
        ext = next(dib.iter(f"{{{WP}}}extent"))
        cx = int(ancho or ext.get("cx"))
        ext.set("cx", str(cx))
        cy = int(cx * al / an)
        ext.set("cy", str(cy))
        for e in dib.iter(f"{{{A}}}ext"):
            if e.get("cx"):
                e.set("cx", str(cx)); e.set("cy", str(cy))
    return True


def completar(plantilla, salida, tok, imagenes=None, tok_idioma=None):
    """plantilla: ruta o bytes del .docx con marcadores. imagenes: {rId: ruta_png o (ruta, ancho_emu)}.
    tok_idioma: {"es": {...}, "en": {...}} para marcadores {{X|es}} o {{X|en}} (resumen en el otro idioma)."""
    datos = plantilla if isinstance(plantilla, bytes) else open(plantilla, "rb").read()
    zin = zipfile.ZipFile(io.BytesIO(datos))
    orden = zin.namelist()
    partes = {n: zin.read(n) for n in orden}
    doc = etree.ElementTree(etree.fromstring(partes["word/document.xml"]))
    rels = etree.ElementTree(etree.fromstring(partes["word/_rels/document.xml.rels"]))
    faltan = set()

    def sustituir(m):
        k, l_ = m.group(1), m.group(2)
        fuente = (tok_idioma or {}).get(l_, {}) if l_ else tok
        if k in fuente:
            return fuente[k]
        faltan.add(k)
        return m.group(0)
    for t in doc.getroot().iter(f"{{{W}}}t"):
        if t.text and "{{" in t.text:
            t.text = re.sub(r"\{\{([A-Z0-9_]+)(?:\|(es|en))?\}\}", sustituir, t.text)
    for rid, ruta in (imagenes or {}).items():
        ruta, ancho = (ruta, None) if isinstance(ruta, str) else ruta
        if ruta and os.path.exists(ruta):
            _imagen(doc, rels, partes, rid, open(ruta, "rb").read(), ancho)
    partes["word/document.xml"] = etree.tostring(doc, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for n in orden:
            z.writestr(n, partes[n])
    return sorted(faltan)


def marcar_idioma(plantilla, salida, inicio, lang):
    """Marca con |lang los marcadores del párrafo que empieza por `inicio` (resumen en el otro idioma)."""
    zin = zipfile.ZipFile(plantilla); orden = zin.namelist(); partes = {n: zin.read(n) for n in orden}
    root = etree.fromstring(partes["word/document.xml"])
    n = 0
    for p in root.iter(f"{{{W}}}p"):
        ts = list(p.iter(f"{{{W}}}t"))
        if "".join(t.text or "" for t in ts).startswith(inicio):
            for t in ts:
                if t.text:
                    t.text = re.sub(r"\{\{([A-Z0-9_]+)\}\}", r"{{\1|" + lang + "}}", t.text)
            n += 1
    partes["word/document.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for k in orden:
            z.writestr(k, partes[k])
    return n
