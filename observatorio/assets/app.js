/* Observatorio TD · Mujeres · Trabajo — lógica de la aplicación (JavaScript sin dependencias).
   Datos: window.OBS (data/observatorio.js), window.CORPUS (data/corpus.js), window.GEO (data/geo.js, opcional).
   Todas las cifras provienen de esos archivos; la app solo las ordena, grafica y busca. */
(() => {
"use strict";
const D = window.OBS, C = window.CORPUS || [];
const GEO_URL = "https://gist.githubusercontent.com/john-guerra/43c7656821069d00dcbc/raw/3aadedf47badbdac823b00dbe259f6bc6d9e1899/colombia.geo.json";
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
let LANG = (localStorage.getItem("obs-lang") || "es"), SEL = 52, GEO = window.GEO || null;
const estado = { ind: "tgp", anio: null, reg: "todas", orden: { k: "tgp", asc: false }, filtro: "" };

/* ------------------------------------------------------------------ textos */
const T = {
 es: {saltar:"Ir al contenido", marca:"Observatorio TD · Mujeres · Trabajo", marca_sub:"Universidad de Nariño",
  antetitulo:"Observatorio estadístico · ECV-DANE 2019–2024", titulo:"Tecnologías digitales y participación laboral de las mujeres en Colombia",
  bajada:"Indicadores departamentales, brechas y confrontación de tres enfoques econométricos sobre la relación entre el uso de tecnologías digitales (TD) y la participación laboral femenina.",
  t_panorama:"Panorama", t_territorio:"Territorio", t_brechas:"Brechas", t_metodos:"Métodos", t_simulador:"Simulador", t_consulta:"Consulta", t_datos:"Datos y método",
  g_tgp:"Participación laboral según uso de TD", g_tgp_n:"Tasa global de participación de mujeres de 15 años o más (%)",
  g_uso:"Adopción de TD", g_uso_n:"Mujeres de 15 años o más que usan TD (%)", g_desc:"Descomposición del cambio en la participación",
  claves:"Claves de lectura", f_ind:"Indicador", f_anio:"Año", f_reg:"Región", mapa_n:"Pase el cursor para ver el valor; haga clic para fijar un departamento.",
  rank_n:"La línea vertical marca el total nacional.", g_disp:"Uso de TD y participación por departamento", moran:"Autocorrelación espacial (I de Moran)",
  tabla_dep:"Rastreador departamental", buscar_dep:"Buscar departamento", descargar_csv:"Descargar CSV",
  g_perfil:"Perfil de usuarias y no usuarias de TD", g_perfil_n:"Promedios ponderados 2019–2024 (%). La etiqueta indica la diferencia en puntos porcentuales.",
  g_ame:"Asociación condicionada por grupo (H2 y H3)", g_ame_n:"Efecto marginal promedio del uso de TD (p.p.) e IC 95 %, Modelo 2.",
  g_rob:"Confrontación de enfoques y robustez", g_rob_n:"Efecto del uso de TD sobre la probabilidad de participar (p.p.) e IC 95 %. La línea punteada marca el logit principal.",
  enfoques:"Tres enfoques, tres supuestos", diag:"Diagnósticos", coef:"Coeficientes del modelo logit", coef_n:"Log-odds; errores estándar agrupados por departamento entre paréntesis. *** p < 0,01.",
  sim_t:"Escenario de adopción digital", sim_n:"Traduce el coeficiente del logit (Modelo 1) en cambios de probabilidad y en número de mujeres para un departamento.",
  sim_dep:"Departamento", sim_p0:"Probabilidad de participar sin TD", sim_ad:"Nuevas usuarias (% de las no usuarias)",
  sim_aviso:"Escenario ilustrativo: aplica una asociación condicionada, no un efecto causal; el enfoque de variables instrumentales no permite descartar un efecto nulo.",
  sim_curva:"Cambio de probabilidad según la probabilidad base", sim_curva_n:"ΔP = Λ(logit p₀ + β) − p₀, con β = 0,379 e IC 95 %.",
  rag_t:"Asistente de consulta (RAG)", rag_ph:"Escriba una pregunta sobre el estudio", rag_auto:"Fuentes en el idioma de la interfaz", rag_todos:"Fuentes en ambos idiomas", rag_btn:"Consultar",
  flujo:"Flujo muestral", armon:"Armonización por año", descargas:"Descargas", citar:"Cómo citar",
  pie:"Programa de Economía, Universidad de Nariño · Seminario de Investigación Regional II.",
  k_tgp:"Participación laboral, ", k_uso:"Uso de TD, ", k_brecha:"Brecha bruta usuarias − no usuarias", k_emp:"Asociación condicionada (logit con EF)", k_n:"Muestra de estimación",
  vs:"vs.", pp:"p.p.", mujeres:"mujeres", deptos:"departamentos", usuarias:"Usuarias de TD", no_usuarias:"No usuarias", total:"Total", pandemia:"Pandemia",
  entre:"Cambio de composición (más usuarias)", intra:"Cambio dentro de los grupos", neto:"Cambio total",
  i_tgp:"Participación laboral (%)", i_uso:"Uso de TD (%)", i_dtgp:"Cambio en participación 2019–2024 (p.p.)", i_duso:"Cambio en uso de TD 2019–2024 (p.p.)",
  todas:"Todas", nacional:"Total nacional", region:"Región", posicion:"Posición", de:"de", poblacion:"Mujeres de 15+ años (2024)", obs:"Observaciones",
  indicador:"Indicador", depto:"Departamento", cambio:"Cambio", sel_dep:"Seleccione un departamento en el mapa.",
  pendiente:"Pendiente ponderada", correl:"correlación ponderada", disp_x:"Uso de TD 2024 (%)", disp_y:"Participación 2024 (%)",
  m_ind:"Indicador", m_i:"I", m_p:"p (permutación)",
  dif:"Diferencia", ic:"IC 95 %", p:"p", sig:"significativa al 5 %", nosig:"no significativa al 5 %",
  e1:"Enfoque 1 · Logit con efectos fijos", e1d:"Selección en observables; efectos fijos de departamento y año; probit y modelo lineal como contraste.",
  e2:"Enfoque 2 · Análisis territorial", e2d:"33 departamentos; participación frente a uso de TD en niveles y en primeras diferencias 2019–2024, ponderado por población.",
  e2p:"Niveles 2024 · primeras diferencias (p.p. por punto de uso)",
  e3:"Enfoque 3 · Variables instrumentales", e3d:"Intensidad digital del departamento-año sin la propia mujer; MC2E y función de control.",
  het_t:"Heterogeneidad por educación, área y región", het_p:"Estos resultados se agregan al copiar los archivos de resultados del cuaderno en fuentes/corrida_cuaderno/ y ejecutar app.py.",
  s_dp:"Cambio en la probabilidad", s_or:"Razón de odds", s_nu:"Nuevas usuarias", s_pa:"Participantes adicionales", s_base:"Probabilidad base",
  rag_n:(p, d) => `${p} pasajes de ${d} documentos indexados con BM25. Las respuestas combinan las cifras del observatorio con los pasajes recuperados, que se citan como fuentes.`,
  rag_resp:"Respuesta extractiva", rag_fuentes:"Pasajes recuperados", rag_nada:"No se encontraron pasajes pertinentes. Pruebe con otros términos.",
  sug:["¿Qué estima el enfoque doblemente robusto?", "¿Cómo cambió la participación durante la pandemia?", "¿Qué pasa en Nariño?", "¿Qué instrumento se usa y qué muestra la prueba de exogeneidad?", "¿Cuál es la brecha bruta entre usuarias y no usuarias?"],
  f_titulo:"Ficha técnica", generado:"Datos generados el",
  ey_tend:"Tendencia", ey_expl:"Explorador", expl_t:"Explore un año", expl_n:"Mueva el control para ver las cifras de cada año.", ey_adop:"Adopción",
  ey_desc:"Descomposición", ey_clave:"Hallazgos", f_dep:"Departamento", f_play:"Animar 2019 → 2024", f_pausa:"Pausar",
  rag_limpiar:"Nueva conversación", ey_temas:"Temas", rag_temas:"Pregunte sobre…", rag_como:"Cómo responde", flotante:"Preguntar",
  rag_como_t:"Identifica el tema y el departamento de la pregunta, redacta la respuesta con las cifras del observatorio y la respalda con los pasajes del artículo, la propuesta y la ficha técnica que recupera con BM25. No inventa cifras: si la pregunta no corresponde al estudio, muestra los pasajes más cercanos.",
 },
 en: {saltar:"Skip to content", marca:"DT · Women · Work Observatory", marca_sub:"Universidad de Nariño",
  antetitulo:"Statistical observatory · ECV-DANE 2019–2024", titulo:"Digital technologies and women's labor force participation in Colombia",
  bajada:"Department-level indicators, gaps and a comparison of three econometric approaches to the relationship between digital technology (DT) use and female labor force participation.",
  t_panorama:"Overview", t_territorio:"Territory", t_brechas:"Gaps", t_metodos:"Methods", t_simulador:"Simulator", t_consulta:"Ask", t_datos:"Data & methods",
  g_tgp:"Labor force participation by DT use", g_tgp_n:"Participation rate of women aged 15 and over (%)",
  g_uso:"DT adoption", g_uso_n:"Women aged 15 and over who use DT (%)", g_desc:"Decomposition of the change in participation",
  claves:"Key findings", f_ind:"Indicator", f_anio:"Year", f_reg:"Region", mapa_n:"Hover to see the value; click to pin a department.",
  rank_n:"The vertical line marks the national total.", g_disp:"DT use and participation by department", moran:"Spatial autocorrelation (Moran's I)",
  tabla_dep:"Department tracker", buscar_dep:"Search department", descargar_csv:"Download CSV",
  g_perfil:"Profile of DT users and non-users", g_perfil_n:"Weighted averages 2019–2024 (%). The label shows the difference in percentage points.",
  g_ame:"Conditional association by group (H2 and H3)", g_ame_n:"Average marginal effect of DT use (pp) and 95% CI, Model 2.",
  g_rob:"Comparison of approaches and robustness", g_rob_n:"Effect of DT use on the probability of participating (pp) and 95% CI. The dotted line marks the main logit.",
  enfoques:"Three approaches, three assumptions", diag:"Diagnostics", coef:"Logit model coefficients", coef_n:"Log-odds; standard errors clustered by department in parentheses. *** p < 0.01.",
  sim_t:"Digital adoption scenario", sim_n:"Translates the logit coefficient (Model 1) into probability changes and numbers of women for a department.",
  sim_dep:"Department", sim_p0:"Probability of participating without DT", sim_ad:"New users (% of non-users)",
  sim_aviso:"Illustrative scenario: it applies a conditional association, not a causal effect; the instrumental variables approach cannot rule out a null effect.",
  sim_curva:"Change in probability by baseline probability", sim_curva_n:"ΔP = Λ(logit p₀ + β) − p₀, with β = 0.379 and 95% CI.",
  rag_t:"Query assistant (RAG)", rag_ph:"Type a question about the study", rag_auto:"Sources in the interface language", rag_todos:"Sources in both languages", rag_btn:"Ask",
  flujo:"Sample flow", armon:"Harmonization by year", descargas:"Downloads", citar:"How to cite",
  pie:"Economics Program, Universidad de Nariño · Regional Research Seminar II.",
  k_tgp:"Labor force participation, ", k_uso:"DT use, ", k_brecha:"Raw gap users − non-users", k_emp:"Conditional association (logit with FE)", k_n:"Estimation sample",
  vs:"vs.", pp:"pp", mujeres:"women", deptos:"departments", usuarias:"DT users", no_usuarias:"Non-users", total:"Total", pandemia:"Pandemic",
  entre:"Composition change (more users)", intra:"Change within groups", neto:"Total change",
  i_tgp:"Labor force participation (%)", i_uso:"DT use (%)", i_dtgp:"Change in participation 2019–2024 (pp)", i_duso:"Change in DT use 2019–2024 (pp)",
  todas:"All", nacional:"National total", region:"Region", posicion:"Rank", de:"of", poblacion:"Women aged 15+ (2024)", obs:"Observations",
  indicador:"Indicator", depto:"Department", cambio:"Change", sel_dep:"Select a department on the map.",
  pendiente:"Weighted slope", correl:"weighted correlation", disp_x:"DT use 2024 (%)", disp_y:"Participation 2024 (%)",
  m_ind:"Indicator", m_i:"I", m_p:"p (permutation)",
  dif:"Difference", ic:"95% CI", p:"p", sig:"significant at 5%", nosig:"not significant at 5%",
  e1:"Approach 1 · Logit with fixed effects", e1d:"Selection on observables; department and year fixed effects; probit and linear model as checks.",
  e2:"Approach 2 · Territorial analysis", e2d:"33 departments; participation versus DT use in levels and in 2019–2024 first differences, population-weighted.",
  e2p:"Levels 2024 · first differences (pp per point of use)",
  e3:"Approach 3 · Instrumental variables", e3d:"Department-year digital intensity excluding the woman herself; 2SLS and control function.",
  het_t:"Heterogeneity by education, area and region", het_p:"These results are added by copying the notebook's results files into fuentes/corrida_cuaderno/ and running app.py.",
  s_dp:"Change in probability", s_or:"Odds ratio", s_nu:"New users", s_pa:"Additional participants", s_base:"Baseline probability",
  rag_n:(p, d) => `${p} passages from ${d} documents indexed with BM25. Answers combine the observatory's figures with the retrieved passages, which are cited as sources.`,
  rag_resp:"Extractive answer", rag_fuentes:"Retrieved passages", rag_nada:"No relevant passages were found. Try other terms.",
  sug:["What does the doubly robust approach estimate?", "How did participation change during the pandemic?", "What happens in Nariño?", "Which instrument is used and what does the exogeneity test show?", "What is the raw gap between users and non-users?"],
  f_titulo:"Technical sheet", generado:"Data generated on",
  ey_tend:"Trend", ey_expl:"Explorer", expl_t:"Explore a year", expl_n:"Move the slider to see each year's figures.", ey_adop:"Adoption",
  ey_desc:"Decomposition", ey_clave:"Findings", f_dep:"Department", f_play:"Animate 2019 → 2024", f_pausa:"Pause",
  rag_limpiar:"New conversation", ey_temas:"Topics", rag_temas:"Ask about…", rag_como:"How it answers", flotante:"Ask",
  rag_como_t:"It identifies the topic and the department in the question, writes the answer with the observatory's figures and backs it with the passages from the article, the proposal and the technical sheet retrieved with BM25. It never invents figures: if the question is outside the study, it shows the closest passages.",
 }
};
const t = k => (T[LANG][k] !== undefined ? T[LANG][k] : T.es[k] !== undefined ? T.es[k] : k);
const NOMBRE_EN = {"Caribe":"Caribbean","Oriental":"Eastern","Central":"Central","Pacífica":"Pacific","Orinoquía-Amazonía":"Orinoquía-Amazonía"};
const reg = r => LANG === "en" ? (NOMBRE_EN[r] || r) : r;

/* ------------------------------------------------------------------ formato */
const nf = (x, d = 1) => x == null || isNaN(x) ? "—" : (Math.abs(x) < 0.5 * 10 ** -d ? 0 : x).toLocaleString(LANG === "es" ? "es-CO" : "en-US", {minimumFractionDigits: d, maximumFractionDigits: d}).replace("-", "−");
const ent = x => x == null ? "—" : Math.round(x).toLocaleString(LANG === "es" ? "es-CO" : "en-US");
const pct = (x, d = 1) => nf(x, d) + (LANG === "es" ? " %" : "%");
const pv = p => p == null ? "—" : p < 0.001 ? (LANG === "es" ? "< 0,001" : "< 0.001") : nf(p, p < 0.01 ? 3 : 2);
const ic = (a, b) => `${nf(a)} ${LANG === "es" ? "a" : "to"} ${nf(b)}`;
const dec = s => (LANG === "es" ? String(s).replace(/(\d)\.(\d)/g, "$1§$2").replace(/(\d),(\d{3})/g, "$1.$2").replace(/§/g, ",") : String(s)).replace(/(^|[^\w])-(?=\d)/g, "$1−");
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const norm = s => String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z]/g, "");

/* ------------------------------------------------------------------ tooltip */
const tip = $("#tip");
function mostrar(e, html) {
  tip.innerHTML = html; tip.hidden = false;
  const w = tip.offsetWidth, h = tip.offsetHeight;
  let x = e.clientX + 14, y = e.clientY + 14;
  if (x + w > innerWidth - 8) x = e.clientX - w - 14;
  if (y + h > innerHeight - 8) y = e.clientY - h - 14;
  tip.style.left = x + "px"; tip.style.top = y + "px";
}
const ocultar = () => { tip.hidden = true; };

/* ------------------------------------------------------------------ utilidades de gráficos */
const lin = (d0, d1, r0, r1) => v => r0 + (v - d0) / (d1 - d0 || 1) * (r1 - r0);
function marcas(min, max, n = 5) {
  const paso0 = (max - min) / n, mag = Math.pow(10, Math.floor(Math.log10(paso0 || 1)));
  const paso = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= paso0) || mag * 10;
  const out = []; for (let v = Math.ceil(min / paso) * paso; v <= max + 1e-9; v += paso) out.push(+v.toFixed(10));
  return out;
}
const ancho = el => Math.max(320, Math.round(el.clientWidth || 720));
const svgAbre = (w, h, rol = "img", et = "") => `<svg viewBox="0 0 ${w} ${h}" role="${rol}" aria-label="${esc(et)}" xmlns="http://www.w3.org/2000/svg">`;

/* Líneas con cruz y tooltip */
function grafLineas(el, {x, series, dom, banda, unidad = "%", etiqueta = "", marca = null}) {
  const W = ancho(el), H = 300, m = {t: 14, r: W < 420 ? 96 : 120, b: 30, l: 40};
  const ys = series.flatMap(s => s.v).filter(v => v != null);
  const [y0, y1] = dom || [Math.floor(Math.min(...ys) - 2), Math.ceil(Math.max(...ys) + 2)];
  const sx = lin(x[0], x[x.length - 1], m.l, W - m.r), sy = lin(y0, y1, H - m.b, m.t);
  let s = svgAbre(W, H, "img", etiqueta);
  if (banda) s += `<rect x="${sx(banda[0]) - 0.5 * (sx(x[1]) - sx(x[0])) * 0.5}" y="${m.t}" width="${sx(banda[1]) - sx(banda[0]) + 0.5 * (sx(x[1]) - sx(x[0]))}" height="${H - m.t - m.b}" fill="var(--banda)"/><text class="etq" x="${(sx(banda[0]) + sx(banda[1])) / 2}" y="${m.t + 12}" text-anchor="middle">${t("pandemia")}</text>`;
  s += `<g class="reja">${marcas(y0, y1).map(v => `<line x1="${m.l}" x2="${W - m.r}" y1="${sy(v)}" y2="${sy(v)}"/>`).join("")}</g>`;
  s += `<g class="eje">${marcas(y0, y1).map(v => `<text x="${m.l - 8}" y="${sy(v) + 4}" text-anchor="end">${nf(v, 0)}</text>`).join("")}`;
  s += x.map(v => `<text x="${sx(v)}" y="${H - 8}" text-anchor="middle">${v}</text>`).join("") + `</g>`;
  // etiquetas directas al final, separadas para que no se monten
  const fin = series.map(se => ({se, y: sy(se.v[se.v.length - 1])})).sort((a, b) => a.y - b.y);
  for (let i = 1; i < fin.length; i++) if (fin[i].y - fin[i - 1].y < 15) fin[i].y = fin[i - 1].y + 15;
  for (const se of series) {
    const pts = se.v.map((v, i) => v == null ? null : [sx(x[i]), sy(v)]).filter(Boolean);
    s += `<path ${se.dash ? "" : 'class="trazo" pathLength="1"'} d="M${pts.map(p => p.join(",")).join("L")}" fill="none" stroke="${se.color}" stroke-width="2.2" stroke-linejoin="round" ${se.dash ? 'stroke-dasharray="5 4"' : ""}/>`;
    s += pts.map((p, k) => `<circle class="surge" style="animation-delay:${0.15 * k}s" cx="${p[0]}" cy="${p[1]}" r="${marca === x[k] ? 5.5 : 3.5}" fill="${se.color}" stroke="var(--superficie)" stroke-width="2"/>`).join("");
  }
  for (const f of fin) s += `<text class="etq-f" x="${W - m.r + 10}" y="${f.y + 4}">${esc(f.se.label)} <tspan class="etq-v">${nf(f.se.v[f.se.v.length - 1])}</tspan></text>`;
  if (marca != null) s += `<line class="marca-anio" x1="${sx(marca)}" x2="${sx(marca)}" y1="${m.t}" y2="${H - m.b}"/>`;
  s += `<line class="cruz" x1="0" x2="0" y1="${m.t}" y2="${H - m.b}" visibility="hidden"/><rect class="capa" x="${m.l}" y="${m.t}" width="${W - m.l - m.r}" height="${H - m.t - m.b}" fill="transparent"/></svg>`;
  el.innerHTML = (series.length > 1 ? `<div class="leyenda">${series.map(se => `<span><i style="background:${se.color}"></i>${esc(se.label)}</span>`).join("")}</div>` : "") + s;
  const svg = el.querySelector("svg"), cruz = svg.querySelector(".cruz");
  svg.querySelector(".capa").addEventListener("mousemove", e => {
    const r = svg.getBoundingClientRect(), px = (e.clientX - r.left) * W / r.width;
    const i = x.reduce((b, v, k) => Math.abs(sx(v) - px) < Math.abs(sx(x[b]) - px) ? k : b, 0);
    cruz.setAttribute("x1", sx(x[i])); cruz.setAttribute("x2", sx(x[i])); cruz.setAttribute("visibility", "visible");
    mostrar(e, `<b>${x[i]}</b><br>` + series.map(se => `<span class="sw" style="background:${se.color}"></span>${esc(se.label)}: <b>${nf(se.v[i])}${unidad}</b>`).join("<br>"));
  });
  svg.querySelector(".capa").addEventListener("mouseleave", () => { cruz.setAttribute("visibility", "hidden"); ocultar(); });
}

/* Barras horizontales (ordenadas o con signo) */
function grafBarras(el, filas, {ref = null, refEt = "", unidad = "", divergente = false, alto = 22, clic = null, color = null, dec = 1, izq = 150, arriba = false}) {
  if (arriba) izq = 12;
  const W = ancho(el), m = {t: 8, r: 56, b: ref != null ? 40 : 26, l: Math.min(izq, W * 0.4)}, H = m.t + m.b + filas.length * alto;
  const vals = filas.map(f => f.v).concat(ref == null ? [] : [ref]);
  let x0 = Math.min(0, ...vals), x1 = Math.max(0, ...vals);
  const pad = (x1 - x0) * 0.04; x0 = x0 < 0 ? x0 - (x1 - x0) * 0.22 : 0; x1 += pad;
  const sx = lin(x0, x1, m.l, W - m.r);
  let s = svgAbre(W, H);
  s += `<g class="reja">${marcas(x0, x1, 6).map(v => `<line y1="${m.t}" y2="${H - m.b}" x1="${sx(v)}" x2="${sx(v)}"/>`).join("")}</g>`;
  s += `<g class="eje">${marcas(x0, x1, 6).map(v => `<text y="${H - m.b + 16}" x="${sx(v)}" text-anchor="middle">${nf(v, 0)}</text>`).join("")}</g>`;
  filas.forEach((f, i) => {
    const y = m.t + i * alto, h = Math.min(14, alto - 6), a = sx(Math.min(0, f.v)), b = sx(Math.max(0, f.v));
    const c = f.color || color || (divergente ? (f.v >= 0 ? "var(--pos)" : "var(--neg)") : "var(--s1)");
    s += `<g class="fila" data-i="${i}" style="cursor:${clic ? "pointer" : "default"}">`;
    s += `<rect x="0" y="${y}" width="${W}" height="${alto}" fill="${f.sel ? "var(--acento-suave)" : "transparent"}"/>`;
    s += arriba ? `<text class="etq-f" x="${m.l}" y="${y + 12}">${esc(f.label)}</text>`
                : `<text class="${f.sel ? "etq-v" : "etq-f"}" x="${m.l - 8}" y="${y + alto / 2 + 4}" text-anchor="end">${esc(f.label)}</text>`;
    const yb = arriba ? y + 8 : 0;
    s += `<rect class="crece ${f.v < 0 ? "neg" : ""}" style="animation-delay:${Math.min(i, 20) * 0.02}s" x="${a}" y="${y + yb + (alto - h) / 2}" width="${Math.max(1, b - a)}" height="${h}" rx="3" fill="${c}" ${f.atenuar ? 'opacity=".35"' : ""}/>`;
    s += `<text class="etq-v" x="${f.v >= 0 ? b + 5 : a - 5}" y="${y + yb + alto / 2 + 4}" text-anchor="${f.v >= 0 ? "start" : "end"}">${nf(f.v, dec)}${unidad}</text></g>`;
  });
  s += `<line x1="${sx(0)}" x2="${sx(0)}" y1="${m.t}" y2="${H - m.b}" stroke="var(--borde-fuerte)"/>`;
  if (ref != null) s += `<line x1="${sx(ref)}" x2="${sx(ref)}" y1="${m.t}" y2="${H - m.b + 4}" stroke="var(--texto)" stroke-dasharray="4 3"/><text class="etq-v" x="${sx(ref) + 5}" y="${H - m.b + 16}">${esc(refEt)} ${nf(ref, dec)}</text>`;
  el.innerHTML = s + "</svg>";
  el.querySelectorAll(".fila").forEach(g => {
    const f = filas[+g.dataset.i];
    g.addEventListener("mousemove", e => mostrar(e, f.tip || `<b>${esc(f.label)}</b><br>${nf(f.v, dec)}${unidad}`));
    g.addEventListener("mouseleave", ocultar);
    if (clic) g.addEventListener("click", () => clic(f));
  });
}

/* Gráfico de bosque (estimación e IC) */
function grafBosque(el, filas, {ref = null, refEt = "", unidad = " p.p.", izq = 260}) {
  const W = ancho(el), alto = 30, m = {t: 10, r: 60, b: 30, l: Math.min(izq, W * 0.45)}, H = m.t + m.b + filas.length * alto;
  const xs = filas.flatMap(f => [f.li, f.ls]).concat([0]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), pad = (x1 - x0) * 0.05, sx = lin(x0 - pad, x1 + pad, m.l, W - m.r);
  let s = svgAbre(W, H);
  s += `<g class="reja">${marcas(x0 - pad, x1 + pad, 7).map(v => `<line y1="${m.t}" y2="${H - m.b}" x1="${sx(v)}" x2="${sx(v)}"/>`).join("")}</g>`;
  s += `<g class="eje">${marcas(x0 - pad, x1 + pad, 7).map(v => `<text y="${H - 8}" x="${sx(v)}" text-anchor="middle">${nf(v, 0)}</text>`).join("")}</g>`;
  s += `<line x1="${sx(0)}" x2="${sx(0)}" y1="${m.t}" y2="${H - m.b}" stroke="var(--texto-3)"/>`;
  if (ref != null) s += `<line x1="${sx(ref)}" x2="${sx(ref)}" y1="${m.t}" y2="${H - m.b}" stroke="var(--s1)" stroke-dasharray="2 3"/>`;
  filas.forEach((f, i) => {
    const y = m.t + i * alto + alto / 2, c = f.color || "var(--s1)";
    if (f.sep) s += `<line x1="8" x2="${W - 8}" y1="${m.t + i * alto}" y2="${m.t + i * alto}" stroke="var(--borde)"/>`;
    s += `<g class="fila" data-i="${i}"><rect x="0" y="${y - alto / 2}" width="${W}" height="${alto}" fill="transparent"/>`;
    s += `<text class="etq-f" x="${m.l - 10}" y="${y + 4}" text-anchor="end">${esc(f.label)}</text>`;
    s += `<line x1="${sx(f.li)}" x2="${sx(f.ls)}" y1="${y}" y2="${y}" stroke="${c}" stroke-width="2" stroke-linecap="round"/>`;
    s += `<circle class="surge" style="animation-delay:${0.05 * i}s" cx="${sx(f.est)}" cy="${y}" r="5.5" fill="${c}" stroke="var(--superficie)" stroke-width="2"/>`;
    s += `<text class="etq-v" x="${W - m.r + 8}" y="${y + 4}">${nf(f.est)}</text></g>`;
  });
  el.innerHTML = s + "</svg>";
  el.querySelectorAll(".fila").forEach(g => {
    const f = filas[+g.dataset.i];
    g.addEventListener("mousemove", e => mostrar(e, `<b>${esc(f.label)}</b><br>${nf(f.est)}${unidad} · ${t("ic")}: ${ic(f.li, f.ls)}${f.p != null ? `<br>p = ${pv(f.p)}` : ""}${f.n ? `<br>N = ${ent(f.n)}` : ""}`));
    g.addEventListener("mouseleave", ocultar);
  });
}

/* ------------------------------------------------------------------ portada */
const S = D.serie, s0 = S[0], s1 = S[S.length - 1];
const ROB = Object.fromEntries(D.robustez.map(r => [r.esp, r]));
const PRIN = D.robustez.find(r => /principal/.test(r.esp)) || D.robustez[0];
const IV = Object.fromEntries(D.iv.map(r => [r.k, r.v]));
const DESC = D.descriptivos.find(r => /fuerza laboral|Participa/i.test(r.variable));
const delta = (v, inv) => `<span class="delta ${v >= 0 ? "sube" : "baja"}">${v >= 0 ? "▲" : "▼"} ${nf(Math.abs(v))} ${t("pp")}</span>`;

function chispa(vals) {
  const W = 70, H = 26, lo = Math.min(...vals), hi = Math.max(...vals), sx = lin(0, vals.length - 1, 2, W - 4), sy = lin(lo, hi || lo + 1, H - 3, 3);
  const d = vals.map((v, i) => `${i ? "L" : "M"}${sx(i).toFixed(1)},${sy(v).toFixed(1)}`).join("");
  return `<svg class="chispa" viewBox="0 0 ${W} ${H}" aria-hidden="true"><path class="trazo" pathLength="1" d="${d}"/><circle cx="${sx(vals.length - 1)}" cy="${sy(vals[vals.length - 1])}" r="2.6"/></svg>`;
}
function contar(el, fin, d, ms = 900) {
  const t0 = performance.now();
  const paso = ahora => { const k = Math.min(1, (ahora - t0) / ms), e = 1 - Math.pow(1 - k, 3);
    el.textContent = d < 0 ? ent(fin * e) : nf(fin * e, d); if (k < 1) requestAnimationFrame(paso); };
  requestAnimationFrame(paso);
}
let KPI_ANIMADOS = false;
function portada() {
  $("#autores").innerHTML = D.meta.autores.map(a => `${esc(a.nombre)} <a href="https://orcid.org/${a.orcid}" target="_blank" rel="noopener">ORCID</a>`).join(" · ");
  const k = [
    {et: t("k_tgp") + s1.anio, v: s1.tgp, d: 1, u: "%", det: `${delta(s1.tgp - s0.tgp)} ${t("vs")} ${s0.anio}`, ch: S.map(r => r.tgp)},
    {et: t("k_uso") + s1.anio, v: s1.uso, d: 1, u: "%", det: `${delta(s1.uso - s0.uso)} ${t("vs")} ${s0.anio}`, ch: S.map(r => r.uso)},
    {et: t("k_brecha"), v: DESC ? DESC.dif : s1.tgp_usu - s1.tgp_no, d: 1, u: t("pp"), det: `${pct(DESC ? DESC.usan : s1.tgp_usu)} ${t("vs")} ${pct(DESC ? DESC.no_usan : s1.tgp_no)} · ${s0.anio}–${s1.anio}`, ch: S.map(r => r.tgp_usu - r.tgp_no)},
    {et: t("k_emp"), v: PRIN.est, d: 1, u: t("pp"), det: `${t("ic")}: ${ic(PRIN.li, PRIN.ls)}`},
    {et: t("k_n"), v: D.meta.n, d: -1, u: "", det: `${t("mujeres")} · ${D.meta.departamentos} ${t("deptos")}`},
  ];
  $("#kpis").innerHTML = k.map((x, i) => `<div class="kpi">${x.ch ? chispa(x.ch) : ""}<div class="et">${x.et}</div><div class="val"><span data-k="${i}">${x.d < 0 ? ent(x.v) : nf(x.v, x.d)}</span><small>${x.u}</small></div><div class="det">${x.det}</div></div>`).join("");
  if (!KPI_ANIMADOS && !matchMedia("(prefers-reduced-motion: reduce)").matches) { KPI_ANIMADOS = true; k.forEach((x, i) => contar($(`[data-k="${i}"]`), x.v, x.d)); }
}

/* ------------------------------------------------------------------ panorama */
let ANIO_P = null;
function explorador() {
  const x = S.map(r => r.anio), i = x.indexOf(ANIO_P), r = S[i], pr = i > 0 ? S[i - 1] : null, es = LANG === "es";
  $("#expl").value = i; $("#expl-anio").textContent = r.anio;
  $("#expl-marcas").innerHTML = x.map(a => `<span>${a}</span>`).join("");
  const fila = (et, v, col, d) => `<div class="fila-dato"><span class="et">${et}</span><span class="v">${pct(v)}${d != null ? ` <small class="delta ${d >= 0 ? "sube" : "baja"}" style="font:500 .72rem var(--sans)">${d >= 0 ? "▲" : "▼"} ${nf(Math.abs(d))}</small>` : ""}</span><span class="barra-dato"><span style="width:${v}%;background:${col}"></span></span></div>`;
  const notas = {2019: es ? "Año previo a la pandemia: línea de base del estudio." : "Pre-pandemic year: the study baseline.",
    2020: es ? "Choque de la pandemia: la participación cae en ambos grupos." : "Pandemic shock: participation falls in both groups.",
    2021: es ? "Recuperación parcial de la participación." : "Partial recovery of participation.",
    2022: es ? "La participación total vuelve a cerca de 49 %." : "Total participation returns to about 49%.",
    2023: es ? "El uso de TD supera el 77 %." : "DT use exceeds 77%.",
    2024: es ? "La participación total supera el nivel de 2019." : "Total participation exceeds its 2019 level."};
  $("#expl-panel").innerHTML = fila(t("usuarias"), r.tgp_usu, "var(--s1)", pr && r.tgp_usu - pr.tgp_usu) + fila(t("no_usuarias"), r.tgp_no, "var(--s2)", pr && r.tgp_no - pr.tgp_no) +
    fila(t("total"), r.tgp, "var(--s3)", pr && r.tgp - pr.tgp) + fila(t("i_uso"), r.uso, "var(--seq-5)", pr && r.uso - pr.uso) +
    `<p class="nota-anio">${notas[r.anio] || ""} ${pr ? (es ? "Variaciones frente al año anterior, en p.p." : "Changes relative to the previous year, in pp.") : ""}</p>`;
}
function panorama() {
  const x = S.map(r => r.anio);
  if (ANIO_P == null) ANIO_P = x[x.length - 1];
  explorador();
  grafLineas($("#g-tgp"), {x, banda: [2020, 2021], etiqueta: t("g_tgp"), marca: ANIO_P, series: [
    {label: t("usuarias"), color: css("--s1"), v: S.map(r => r.tgp_usu)},
    {label: t("total"), color: css("--s3"), v: S.map(r => r.tgp), dash: true},
    {label: t("no_usuarias"), color: css("--s2"), v: S.map(r => r.tgp_no)}], dom: [15, 70]});
  grafLineas($("#g-uso"), {x, banda: [2020, 2021], etiqueta: t("g_uso"), series: [{label: t("total"), color: css("--s1"), v: S.map(r => r.uso)}], dom: [50, 90]});
  const dc = D.descomposicion;
  $("#g-desc-n").textContent = LANG === "es" ? `Puntos porcentuales, ${dc.desde}–${dc.hasta}. Ponderación simétrica de las tasas y las proporciones de cada año.` : `Percentage points, ${dc.desde}–${dc.hasta}. Symmetric weighting of each year's rates and shares.`;
  grafBarras($("#g-desc"), [{label: t("entre"), v: dc.entre}, {label: t("intra"), v: dc.intra}, {label: t("neto"), v: dc.total, color: "var(--s-gris)"}],
    {divergente: true, unidad: " " + t("pp"), alto: 54, arriba: true});
  const cf = IV["AME TD, función de control logit (p.p.)"], mc = IV["Efecto TD, MC2E vía función de control MPL (p.p.)"];
  const mc2e = ROB["(9) Función de control: MC2E (MPL)"];
  const claves = LANG === "es" ? [
    `Entre ${s0.anio} y ${s1.anio}, el uso de TD aumentó <strong>${nf(s1.uso - s0.uso)} p.p.</strong> (de ${pct(s0.uso)} a ${pct(s1.uso)}) y la participación laboral <strong>${nf(s1.tgp - s0.tgp)} p.p.</strong>, después de caer ${nf(s0.tgp - S[1].tgp)} p.p. en 2020.`,
    `La participación cayó dentro de ambos grupos; la tasa total se sostiene por el cambio de composición hacia las usuarias (<strong>+${nf(dc.entre)} p.p.</strong>), que compensa la caída dentro de los grupos (<strong>${nf(dc.intra)} p.p.</strong>).`,
    `Con controles y efectos fijos de departamento y año, la brecha bruta de ${nf(DESC ? DESC.dif : 0)} p.p. se reduce a <strong>${nf(PRIN.est)} p.p.</strong> (IC 95 %: ${ic(PRIN.li, PRIN.ls)}).`,
    `Con variables instrumentales (F = ${ent(IV["Primera etapa: estadístico F (robusto, 1 instrumento)"])}), la estimación es imprecisa: MC2E ${nf(mc)} p.p. (IC 95 %: ${mc2e ? ic(mc2e.li, mc2e.ls) : "—"}) y función de control ${nf(cf)} p.p.; los resultados se interpretan como asociaciones condicionadas.`]
  : [
    `Between ${s0.anio} and ${s1.anio}, DT use increased by <strong>${nf(s1.uso - s0.uso)} pp</strong> (from ${pct(s0.uso)} to ${pct(s1.uso)}) and labor force participation by <strong>${nf(s1.tgp - s0.tgp)} pp</strong>, after falling ${nf(s0.tgp - S[1].tgp)} pp in 2020.`,
    `Participation fell within both groups; the total rate is sustained by the shift in composition toward users (<strong>+${nf(dc.entre)} pp</strong>), which offsets the decline within groups (<strong>${nf(dc.intra)} pp</strong>).`,
    `With controls and department and year fixed effects, the raw gap of ${nf(DESC ? DESC.dif : 0)} pp falls to <strong>${nf(PRIN.est)} pp</strong> (95% CI: ${ic(PRIN.li, PRIN.ls)}).`,
    `With instrumental variables (F = ${ent(IV["Primera etapa: estadístico F (robusto, 1 instrumento)"])}), the estimate is imprecise: 2SLS ${nf(mc)} pp (95% CI: ${mc2e ? ic(mc2e.li, mc2e.ls) : "—"}) and control function ${nf(cf)} pp; results are interpreted as conditional associations.`];
  $("#claves").innerHTML = claves.map(c => `<li>${c}</li>`).join("");
}

/* ------------------------------------------------------------------ territorio */
const DEP = Object.fromEntries(D.deptos.map(d => [d.cod, d]));
const PANEL = D.panel && D.panel.length ? D.panel : null;
const ANIOS = PANEL ? [...new Set(PANEL.map(r => r.anio))].sort() : [s0.anio, s1.anio];
const IND = {tgp: "i_tgp", uso: "i_uso", dtgp: "i_dtgp", duso: "i_duso"};
function valor(cod, ind, anio) {
  const d = DEP[cod]; if (!d) return null;
  if (ind === "dtgp") return d.dtgp; if (ind === "duso") return d.duso;
  if (PANEL) { const r = PANEL.find(p => p.cod === cod && p.anio === anio); if (r) return r[ind]; }
  return anio === s0.anio ? d[ind + "0"] : d[ind];
}
const nacional = (ind, anio) => ind === "dtgp" ? s1.tgp - s0.tgp : ind === "duso" ? s1.uso - s0.uso : (S.find(r => r.anio === anio) || s1)[ind];
function escala(ind, vals) {
  if (ind[0] === "d") {
    const M = Math.max(...vals.map(Math.abs)), cols = ["--div-n3", "--div-n2", "--div-n1", "--div-0", "--div-p1", "--div-p2", "--div-p3"];
    const cortes = [-M, -M * 0.6, -M * 0.25, -M * 0.05, M * 0.05, M * 0.25, M * 0.6, M];
    return {f: v => `var(${cols[Math.max(0, Math.min(6, cortes.findIndex((c, i) => v <= cortes[i + 1]) ))]})`, cols, min: -M, max: M};
  }
  const cols = ["--seq-0", "--seq-1", "--seq-2", "--seq-3", "--seq-4", "--seq-5", "--seq-6"];
  const lo = Math.min(...vals), hi = Math.max(...vals);
  return {f: v => `var(${cols[Math.max(0, Math.min(6, Math.floor((v - lo) / (hi - lo + 1e-9) * 7)))]})`, cols, min: lo, max: hi};
}
function territorioControles() {
  $("#f-ind").innerHTML = Object.entries(IND).map(([k, v]) => `<option value="${k}" ${k === estado.ind ? "selected" : ""}>${t(v)}</option>`).join("");
  estado.anio = estado.anio || ANIOS[ANIOS.length - 1];
  $("#f-anio").innerHTML = ANIOS.map(a => `<option ${a === estado.anio ? "selected" : ""}>${a}</option>`).join("");
  const regs = [...new Set(D.deptos.map(d => d.region))].sort();
  $("#f-reg").innerHTML = `<option value="todas">${t("todas")}</option>` + regs.map(r => `<option value="${esc(r)}" ${r === estado.reg ? "selected" : ""}>${esc(reg(r))}</option>`).join("");
  $("#f-anio-l").style.display = estado.ind[0] === "d" ? "none" : "";
  $("#f-play").style.display = estado.ind[0] === "d" ? "none" : "";
  $("#f-dep").innerHTML = D.deptos.slice().sort((a, b) => a.nombre.localeCompare(b.nombre)).map(d => `<option value="${d.cod}" ${d.cod === SEL ? "selected" : ""}>${esc(d.nombre)}</option>`).join("");
}
function territorio() {
  territorioControles();
  const {ind, anio} = estado, vals = D.deptos.map(d => valor(d.cod, ind, anio)), esc_ = escala(ind, vals);
  const tit = t(IND[ind]) + (ind[0] === "d" ? "" : `, ${anio}`);
  $("#mapa-tit").textContent = tit; $("#rank-tit").textContent = tit;
  dibujarMapa(esc_);
  $("#mapa-ley").innerHTML = `<span>${nf(esc_.min)}</span><span class="escala">${esc_.cols.map(c => `<span style="background:var(${c})"></span>`).join("")}</span><span>${nf(esc_.max)}</span>`;
  // ranking
  const nac = nacional(ind, anio);
  const filas = D.deptos.map(d => ({label: d.nombre, v: valor(d.cod, ind, anio), cod: d.cod, sel: d.cod === SEL,
      atenuar: estado.reg !== "todas" && d.region !== estado.reg})).filter(f => f.v != null).sort((a, b) => b.v - a.v);
  filas.forEach(f => { f.color = ind[0] === "d" ? (f.v >= 0 ? "var(--pos)" : "var(--neg)") : (f.sel ? "var(--seq-6)" : "var(--seq-4)"); });
  grafBarras($("#g-rank"), filas, {ref: nac, refEt: t("nacional"), alto: 17, clic: f => seleccionar(f.cod), izq: 140});
  perfil(); dispersion(); tablaDeptos();
}
function proyectar(features) {
  const pts = [];
  const recorre = (g, fn) => (g.type === "Polygon" ? [g.coordinates] : g.coordinates).forEach(p => p.forEach(r => r.forEach(fn)));
  features.filter(f => f.cod !== 88).forEach(f => recorre(f.geometry, c => pts.push(c)));
  const lon0 = Math.min(...pts.map(p => p[0])), lon1 = Math.max(...pts.map(p => p[0])), lat0 = Math.min(...pts.map(p => p[1])), lat1 = Math.max(...pts.map(p => p[1]));
  const W = 560, H = 640, k = Math.min((W - 20) / (lon1 - lon0), (H - 20) / (lat1 - lat0));
  const P = ([lo, la]) => [10 + (lo - lon0) * k, 10 + (lat1 - la) * k];
  const sa = features.find(f => f.cod === 88);
  let Psa = null;
  if (sa) {
    const q = []; recorre(sa.geometry, c => q.push(c));
    const a0 = Math.min(...q.map(p => p[0])), a1 = Math.max(...q.map(p => p[0])), b0 = Math.min(...q.map(p => p[1])), b1 = Math.max(...q.map(p => p[1]));
    const kk = Math.min(50 / (a1 - a0 || 1), 70 / (b1 - b0 || 1));
    Psa = ([lo, la]) => [22 + (lo - a0) * kk, 22 + (b1 - la) * kk];
  }
  const ruta = (g, Pf) => (g.type === "Polygon" ? [g.coordinates] : g.coordinates).map(p => p.map(r => "M" + r.map(c => Pf(c).map(v => v.toFixed(1)).join(",")).join("L") + "Z").join("")).join("");
  return {W, H, rutas: features.map(f => ({cod: f.cod, d: ruta(f.geometry, f.cod === 88 && Psa ? Psa : P)}))};
}
let MAPA = null;
function prepararGeo(g) {
  const nombres = {};
  D.deptos.forEach(d => { nombres[norm(d.nombre)] = d.cod; });
  Object.assign(nombres, {bogota: 11, santafedebogota: 11, sanandres: 88, archipielagodesanandres: 88, guajira: 44, valle: 76, nortesantander: 54});
  const feats = [];
  for (const f of g.features || []) {
    const p = f.properties || {};
    let cod = null;
    for (const [k, v] of Object.entries(p)) if (/^(DPTO|DPTO_CCDGO|COD_DPTO|CODIGO_DPTO)$/i.test(k) && DEP[parseInt(v, 10)]) { cod = parseInt(v, 10); break; }
    if (!cod) for (const v of Object.values(p)) if (typeof v === "string" && norm(v).length > 3) {
      const n = norm(v), c = Object.keys(nombres).filter(k => n === k || n.includes(k)).sort((a, b) => b.length - a.length)[0];
      if (c) { cod = nombres[c]; break; }
    }
    if (cod && f.geometry) feats.push({cod, geometry: f.geometry});
  }
  return feats.length >= 30 ? proyectar(feats) : null;
}
const MOSAICO = {88:[0,0],44:[5,0],8:[3,1],47:[4,1],20:[5,1],23:[2,2],70:[3,2],13:[4,2],54:[5,2],27:[1,3],5:[2,3],68:[3,3],15:[4,3],81:[5,3],
  66:[1,4],17:[2,4],25:[3,4],11:[4,4],85:[5,4],99:[6,4],76:[1,5],63:[2,5],73:[3,5],50:[4,5],94:[6,5],19:[1,6],41:[2,6],95:[4,6],97:[5,6],52:[1,7],86:[2,7],18:[3,7],91:[4,7]};
function dibujarMapa(esc_) {
  const el = $("#mapa"), {ind, anio} = estado;
  const tipDep = cod => { const d = DEP[cod], v = valor(cod, ind, anio); return `<b>${esc(d.nombre)}</b> · ${esc(reg(d.region))}<br>${t(IND[ind])}: <b>${nf(v)}</b><br>${t("nacional")}: ${nf(nacional(ind, anio))}`; };
  let s;
  if (MAPA) {
    s = svgAbre(MAPA.W, MAPA.H, "img", t("mapa_n")) + MAPA.rutas.map(r => {
      const v = valor(r.cod, ind, anio), at = estado.reg !== "todas" && DEP[r.cod].region !== estado.reg;
      return `<path class="dep ${r.cod === SEL ? "sel" : ""} ${at ? "atenuado" : ""}" data-cod="${r.cod}" d="${r.d}" fill="${v == null ? "var(--superficie-2)" : esc_.f(v)}"/>`;
    }).join("") + `<rect x="14" y="14" width="68" height="86" fill="none" stroke="var(--borde-fuerte)" stroke-dasharray="3 3"/><text class="etq" x="16" y="112">San Andrés</text></svg>`;
  } else {
    const c = 64;
    s = svgAbre(7 * c + 10, 8 * c + 10, "img", t("mapa_n")) + D.deptos.map(d => {
      const [x, y] = MOSAICO[d.cod] || [6, 7], v = valor(d.cod, ind, anio), at = estado.reg !== "todas" && d.region !== estado.reg;
      const col = esc_.f(v), noche = document.documentElement.dataset.theme === "dark";
      const fuerte = /seq-[4-6]|div-n3|div-p3/.test(col), tc = noche ? (fuerte ? "fill:#111;" : "fill:#fff;") : (fuerte ? "fill:#fff;" : "");
      return `<g><rect class="dep ${d.cod === SEL ? "sel" : ""} ${at ? "atenuado" : ""}" data-cod="${d.cod}" x="${5 + x * c}" y="${5 + y * c}" width="${c - 4}" height="${c - 4}" rx="6" fill="${esc_.f(v)}"/>` +
        `<text x="${5 + x * c + (c - 4) / 2}" y="${5 + y * c + c / 2 - 2}" text-anchor="middle" class="etq-v" style="${tc}font-size:9.5px;pointer-events:none">${esc(d.nombre.slice(0, 10))}</text>` +
        `<text x="${5 + x * c + (c - 4) / 2}" y="${5 + y * c + c / 2 + 12}" text-anchor="middle" class="etq-v" style="${tc}font-weight:500;pointer-events:none">${nf(v)}</text></g>`;
    }).join("") + "</svg>";
  }
  el.innerHTML = s;
  el.querySelectorAll(".dep").forEach(p => {
    const cod = +p.dataset.cod;
    p.addEventListener("mousemove", e => mostrar(e, tipDep(cod))); p.addEventListener("mouseleave", ocultar);
    p.addEventListener("click", () => seleccionar(cod));
  });
}
function seleccionar(cod) { SEL = cod; territorio(); }
function perfil() {
  const d = DEP[SEL];
  if (!d) { $("#perfil").innerHTML = `<p class="vacio">${t("sel_dep")}</p>`; return; }
  const rk = k => 1 + D.deptos.filter(x => x[k] > d[k]).length;
  const fila = (et, v, n, u = "") => `<dt>${et}</dt><dd>${nf(v)}${u}</dd><dd class="nac">${nf(n)}${u}</dd>`;
  $("#perfil").innerHTML = `<h2>${esc(d.nombre)} <span class="etiqueta-reg">${esc(reg(d.region))}</span></h2><p class="reg">${t("obs")} ${s1.anio}: ${ent(d.n)} · ${t("poblacion")}: ${ent(d.pob)}</p>
    <dl><dt class="encab">${t("indicador")}</dt><dd class="encab">${esc(d.nombre.slice(0, 14))}</dd><dd class="encab nac">${t("nacional")}</dd>
    ${fila(`${t("i_tgp")}, ${s0.anio}`, d.tgp0, s0.tgp)}${fila(`${t("i_tgp")}, ${s1.anio}`, d.tgp, s1.tgp)}
    ${fila(t("i_dtgp"), d.dtgp, s1.tgp - s0.tgp)}${fila(`${t("i_uso")}, ${s0.anio}`, d.uso0, s0.uso)}
    ${fila(`${t("i_uso")}, ${s1.anio}`, d.uso, s1.uso)}${fila(t("i_duso"), d.duso, s1.uso - s0.uso)}
    <dt>${t("poblacion")}</dt><dd>${ent(d.pob)}</dd><dd class="nac">${ent(D.deptos.reduce((a, x) => a + x.pob, 0))}</dd></dl>
    <p class="posicion">${t("posicion")} ${LANG === "es" ? "en participación" : "in participation"} ${s1.anio}: <b>${rk("tgp")}</b> ${t("de")} ${D.deptos.length} · ${LANG === "es" ? "en uso de TD" : "in DT use"}: <b>${rk("uso")}</b> ${t("de")} ${D.deptos.length}</p>
    <div class="comparar">${[["tgp", t("i_tgp"), "var(--s1)"], ["uso", t("i_uso"), "var(--seq-5)"]].map(([k, et, col]) =>
      `<div class="fila-dato"><span class="et">${et}, ${s1.anio}</span><span class="v">${nf(d[k])}<small>${t("nacional")}: ${nf(s1[k])}</small></span>
       <span class="barra-dato" style="position:relative"><span style="width:${d[k]}%;background:${col}"></span><i style="position:absolute;left:${s1[k]}%;top:-3px;bottom:-3px;width:2px;background:var(--texto)"></i></span></div>`).join("")}</div>`;
}
function dispersion() {
  const pts = D.deptos.map(d => ({x: d.uso, y: d.tgp, w: d.pob, d}));
  const sw = pts.reduce((a, p) => a + p.w, 0), mx = pts.reduce((a, p) => a + p.w * p.x, 0) / sw, my = pts.reduce((a, p) => a + p.w * p.y, 0) / sw;
  const sxy = pts.reduce((a, p) => a + p.w * (p.x - mx) * (p.y - my), 0), sxx = pts.reduce((a, p) => a + p.w * (p.x - mx) ** 2, 0), syy = pts.reduce((a, p) => a + p.w * (p.y - my) ** 2, 0);
  const b = sxy / sxx, a = my - b * mx, r = sxy / Math.sqrt(sxx * syy);
  $("#g-disp-n").textContent = `${t("pendiente")}: ${nf(b, 2)} ${t("pp")} · ${t("correl")}: ${nf(r, 2)} · ${s1.anio}. ${LANG === "es" ? "Tamaño del punto: mujeres de 15+ años." : "Point size: women aged 15+."}`;
  const W = ancho($("#g-disp")), H = 360, m = {t: 12, r: 20, b: 40, l: 44};
  const x0 = Math.floor(Math.min(...pts.map(p => p.x)) / 10) * 10, x1 = 100, y0 = Math.floor(Math.min(...pts.map(p => p.y)) / 5) * 5, y1 = Math.ceil(Math.max(...pts.map(p => p.y)) / 5) * 5;
  const sx = lin(x0, x1, m.l, W - m.r), sy = lin(y0, y1, H - m.b, m.t), rr = w => 3 + 13 * Math.sqrt(w / Math.max(...pts.map(p => p.w)));
  let s = svgAbre(W, H, "img", t("g_disp"));
  s += `<g class="reja">${marcas(y0, y1).map(v => `<line x1="${m.l}" x2="${W - m.r}" y1="${sy(v)}" y2="${sy(v)}"/>`).join("")}</g>`;
  s += `<g class="eje">${marcas(y0, y1).map(v => `<text x="${m.l - 6}" y="${sy(v) + 4}" text-anchor="end">${v}</text>`).join("")}${marcas(x0, x1).map(v => `<text x="${sx(v)}" y="${H - 22}" text-anchor="middle">${v}</text>`).join("")}
    <text x="${(m.l + W - m.r) / 2}" y="${H - 4}" text-anchor="middle">${t("disp_x")}</text><text transform="translate(12 ${(m.t + H - m.b) / 2}) rotate(-90)" text-anchor="middle">${t("disp_y")}</text></g>`;
  s += `<line x1="${sx(x0)}" y1="${sy(a + b * x0)}" x2="${sx(x1)}" y2="${sy(a + b * x1)}" stroke="var(--texto-3)" stroke-dasharray="5 4"/>`;
  pts.sort((p, q) => q.w - p.w).forEach(p => {
    const sel = p.d.cod === SEL, at = estado.reg !== "todas" && p.d.region !== estado.reg;
    s += `<circle class="pt" data-cod="${p.d.cod}" cx="${sx(p.x)}" cy="${sy(p.y)}" r="${rr(p.w)}" fill="${sel ? "var(--s2)" : "var(--s1)"}" fill-opacity="${at ? 0.15 : sel ? 0.95 : 0.55}" stroke="var(--superficie)" stroke-width="1.5" style="cursor:pointer"/>`;
  });
  const lab = [SEL, 11, 99, 97, 27].filter((c, i, A) => DEP[c] && A.indexOf(c) === i);
  lab.forEach(c => { const p = pts.find(q => q.d.cod === c); s += `<text class="${c === SEL ? "etq-v" : "etq-f"}" x="${sx(p.x) + rr(p.w) + 4}" y="${sy(p.y) + 4}">${esc(p.d.nombre)}</text>`; });
  $("#g-disp").innerHTML = s + "</svg>";
  $("#g-disp").querySelectorAll(".pt").forEach(c => {
    const d = DEP[+c.dataset.cod];
    c.addEventListener("mousemove", e => mostrar(e, `<b>${esc(d.nombre)}</b><br>${t("disp_x")}: ${nf(d.uso)}<br>${t("disp_y")}: ${nf(d.tgp)}`));
    c.addEventListener("mouseleave", ocultar); c.addEventListener("click", () => seleccionar(d.cod));
  });
  $("#t-moran").innerHTML = `<table><thead><tr><th>${t("m_ind")}</th><th>${t("m_i")}</th><th>E[I]</th><th>${t("m_p")}</th></tr></thead><tbody>` +
    D.moran.map(r => `<tr><td>${esc(traducir(r.indicador))}</td><td>${nf(r.I, 3)}</td><td>${nf(r.EI, 3)}</td><td>${pv(r.p)}</td></tr>`).join("") + `</tbody></table>
    <p class="nota">${LANG === "es" ? "32 departamentos con frontera terrestre (sin San Andrés); matriz de contigüidad." : "32 departments with land borders (excluding San Andrés); contiguity matrix."}</p>`;
}
const TRAD = {"Participación laboral femenina, 2024": "Female labor force participation, 2024", "Uso de TD, 2024": "DT use, 2024",
  "Cambio en participación, 2019-2024": "Change in participation, 2019–2024", "Cambio en uso de TD, 2019-2024": "Change in DT use, 2019–2024"};
const traducir = s => LANG === "en" ? (TRAD[s] || s) : s;
function tablaDeptos() {
  const cols = [["nombre", t("depto")], ["region", t("region")], ["tgp0", `TGP ${s0.anio}`], ["tgp", `TGP ${s1.anio}`], ["dtgp", "Δ TGP"],
    ["uso0", `TD ${s0.anio}`], ["uso", `TD ${s1.anio}`], ["duso", "Δ TD"], ["pob", t("poblacion")], ["n", "n"]];
  const f = norm(estado.filtro), o = estado.orden;
  const filas = D.deptos.filter(d => !f || norm(d.nombre).includes(f) || norm(d.region).includes(f))
    .slice().sort((a, b) => (typeof a[o.k] === "string" ? a[o.k].localeCompare(b[o.k]) : a[o.k] - b[o.k]) * (o.asc ? 1 : -1));
  $("#t-dep").innerHTML = `<table><thead><tr>${cols.map(([k, et]) => `<th class="ordenable" data-k="${k}">${et}${o.k === k ? (o.asc ? " ▲" : " ▼") : ""}</th>`).join("")}</tr></thead><tbody>` +
    filas.map(d => `<tr class="${d.cod === SEL ? "sel" : ""}" data-cod="${d.cod}">${cols.map(([k]) => `<td>${k === "nombre" ? esc(d.nombre) : k === "region" ? esc(reg(d.region)) : k === "pob" || k === "n" ? ent(d[k]) : nf(d[k])}</td>`).join("")}</tr>`).join("") +
    `<tr><td><b>${t("nacional")}</b></td><td></td><td>${nf(s0.tgp)}</td><td>${nf(s1.tgp)}</td><td>${nf(s1.tgp - s0.tgp)}</td><td>${nf(s0.uso)}</td><td>${nf(s1.uso)}</td><td>${nf(s1.uso - s0.uso)}</td><td>${ent(D.deptos.reduce((a, x) => a + x.pob, 0))}</td><td>${ent(D.meta.n)}</td></tr></tbody></table>`;
  $$("#t-dep th").forEach(th => th.addEventListener("click", () => { const k = th.dataset.k; estado.orden = {k, asc: o.k === k ? !o.asc : k === "nombre" || k === "region"}; tablaDeptos(); }));
  $$("#t-dep tbody tr[data-cod]").forEach(tr => tr.addEventListener("click", () => { seleccionar(+tr.dataset.cod); $("#mapa").scrollIntoView({behavior: "smooth", block: "center"}); }));
}

/* ------------------------------------------------------------------ brechas */
const TV = {"Participa en la fuerza laboral (%)": "Participates in the labor force (%)", "Educación: primaria o menos (%)": "Education: primary or less (%)",
  "Educación: secundaria (%)": "Education: lower secondary (%)", "Educación: media (%)": "Education: upper secondary (%)", "Educación: superior (%)": "Education: higher (%)",
  "Con cargas de cuidado (%)": "With care burdens (%)", "Reside en cabecera (%)": "Lives in a municipal seat (%)",
  "H1. TD (Modelo 1)": "H1. DT (Model 1)", "TD (Modelo 2, promedio)": "DT (Model 2, average)", "TD | sin cargas de cuidado": "DT | without care burdens",
  "TD | con cargas de cuidado": "DT | with care burdens", "TD | fuera de pandemia": "DT | outside the pandemic", "TD | pandemia (2020-2021)": "DT | pandemic (2020–2021)",
  "H2. Diferencia: con - sin cargas": "H2. Difference: with − without care burdens", "H3. Diferencia: pandemia - resto": "H3. Difference: pandemic − rest"};
const tv = s => LANG === "en" ? (TV[s] || s) : s.replace(" - ", " − ");
function brechas() {
  const filas = D.descriptivos.filter(r => /%/.test(r.variable) && r.usan != null);
  const W = ancho($("#g-perfil")), alto = 40, m = {t: 26, r: 60, b: 26, l: Math.min(250, W * 0.42)}, H = m.t + m.b + filas.length * alto, sx = lin(0, 100, m.l, W - m.r);
  let s = svgAbre(W, H, "img", t("g_perfil")) + `<g class="reja">${[0, 25, 50, 75, 100].map(v => `<line y1="${m.t}" y2="${H - m.b}" x1="${sx(v)}" x2="${sx(v)}"/>`).join("")}</g>
    <g class="eje">${[0, 25, 50, 75, 100].map(v => `<text y="${H - 8}" x="${sx(v)}" text-anchor="middle">${v}</text>`).join("")}</g>`;
  filas.forEach((r, i) => {
    const y = m.t + i * alto + alto / 2;
    s += `<g class="fila" data-i="${i}"><rect x="0" y="${y - alto / 2}" width="${W}" height="${alto}" fill="transparent"/><text class="etq-f" x="${m.l - 10}" y="${y + 4}" text-anchor="end">${esc(tv(r.variable))}</text>
      <line x1="${sx(r.usan)}" x2="${sx(r.no_usan)}" y1="${y}" y2="${y}" stroke="var(--borde-fuerte)" stroke-width="3"/>
      <circle cx="${sx(r.no_usan)}" cy="${y}" r="6" fill="var(--s2)" stroke="var(--superficie)" stroke-width="2"/><circle cx="${sx(r.usan)}" cy="${y}" r="6" fill="var(--s1)" stroke="var(--superficie)" stroke-width="2"/>
      <text class="etq-v" x="${W - m.r + 8}" y="${y + 4}">${r.dif > 0 ? "+" : ""}${nf(r.dif)}</text></g>`;
  });
  $("#g-perfil").innerHTML = `<div class="leyenda"><span><i class="punto" style="background:var(--s1)"></i>${t("usuarias")}</span><span><i class="punto" style="background:var(--s2)"></i>${t("no_usuarias")}</span></div>` + s + "</svg>";
  $("#g-perfil").querySelectorAll(".fila").forEach(g => { const r = filas[+g.dataset.i];
    g.addEventListener("mousemove", e => mostrar(e, `<b>${esc(tv(r.variable))}</b><br><span class="sw" style="background:var(--s1)"></span>${t("usuarias")}: ${nf(r.usan)}<br><span class="sw" style="background:var(--s2)"></span>${t("no_usuarias")}: ${nf(r.no_usan)}<br>${t("dif")}: ${nf(r.dif)} ${t("pp")} · p ${pv(r.p)}`));
    g.addEventListener("mouseleave", ocultar); });
  const ame = D.ame.filter(r => !/Diferencia/.test(r.efecto));
  grafBosque($("#g-ame"), ame.map((r, i) => ({label: tv(r.efecto), est: r.est, li: r.li, ls: r.ls, p: r.p, n: r.n, sep: i === 2 || i === 4,
    color: /pandemia/.test(r.efecto) ? "var(--s3)" : /cargas/.test(r.efecto) ? "var(--s2)" : "var(--s1)"})), {ref: PRIN.est, izq: 230});
  $("#ame-dif").innerHTML = D.ame.filter(r => /Diferencia/.test(r.efecto)).map(r => `<div class="mini"><div class="et">${esc(tv(r.efecto))}</div><div class="val">${nf(r.est)} ${t("pp")}</div><div class="det">${t("ic")}: ${ic(r.li, r.ls)} · p = ${pv(r.p)} · ${r.p < 0.05 ? t("sig") : t("nosig")}</div></div>`).join("");
  const h = (D.cuaderno || {}).heterogeneidad;
  if (h && h.length) {
    const etq = e => { const c = e.replace(/^EMP uso_digital \| /, ""), v = c.split(" = ")[1] || c;
      if (/^urbana/.test(c)) return /^1/.test(v) ? (LANG === "es" ? "Cabecera" : "Municipal seat") : "Rural";
      if (/^cargas/.test(c)) return /^1/.test(v) ? (LANG === "es" ? "Con cargas de cuidado" : "With care burdens") : (LANG === "es" ? "Sin cargas de cuidado" : "Without care burdens");
      if (/^educacion/.test(c)) return v.replace(/^\d /, "");
      return LANG === "es" ? v : (NOMBRE_EN[v] || v); };
    const f2 = h.map(r => ({label: etq(r.estimando),
      est: r.est, li: r.li, ls: r.ls, p: r.p, n: r.n, color: /region/.test(r.estimando) ? "var(--s3)" : /educacion/.test(r.estimando) ? "var(--s1)" : "var(--s2)"}));
    $("#het-cuaderno").innerHTML = `<header><h2>${t("het_t")}</h2><p class="nota">${t("g_ame_n")}</p></header><div id="g-het" class="grafico"></div>`;
    grafBosque($("#g-het"), f2, {ref: PRIN.est, izq: 230});
  } else $("#het-cuaderno").innerHTML = `<header><h2>${t("het_t")}</h2></header><p class="nota">${t("het_p")}</p>`;
}

/* ------------------------------------------------------------------ métodos */
const TR = {"(1) Logit ponderado: principal": "(1) Weighted logit: main", "(2) Probit ponderado": "(2) Weighted probit", "(3) Probabilidad lineal (MPL)": "(3) Linear probability (LPM)",
  "(4) Logit sin factor de expansión": "(4) Logit without expansion factor", "(5) Logit, mujeres de 25 a 54 años": "(5) Logit, women aged 25 to 54", "(6) Logit sin 2020-2021": "(6) Logit without 2020–2021",
  "(7) Logit + tendencias por departamento": "(7) Logit + department trends", "(8) Función de control: logit 2SRI": "(8) Control function: logit 2SRI", "(9) Función de control: MC2E (MPL)": "(9) 2SLS (LPM)"};
function metodos() {
  const extra = ((D.cuaderno || {}).metodos || []).filter(r => r.metodo === "M2 AIPW" && /^AT[ET] uso_digital$/.test(r.estimando));
  const filas = D.robustez.map((r, i) => ({label: LANG === "en" ? (TR[r.esp] || r.esp) : r.esp.replace("(9) Función de control: MC2E (MPL)", "(9) MC2E (MPL)"), est: r.est, li: r.li, ls: r.ls, p: r.p, n: r.n,
    sep: i === 7, color: /Función|MC2E/.test(r.esp) ? "var(--s-gris)" : "var(--s1)"}));
  extra.forEach((r, i) => filas.splice(7 + i, 0, {label: `AIPW · ${r.estimando.slice(0, 3)}`, est: r.est, li: r.li, ls: r.ls, p: r.p, n: r.n, color: "var(--s3)", sep: i === 0}));
  grafBosque($("#g-rob"), filas, {ref: PRIN.est});
  const ate = extra.find(r => r.estimando.startsWith("ATE")), mc = ROB["(9) Función de control: MC2E (MPL)"], cf = ROB["(8) Función de control: logit 2SRI"];
  $("#enfoques").innerHTML = `<div class="enfoque"><h3>${t("e1")}</h3><p>${t("e1d")}</p><div class="cifra">${nf(PRIN.est)} ${t("pp")} <small class="nota">[${ic(PRIN.li, PRIN.ls)}]</small></div></div>
    <div class="enfoque e2"><h3>${t("e2")}</h3><p>${t("e2d")}</p>${D.territorial ? `<div class="cifra">${nf(D.territorial.niveles_2024.b, 2)} · ${nf(D.territorial.diferencias.b, 2)} <small class="nota">[${nf(D.territorial.diferencias.li, 2)} ${LANG === "es" ? "a" : "to"} ${nf(D.territorial.diferencias.ls, 2)}]</small></div><p class="nota">${t("e2p")}</p>` : ""}${ate ? `<p class="nota">AIPW (ATE): ${nf(ate.est)} ${t("pp")} [${ic(ate.li, ate.ls)}]</p>` : ""}</div>
    <div class="enfoque e3"><h3>${t("e3")}</h3><p>${t("e3d")}</p><div class="cifra">${LANG === "es" ? "MC2E" : "2SLS"} ${nf(mc.est)} <small class="nota">[${ic(mc.li, mc.ls)}]</small> · FC ${nf(cf.est)}</div>
    <p class="nota">F = ${ent(IV["Primera etapa: estadístico F (robusto, 1 instrumento)"])} · p ${LANG === "es" ? "exogeneidad" : "exogeneity"} = ${pv(IV["Segunda etapa logit: valor p de v̂ (prueba de exogeneidad)"])}</p></div>`;
  const dg = Object.fromEntries(D.diagnosticos.map(r => [r.k, r.v]));
  const vifmax = Math.max(...D.vif.map(r => r.v));
  const mini = [["AUC", nf(dg["AUC Modelo 1"], 3), LANG === "es" ? "Discriminación" : "Discrimination"], ["Brier", nf(dg["Puntaje de Brier (Modelo 2)"], 3), LANG === "es" ? "Error cuadrático de la probabilidad" : "Probability squared error"],
    ["Hosmer-Lemeshow", ent(dg["Hosmer-Lemeshow χ² (8 gl)"]), `χ² (8 g.l.) · p ${pv(dg["Hosmer-Lemeshow valor p"])}`], ["Linktest xb²", nf(dg["Linktest: coef. xb²"], 3), `p ${pv(dg["Linktest: valor p xb²"])}`],
    [LANG === "es" ? "VIF máximo" : "Max VIF", nf(vifmax, 2), LANG === "es" ? "Colinealidad baja" : "Low collinearity"], [LANG === "es" ? "F primera etapa" : "First-stage F", ent(IV["Primera etapa: estadístico F (robusto, 1 instrumento)"]), LANG === "es" ? "Instrumento relevante" : "Relevant instrument"]];
  $("#diag").innerHTML = mini.map(([a, b, c]) => `<div class="mini"><div class="et">${a}</div><div class="val">${b}</div><div class="det">${c}</div></div>`).join("") +
    `<p class="nota" style="grid-column:1/-1">${LANG === "es" ? "Con más de medio millón de observaciones, Hosmer-Lemeshow y el linktest detectan desviaciones pequeñas; por eso se contrastan probit y modelo lineal." : "With more than half a million observations, Hosmer-Lemeshow and the linktest detect small deviations; probit and linear models are therefore used as checks."}</p>`;
  $("#t-coef").innerHTML = `<table><thead><tr><th></th><th>${LANG === "es" ? "(1) Base: H1" : "(1) Base: H1"}</th><th>${LANG === "es" ? "(2) Interacciones" : "(2) Interactions"}</th></tr></thead><tbody>` +
    D.coeficientes.map(c => `<tr><td>${esc(c.var)}</td><td>${esc(dec(c.m1))}${c.m1_ee ? `<br><span class="nota">${esc(dec(c.m1_ee))}</span>` : ""}</td><td>${esc(dec(c.m2))}${c.m2_ee ? `<br><span class="nota">${esc(dec(c.m2_ee))}</span>` : ""}</td></tr>`).join("") + "</tbody></table>";
}

/* ------------------------------------------------------------------ simulador */
const coefTD = D.coeficientes.find(c => /tecnolog/i.test(c.var)) || {};
const BETA = parseFloat(String(coefTD.m1 || "0.3787").replace(/[*]/g, "")), SE = parseFloat(String(coefTD.m1_ee || "(0.0353)").replace(/[()]/g, ""));
const L = z => 1 / (1 + Math.exp(-z)), logit = p => Math.log(p / (1 - p));
const dP = (p, b) => L(logit(p) + b) - p;
function simulador(inicio) {
  if (inicio) {
    $("#s-dep").innerHTML = `<option value="0">${t("nacional")}</option>` + D.deptos.slice().sort((a, b) => a.nombre.localeCompare(b.nombre)).map(d => `<option value="${d.cod}" ${d.cod === 52 ? "selected" : ""}>${esc(d.nombre)}</option>`).join("");
    $("#s-p0").value = s1.tgp_no;
    ["#s-dep", "#s-p0", "#s-ad"].forEach(s => $(s).addEventListener("input", () => simulador()));
  }
  const cod = +$("#s-dep").value, p0 = +$("#s-p0").value / 100, ad = +$("#s-ad").value / 100;
  $("#s-p0-v").textContent = pct(p0 * 100); $("#s-ad-v").textContent = pct(ad * 100, 0);
  const d = DEP[cod], pob = d ? d.pob : D.deptos.reduce((a, x) => a + x.pob, 0), uso = d ? d.uso : s1.uso;
  const nu = pob * (1 - uso / 100) * ad, dc = dP(p0, BETA), dlo = dP(p0, BETA - 1.96 * SE), dhi = dP(p0, BETA + 1.96 * SE);
  $("#s-res").innerHTML = [[t("s_dp"), `${nf(dc * 100)} ${t("pp")}`, `${t("ic")}: ${ic(dlo * 100, dhi * 100)}`], [t("s_or"), nf(Math.exp(BETA), 2), `β = ${nf(BETA, 4)} (${nf(SE, 4)})`],
    [t("s_nu"), ent(nu), `${d ? esc(d.nombre) : t("nacional")} · ${s1.anio}`], [t("s_pa"), ent(nu * dc), `${t("ic")}: ${ent(nu * dlo)} – ${ent(nu * dhi)}`]]
    .map(([a, b, c]) => `<div class="mini"><div class="et">${a}</div><div class="val">${b}</div><div class="det">${c}</div></div>`).join("");
  const W = ancho($("#g-sim")), H = 280, m = {t: 12, r: 20, b: 36, l: 44}, ps = Array.from({length: 99}, (_, i) => (i + 1) / 100);
  const ymax = Math.ceil(Math.max(...ps.map(p => dP(p, BETA + 1.96 * SE))) * 100 + 1);
  const sx = lin(0, 100, m.l, W - m.r), sy = lin(0, ymax, H - m.b, m.t);
  const camino = b => ps.map((p, i) => `${i ? "L" : "M"}${sx(p * 100)},${sy(dP(p, b) * 100)}`).join("");
  let s = svgAbre(W, H, "img", t("sim_curva")) + `<g class="reja">${marcas(0, ymax, 4).map(v => `<line x1="${m.l}" x2="${W - m.r}" y1="${sy(v)}" y2="${sy(v)}"/>`).join("")}</g>
   <g class="eje">${marcas(0, ymax, 4).map(v => `<text x="${m.l - 6}" y="${sy(v) + 4}" text-anchor="end">${nf(v, 0)}</text>`).join("")}${[0, 20, 40, 60, 80, 100].map(v => `<text x="${sx(v)}" y="${H - 18}" text-anchor="middle">${v}</text>`).join("")}
   <text x="${(m.l + W - m.r) / 2}" y="${H - 2}" text-anchor="middle">${t("s_base")} (%)</text></g>
   <path d="${camino(BETA + 1.96 * SE)}${ps.slice().reverse().map(p => `L${sx(p * 100)},${sy(dP(p, BETA - 1.96 * SE) * 100)}`).join("")}Z" fill="var(--s1)" fill-opacity=".15"/>
   <path d="${camino(BETA)}" fill="none" stroke="var(--s1)" stroke-width="2"/>
   <line x1="${sx(p0 * 100)}" x2="${sx(p0 * 100)}" y1="${m.t}" y2="${H - m.b}" class="cruz"/>
   <circle cx="${sx(p0 * 100)}" cy="${sy(dc * 100)}" r="6" fill="var(--s2)" stroke="var(--superficie)" stroke-width="2"/>
   <text class="etq-v" x="${sx(p0 * 100) + 10}" y="${sy(dc * 100) - 8}">${nf(dc * 100)} ${t("pp")}</text></svg>`;
  $("#g-sim").innerHTML = s;
}

/* ------------------------------------------------------------------ asistente de consulta (RAG híbrido)
   1. Recuperación: BM25 sobre los pasajes del corpus, con expansión de sinónimos y refuerzo del título de sección.
   2. Interpretación: identifica el tema de la pregunta (efecto, brecha, pandemia, cuidado, territorio, instrumento…)
      y las entidades (departamentos y regiones).
   3. Respuesta: para los temas del estudio, redacta con plantillas que leen las cifras de data/ (no inventa nada);
      si la pregunta no encaja en un tema, responde con las oraciones consecutivas más pertinentes del mejor pasaje.
   4. Evidencia: cita los pasajes que respaldan la respuesta y propone preguntas de seguimiento. */
const VACIAS = new Set(("de la que el en y a los las del se por un una con no su para es al lo como mas pero sus le ya o este si porque esta entre cuando muy sin sobre tambien me hasta hay donde quien desde todo nos durante todos uno les ni contra otros ese eso ante ellos e esto mi antes algunos unos yo otro otras otra tanto esa estos mucho quienes nada muchos cual poco ella estar estas algunas algo nosotros cuales como fue son ha han ser cual que " +
  "the of and to in is that for on with as by this are from be an at which their was what how does do did it its or not were has have had can could will would there these those into than then they them so such about").split(" "));
const raiz = w => w.length > 5 ? w.replace(/(aciones|acion|mente|idades|idad|ciones|cion|ismo|ista|ando|iendo|ados|adas|ado|ada|ing|edly|ed|es|s)$/, "") : w.length > 3 ? w.replace(/s$/, "") : w;
const sinTilde = s => String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const tok = s => (sinTilde(s).match(/[a-z0-9ñ]+/g) || []).filter(w => !VACIAS.has(w) && w.length > 1).map(raiz);
const SINON = [["td", "tecnologia", "digital", "internet", "celular", "smartphone", "dt"], ["participacion", "tgp", "laboral", "fuerza", "participation", "labor"],
  ["brecha", "diferencia", "gap"], ["pandemia", "covid", "pandemic", "2020"], ["cuidado", "carga", "hijo", "care", "burden"],
  ["instrumento", "instrumental", "mc2e", "2sls", "exogeneidad", "exogeneity", "endogeneidad", "control"], ["territorial", "departamento", "department", "region", "diferencia"]]
  .map(g => g.map(raiz));
const IDX = C.map(p => { const tf = {}; const ws = tok(p.sec + " " + p.sec + " " + p.text); ws.forEach(w => tf[w] = (tf[w] || 0) + 1); return {tf, len: ws.length}; });
function bm25(q, lang, k = 4) {
  const ids = C.map((p, i) => i).filter(i => lang === "todos" || C[i].lang === lang);
  const N = ids.length, avg = ids.reduce((a, i) => a + IDX[i].len, 0) / (N || 1);
  const base = [...new Set(tok(q))], peso = Object.fromEntries(base.map(w => [w, 1]));
  base.forEach(w => SINON.forEach(g => { if (g.includes(w)) g.forEach(v => { if (!(v in peso)) peso[v] = 0.35; }); }));
  const qs = Object.keys(peso);
  const df = Object.fromEntries(qs.map(w => [w, ids.filter(i => IDX[i].tf[w]).length]));
  const idf = w => Math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5));
  const res = ids.map(i => ({i, s: qs.reduce((a, w) => { const f = IDX[i].tf[w] || 0; return a + (f ? peso[w] * idf(w) * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * IDX[i].len / avg)) : 0); }, 0)}))
    .filter(r => r.s > 0).sort((a, b) => b.s - a.s);
  // un pasaje por sección y documento, para no repetir el mismo contenido
  const vistos = new Set(), out = [];
  for (const r of res) { const c = C[r.i].doc.replace(/_(es|en)$/, "") + "|" + C[r.i].sec; if (vistos.has(c)) continue; vistos.add(c); out.push(r); if (out.length >= k) break; }
  return {qs: base, idf, res: out};
}
const oraciones = txt => txt.split(/(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿(])/).filter(o => o.split(" ").length >= 5);
function mejorVentana(txt, qs, idf, n = 2) {
  const os = oraciones(txt); if (!os.length) return txt;
  let mejor = 0, pm = -1;
  for (let i = 0; i < os.length; i++) {
    const ws = new Set(tok(os.slice(i, i + n).join(" "))), sc = qs.reduce((a, w) => a + (ws.has(w) ? idf(w) : 0), 0);
    if (sc > pm) { pm = sc; mejor = i; }
  }
  return os.slice(mejor, mejor + n).join(" ");
}
function resaltar(txt, qs) {
  return esc(txt).replace(/[A-Za-zÀ-ÿñÑ0-9]+/g, w => qs.includes(raiz(sinTilde(w))) ? `<mark>${w}</mark>` : w);
}

/* --- entidades */
const palabras = s_ => " " + sinTilde(s_).replace(/[^a-z0-9]+/g, " ").trim() + " ";
const ALIAS = {"bogota": 11, "san andres": 88, "guajira": 44, "valle": 76, "norte de santander": 54};
function departamentos(q) {
  const nombres = {};
  D.deptos.forEach(d => { nombres[palabras(d.nombre).trim()] = d.cod; });
  Object.assign(nombres, ALIAS);
  let resto = palabras(q); const out = [];
  Object.keys(nombres).sort((a, b) => b.length - a.length).forEach(k => {
    if (resto.includes(" " + k + " ")) { resto = resto.split(" " + k + " ").join(" # "); if (!out.includes(nombres[k])) out.push(nombres[k]); }
  });
  return out.filter(c => DEP[c]);
}
const REG_Q = {"Pacífica": /pacific/, "Caribe": /caribe|caribbean/, "Oriental": /oriental|eastern/, "Central": /region central|central region/, "Orinoquía-Amazonía": /orinoqu|amazon/};
const region = q => { const s_ = sinTilde(q); return Object.keys(REG_Q).find(r => REG_Q[r].test(s_)) || null; };

/* --- temas */
const TEMAS = [
  {id: "hipotesis", re: /hipotesis|hypothes|\bh1\b.*\bh2\b|se confirma|confirm/},
  {id: "pandemia", re: /pandemi|covid|confinamiento|lockdown|\bh3\b/},
  {id: "cuidado", re: /cuidado|hijo|nin[oa]s|care|children|carga|\bh2\b/},
  {id: "instrumento", re: /instrument|mc2e|2sls|funcion de control|control function|exogen|endogen|causal|enfoque 3|approach 3|causalidad inversa|reverse causal/},
  {id: "territorial", re: /territori|primeras diferencias|first diff|niveles|entre departamentos|across departments|enfoque 2|approach 2|moran|espacial|spatial|falacia ecologica|ecological/},
  {id: "brecha", re: /brecha|gap|diferencia bruta|raw|usuarias y no usuarias|users and non|perfil/},
  {id: "robustez", re: /robust|probit|lineal|linear|especificacion|specification|sensib|tendencias por departamento/},
  {id: "metodos", re: /metodo|enfoques|metodolog|approaches|methods|compar|confront|tres enfoques|three approaches/},
  {id: "efecto", re: /efecto|asociacion|impacto|cuanto aumenta|aumenta la probabilidad|logit|\bh1\b|marginal|effect|association|impact|how much/},
  {id: "evolucion", re: /evolu|tendencia|serie|cambi[oó]|2019|2024|creci|aument|trend|change|over time|descompos|decompos|adopcion|adoption/},
  {id: "diagnostico", re: /diagnost|auc|ajuste|calibra|brier|hosmer|vif|bondad|goodness|\bfit\b/},
  {id: "conclusion", re: /conclu|politic|recomend|implica|policy|recommend|implication|que hacer|what should/},
  {id: "datos", re: /dato|muestra|fuente|ecv|encuesta|variable|defin|sample|survey|\bdata\b|source|observaciones|quien(es)? estudi|que es td|que son las td|what is dt/},
  {id: "producto", re: /\brag\b|observatorio|asistente|herramienta|cuaderno|notebook|codigo|replica|reproduc|tool|dashboard|simulador/},
  {id: "autores", re: /autor|quien(es)? (hizo|hicieron|escribi)|universidad|author|who wrote|who made/},
];
function tema(q) {
  const s_ = sinTilde(q);
  const hits = TEMAS.filter(tm => tm.re.test(s_)).map(tm => tm.id);
  return {principal: hits[0] || null, otros: hits.slice(1)};
}

/* --- plantillas de respuesta (todas las cifras salen de D) */
const IVV = k => IV[k];
const TERR = D.territorial || {};
const AMEk = Object.fromEntries(D.ame.map(r => [r.efecto, r]));
const tx = (es, en) => LANG === "es" ? es : en;
const verbo = (v, f = "f") => Math.abs(v) < 0.5 ? tx("se mantuvo estable", "remained stable") : v > 0 ? tx("aumentó", "increased") : tx(f === "f" ? "disminuyó" : "disminuyó", "decreased");
const cambio = v => Math.abs(v) < 0.5 ? tx(`(variación de ${nf(v)} p.p.)`, `(change of ${nf(v)} pp)`) : tx(`${nf(Math.abs(v))} p.p.`, `${nf(Math.abs(v))} pp`);
const trayecto = (v, a, b) => Math.abs(v) < 0.5 ? tx(`se mantuvo estable (${pct(a)} en ${s0.anio} y ${pct(b)} en ${s1.anio})`, `remained stable (${pct(a)} in ${s0.anio} and ${pct(b)} in ${s1.anio})`)
  : tx(`${v > 0 ? "aumentó" : "disminuyó"} ${nf(Math.abs(v))} p.p. (de ${pct(a)} a ${pct(b)})`, `${v > 0 ? "increased" : "decreased"} ${nf(Math.abs(v))} pp (from ${pct(a)} to ${pct(b)})`);
const rango = (k, d) => 1 + D.deptos.filter(x => x[k] > d[k]).length;
function respDepto(cods) {
  if (cods.length > 1) {
    const ds = cods.slice(0, 4).map(c => DEP[c]);
    return {tema: tx("Comparación territorial", "Territorial comparison"), titulo: ds.map(d => d.nombre).join(" · "),
      lead: tx(`En ${s1.anio}, ${ds.map(d => `${d.nombre} tenía una participación de ${pct(d.tgp)} y un uso de TD de ${pct(d.uso)}`).join("; ")}. El total nacional fue de ${pct(s1.tgp)} y ${pct(s1.uso)}.`,
               `In ${s1.anio}, ${ds.map(d => `${d.nombre} had a participation rate of ${pct(d.tgp)} and DT use of ${pct(d.uso)}`).join("; ")}. The national total was ${pct(s1.tgp)} and ${pct(s1.uso)}.`),
      puntos: ds.map(d => tx(`${d.nombre}: entre ${s0.anio} y ${s1.anio}, la participación ${trayecto(d.dtgp, d.tgp0, d.tgp)} y el uso de TD ${trayecto(d.duso, d.uso0, d.uso)}; puesto ${rango("tgp", d)} de 33 en participación.`,
        `${d.nombre}: between ${s0.anio} and ${s1.anio}, participation ${trayecto(d.dtgp, d.tgp0, d.tgp)} and DT use ${trayecto(d.duso, d.uso0, d.uso)}; rank ${rango("tgp", d)} of 33 in participation.`)),
      cifras: ds.flatMap(d => [{v: pct(d.tgp), et: `${d.nombre} · ${tx("participación", "participation")}`}, {v: pct(d.uso), et: `${d.nombre} · ${tx("uso de TD", "DT use")}`}]),
      consulta: ds.map(d => d.nombre).join(" ") + " departamento participación uso", consulta_en: ds.map(d => d.nombre).join(" ") + " department participation use", sig: [tx("¿Qué muestra el análisis territorial?", "What does the territorial analysis show?")], ir: "#territorio"};
  }
  const d = DEP[cods[0]], fd = TERR.diferencias;
  const peq = d.n < 3000;
  return {tema: tx("Departamento", "Department"), titulo: tx(`${d.nombre}: participación laboral femenina y uso de TD`, `${d.nombre}: female labor force participation and DT use`),
    lead: tx(`En ${s1.anio}, la participación laboral de las mujeres de ${d.nombre} fue de ${pct(d.tgp)} y su uso de TD de ${pct(d.uso)}, frente a ${pct(s1.tgp)} y ${pct(s1.uso)} en el total nacional.`,
             `In ${s1.anio}, female labor force participation in ${d.nombre} was ${pct(d.tgp)} and DT use ${pct(d.uso)}, compared with ${pct(s1.tgp)} and ${pct(s1.uso)} nationally.`),
    puntos: [
      tx(`Entre ${s0.anio} y ${s1.anio}, la participación ${trayecto(d.dtgp, d.tgp0, d.tgp)} y el uso de TD ${trayecto(d.duso, d.uso0, d.uso)}.`,
         `Between ${s0.anio} and ${s1.anio}, participation ${trayecto(d.dtgp, d.tgp0, d.tgp)} and DT use ${trayecto(d.duso, d.uso0, d.uso)}.`),
      tx(`Ocupa el puesto ${rango("tgp", d)} de 33 en participación y el ${rango("uso", d)} en uso de TD; pertenece a la región ${reg(d.region)}.`,
         `It ranks ${rango("tgp", d)} of 33 in participation and ${rango("uso", d)} in DT use; it belongs to the ${reg(d.region)} region.`),
      fd ? tx(`En el conjunto de departamentos, el aumento del uso de TD entre ${s0.anio} y ${s1.anio} no se asoció con un aumento de la participación (pendiente de ${nf(fd.b, 2)}; IC 95 %: ${nf(fd.li, 2)} a ${nf(fd.ls, 2)}).`,
              `Across departments, the increase in DT use between ${s0.anio} and ${s1.anio} was not associated with an increase in participation (slope ${nf(fd.b, 2)}; 95% CI: ${nf(fd.li, 2)} to ${nf(fd.ls, 2)}).`) : null,
    ].filter(Boolean),
    cifras: [{v: pct(d.tgp), et: tx(`Participación ${s1.anio}`, `Participation ${s1.anio}`)}, {v: pct(d.uso), et: tx(`Uso de TD ${s1.anio}`, `DT use ${s1.anio}`)},
             {v: (d.dtgp > 0 ? "+" : "") + nf(d.dtgp), et: tx("Δ participación (p.p.)", "Δ participation (pp)")}, {v: (d.duso > 0 ? "+" : "") + nf(d.duso), et: tx("Δ uso de TD (p.p.)", "Δ DT use (pp)")}],
    nota: peq ? tx(`La estimación departamental se basa en ${ent(d.n)} observaciones de ${s1.anio}; sus cambios tienen mayor margen de error.`, `The department estimate is based on ${ent(d.n)} observations in ${s1.anio}; its changes have a larger margin of error.`) : null,
    consulta: `${d.nombre} participación uso TD departamento`, consulta_en: `${d.nombre} department participation DT use`, ir: "#territorio",
    sig: [tx(`¿Cómo está la región ${reg(d.region)}?`, `How is the ${reg(d.region)} region doing?`), tx("¿Qué muestra el análisis territorial?", "What does the territorial analysis show?"), tx("¿Cuál es el efecto del uso de TD?", "What is the effect of DT use?")]};
}
function respRegion(r) {
  const ds = D.deptos.filter(d => d.region === r).sort((a, b) => b.tgp - a.tgp), sw = ds.reduce((a, d) => a + d.pob, 0);
  const tgp = ds.reduce((a, d) => a + d.pob * d.tgp, 0) / sw, uso = ds.reduce((a, d) => a + d.pob * d.uso, 0) / sw;
  return {tema: tx("Región", "Region"), titulo: tx(`Región ${reg(r)}`, `${reg(r)} region`),
    lead: tx(`En ${s1.anio}, la región ${reg(r)} (${ds.map(d => d.nombre).join(", ")}) tenía una participación laboral femenina promedio de ${pct(tgp)} y un uso de TD de ${pct(uso)}, ponderados por población; el total nacional fue de ${pct(s1.tgp)} y ${pct(s1.uso)}.`,
             `In ${s1.anio}, the ${reg(r)} region (${ds.map(d => d.nombre).join(", ")}) had average female participation of ${pct(tgp)} and DT use of ${pct(uso)}, population-weighted; the national total was ${pct(s1.tgp)} and ${pct(s1.uso)}.`),
    puntos: ds.map(d => tx(`${d.nombre}: participación ${pct(d.tgp)} (${d.dtgp >= 0 ? "+" : ""}${nf(d.dtgp)} p.p. desde ${s0.anio}); uso de TD ${pct(d.uso)} (${d.duso >= 0 ? "+" : ""}${nf(d.duso)} p.p.).`,
      `${d.nombre}: participation ${pct(d.tgp)} (${d.dtgp >= 0 ? "+" : ""}${nf(d.dtgp)} pp since ${s0.anio}); DT use ${pct(d.uso)} (${d.duso >= 0 ? "+" : ""}${nf(d.duso)} pp).`)),
    cifras: [{v: pct(tgp), et: tx("Participación regional", "Regional participation")}, {v: pct(uso), et: tx("Uso de TD regional", "Regional DT use")}],
    nota: tx("Promedios calculados con las tasas departamentales y su población de mujeres de 15 años o más.", "Averages computed from department rates and their population of women aged 15 and over."),
    consulta: `región ${r} departamentos participación`, consulta_en: `${reg(r)} region departments participation`, ir: "#territorio", sig: ds.slice(0, 2).map(d => tx(`¿Qué pasa en ${d.nombre}?`, `What happens in ${d.nombre}?`))};
}
function respTema(id) {
  const fd = TERR.diferencias || {}, n24 = TERR.niveles_2024 || {}, mc = ROB["(9) Función de control: MC2E (MPL)"] || {}, cf = ROB["(8) Función de control: logit 2SRI"] || {};
  const pan = AMEk["H3. Diferencia: pandemia - resto"] || {}, cui = AMEk["H2. Diferencia: con - sin cargas"] || {};
  const robs = D.robustez.filter(r => !/Función/.test(r.esp)), rmin = Math.min(...robs.map(r => r.est)), rmax = Math.max(...robs.map(r => r.est));
  const F = IVV("Primera etapa: estadístico F (robusto, 1 instrumento)"), pex = IVV("Segunda etapa logit: valor p de v̂ (prueba de exogeneidad)");
  const dg = Object.fromEntries(D.diagnosticos.map(r => [r.k, r.v]));
  const R_ = {
    efecto: {tema: "H1", titulo: tx("¿Cuánto se asocia el uso de TD con la participación?", "How strongly is DT use associated with participation?"),
      lead: tx(`Con controles de edad, educación, cargas de cuidado y área, y efectos fijos de departamento y año, usar TD se asocia con una probabilidad de participar ${nf(PRIN.est)} p.p. mayor (IC 95 %: ${ic(PRIN.li, PRIN.ls)}).`,
               `With controls for age, education, care burdens and area, and department and year fixed effects, using DT is associated with a ${nf(PRIN.est)} pp higher probability of participating (95% CI: ${ic(PRIN.li, PRIN.ls)}).`),
      puntos: [tx(`La brecha bruta entre usuarias y no usuarias es de ${nf(DESC.dif)} p.p.; los controles explican cerca del ${nf(100 * (1 - PRIN.est / DESC.dif), 0)} % de ella.`, `The raw gap between users and non-users is ${nf(DESC.dif)} pp; the controls account for about ${nf(100 * (1 - PRIN.est / DESC.dif), 0)}% of it.`),
               tx(`Frente a la tasa de ${pct(DESC.no_usan)} de las no usuarias, equivale a un aumento relativo de ${nf(100 * PRIN.est / DESC.no_usan, 0)} %.`, `Relative to the ${pct(DESC.no_usan)} rate of non-users, it is a relative increase of ${nf(100 * PRIN.est / DESC.no_usan, 0)}%.`),
               tx(`Se mantiene entre ${nf(rmin)} y ${nf(rmax)} p.p. en siete especificaciones (probit, modelo lineal, sin ponderar, 25–54 años, sin 2020–2021, tendencias).`, `It remains between ${nf(rmin)} and ${nf(rmax)} pp in seven specifications (probit, linear model, unweighted, ages 25–54, without 2020–2021, trends).`)],
      cifras: [{v: nf(PRIN.est) + " " + t("pp"), et: tx("Efecto marginal promedio", "Average marginal effect")}, {v: ic(PRIN.li, PRIN.ls), et: "IC 95 %"}, {v: `${nf(rmin)}–${nf(rmax)}`, et: tx("Rango en robustez", "Robustness range")}],
      nota: tx("Es una asociación condicionada: el enfoque de variables instrumentales no permite confirmar que sea causal.", "It is a conditional association: the instrumental variables approach cannot confirm that it is causal."),
      consulta: "efecto marginal promedio uso TD Modelo 1 brecha bruta controles", ir: "#metodos",
      sig: [tx("¿Es un efecto causal?", "Is it a causal effect?"), tx("¿Qué muestra el análisis territorial?", "What does the territorial analysis show?"), tx("¿Cambió durante la pandemia?", "Did it change during the pandemic?")]},
    brecha: {tema: tx("Brecha", "Gap"), titulo: tx("Brecha entre usuarias y no usuarias de TD", "Gap between DT users and non-users"),
      lead: tx(`Entre ${s0.anio} y ${s1.anio}, las usuarias de TD participaron ${nf(DESC.dif)} p.p. más que las no usuarias (${pct(DESC.usan)} frente a ${pct(DESC.no_usan)}).`, `Between ${s0.anio} and ${s1.anio}, DT users participated ${nf(DESC.dif)} pp more than non-users (${pct(DESC.usan)} versus ${pct(DESC.no_usan)}).`),
      puntos: D.descriptivos.filter(r => /superior|cabecera|cuidado/i.test(r.variable)).map(r => tx(`${r.variable.replace(" (%)", "").replace("Educación: superior", "Educación superior").replace("Con cargas de cuidado", "Cargas de cuidado").replace("Reside en cabecera", "Residencia en cabecera")}: ${pct(r.usan)} entre usuarias y ${pct(r.no_usan)} entre no usuarias.`, `${tv(r.variable).replace(" (%)", "")}: ${pct(r.usan)} among users and ${pct(r.no_usan)} among non-users.`))
        .concat([tx(`Con controles y efectos fijos, la diferencia se reduce a ${nf(PRIN.est)} p.p.: la mayor parte de la brecha refleja diferencias de composición.`, `With controls and fixed effects, the difference falls to ${nf(PRIN.est)} pp: most of the gap reflects compositional differences.`)]),
      cifras: [{v: nf(DESC.dif) + " " + t("pp"), et: tx("Brecha bruta", "Raw gap")}, {v: nf(PRIN.est) + " " + t("pp"), et: tx("Brecha condicionada", "Conditional gap")}],
      consulta: "usuarias no usuarias brecha bruta participan educación superior jóvenes", ir: "#brechas",
      sig: [tx("¿Cuánto se asocia el uso de TD con la participación?", "How strongly is DT use associated with participation?"), tx("¿Qué pasa con las cargas de cuidado?", "What about care burdens?")]},
    pandemia: {tema: "H3", titulo: tx("¿Cambió la asociación durante la pandemia?", "Did the association change during the pandemic?"),
      lead: tx(`No de forma significativa: la asociación fue de ${nf((AMEk["TD | pandemia (2020-2021)"] || {}).est)} p.p. en 2020–2021 y de ${nf((AMEk["TD | fuera de pandemia"] || {}).est)} p.p. en el resto del periodo; la diferencia de ${nf(pan.est)} p.p. tiene p = ${pv(pan.p)}.`,
               `Not significantly: the association was ${nf((AMEk["TD | pandemia (2020-2021)"] || {}).est)} pp in 2020–2021 and ${nf((AMEk["TD | fuera de pandemia"] || {}).est)} pp in the rest of the period; the ${nf(pan.est)} pp difference has p = ${pv(pan.p)}.`),
      puntos: [tx(`La participación total cayó ${nf(s0.tgp - S[1].tgp)} p.p. en 2020, de ${pct(s0.tgp)} a ${pct(S[1].tgp)}.`, `Total participation fell ${nf(s0.tgp - S[1].tgp)} pp in 2020, from ${pct(s0.tgp)} to ${pct(S[1].tgp)}.`),
               tx(`La caída afectó a usuarias (${nf(s0.tgp_usu - S[1].tgp_usu)} p.p.) y no usuarias (${nf(s0.tgp_no - S[1].tgp_no)} p.p.) con magnitudes similares.`, `The drop affected users (${nf(s0.tgp_usu - S[1].tgp_usu)} pp) and non-users (${nf(s0.tgp_no - S[1].tgp_no)} pp) with similar magnitudes.`),
               tx(`Sin 2020–2021, la asociación es de ${nf((ROB["(6) Logit sin 2020-2021"] || {}).est)} p.p., cerca de la principal. H3 no se confirma.`, `Without 2020–2021, the association is ${nf((ROB["(6) Logit sin 2020-2021"] || {}).est)} pp, close to the main one. H3 is not confirmed.`)],
      cifras: [{v: (pan.est > 0 ? "+" : "") + nf(pan.est) + " " + t("pp"), et: tx("Pandemia − resto", "Pandemic − rest")}, {v: pv(pan.p), et: tx("Valor p", "p-value")}, {v: "−" + nf(s0.tgp - S[1].tgp) + " " + t("pp"), et: tx("Caída de la participación, 2020", "Participation drop, 2020")}],
      consulta: "pandemia 2020 2021 diferencia Modelo 2 H3 participación cayó", ir: "#brechas",
      sig: [tx("¿Qué pasa con las cargas de cuidado?", "What about care burdens?"), tx("¿Cómo evolucionó la participación?", "How did participation evolve?")]},
    cuidado: {tema: "H2", titulo: tx("Cargas de cuidado y uso de TD", "Care burdens and DT use"),
      lead: tx(`La asociación es de ${nf((AMEk["TD | sin cargas de cuidado"] || {}).est)} p.p. en mujeres sin cargas de cuidado y de ${nf((AMEk["TD | con cargas de cuidado"] || {}).est)} p.p. en mujeres con cargas; la diferencia de ${nf(cui.est)} p.p. no es significativa (p = ${pv(cui.p)}).`,
               `The association is ${nf((AMEk["TD | sin cargas de cuidado"] || {}).est)} pp among women without care burdens and ${nf((AMEk["TD | con cargas de cuidado"] || {}).est)} pp among women with them; the ${nf(cui.est)} pp difference is not significant (p = ${pv(cui.p)}).`),
      puntos: [tx("Las cargas de cuidado se miden con la presencia en el hogar de otra persona menor de 6 años o de 80 años o más.", "Care burdens are measured by the presence in the household of another person under 6 or aged 80 or over."),
               tx("El marco teórico prevé dos efectos opuestos que pueden compensarse: la flexibilidad que da la tecnología y la restricción de tiempo del cuidado.", "The theoretical framework anticipates two opposite effects that may offset each other: the flexibility technology provides and the time constraint of care."),
               tx("No se observa la atenuación que plantea H2; las dimensiones de área y educación de H2 no se contrastaron.", "The attenuation posited by H2 is not observed; the area and education dimensions of H2 were not tested.")],
      cifras: [{v: nf(cui.est) + " " + t("pp"), et: tx("Con − sin cargas", "With − without")}, {v: ic(cui.li, cui.ls), et: "IC 95 %"}, {v: pv(cui.p), et: tx("Valor p", "p-value")}],
      consulta: "cargas de cuidado diferencia H2 flexibilidad restricción tiempo", ir: "#brechas",
      sig: [tx("¿Cambió durante la pandemia?", "Did it change during the pandemic?"), tx("¿Qué hipótesis se confirman?", "Which hypotheses are confirmed?")]},
    territorial: {tema: tx("Enfoque 2", "Approach 2"), titulo: tx("Evidencia territorial: niveles y cambios", "Territorial evidence: levels and changes"),
      lead: tx(`Entre departamentos, la participación es mayor donde el uso de TD es mayor (${nf(n24.b, 2)} p.p. por punto en ${s1.anio}), pero los aumentos del uso entre ${s0.anio} y ${s1.anio} no se acompañaron de aumentos de la participación (pendiente de ${nf(fd.b, 2)}; IC 95 %: ${nf(fd.li, 2)} a ${nf(fd.ls, 2)}).`,
               `Across departments, participation is higher where DT use is higher (${nf(n24.b, 2)} pp per point in ${s1.anio}), but increases in use between ${s0.anio} and ${s1.anio} were not accompanied by increases in participation (slope ${nf(fd.b, 2)}; 95% CI: ${nf(fd.li, 2)} to ${nf(fd.ls, 2)}).`),
      puntos: [tx(`Si la asociación individual (${nf(PRIN.est)} p.p.) pasara a los territorios, la pendiente sería cercana a ${nf(PRIN.est / 100, 3)}; la estimación ponderada en diferencias la rechaza.`, `If the individual association (${nf(PRIN.est)} pp) carried over to territories, the slope would be about ${nf(PRIN.est / 100, 3)}; the weighted estimate in differences rejects it.`),
               tx("La correlación en niveles refleja diferencias persistentes entre departamentos más que una relación entre los cambios del periodo.", "The correlation in levels reflects persistent differences across departments rather than a relationship between changes over the period."),
               ...D.moran.filter(m => /Cambio en participación/.test(m.indicador)).map(m => tx(`El índice de Moran detecta autocorrelación espacial en el cambio de la participación (I = ${nf(m.I, 3)}; p = ${pv(m.p)}).`, `Moran's index detects spatial autocorrelation in the change in participation (I = ${nf(m.I, 3)}; p = ${pv(m.p)}).`))],
      cifras: [{v: nf(n24.b, 2), et: tx(`Pendiente en niveles, ${s1.anio}`, `Slope in levels, ${s1.anio}`)}, {v: nf(fd.b, 2), et: tx("Pendiente en diferencias", "Slope in differences")}, {v: "33", et: tx("Departamentos", "Departments")}],
      nota: tx("Son relaciones entre agregados departamentales: no equivalen a efectos individuales (falacia ecológica).", "These are relationships between department aggregates: they are not individual effects (ecological fallacy)."),
      consulta: "enfoque 2 territorial departamentos niveles primeras diferencias pendiente", ir: "#territorio",
      sig: [tx("¿Qué pasa en Nariño?", "What happens in Nariño?"), tx("¿Es un efecto causal?", "Is it a causal effect?")]},
    instrumento: {tema: tx("Enfoque 3", "Approach 3"), titulo: tx("¿Es un efecto causal? Variables instrumentales", "Is it causal? Instrumental variables"),
      lead: tx(`El instrumento (intensidad digital del departamento-año sin la propia mujer) es relevante (F = ${ent(F)}), pero las estimaciones son imprecisas: MC2E ${nf(mc.est)} p.p. (IC 95 %: ${ic(mc.li, mc.ls)}) y función de control ${nf(cf.est)} p.p. (IC 95 %: ${ic(cf.li, cf.ls)}).`,
               `The instrument (department-year digital intensity excluding the woman herself) is relevant (F = ${ent(F)}), but the estimates are imprecise: 2SLS ${nf(mc.est)} pp (95% CI: ${ic(mc.li, mc.ls)}) and control function ${nf(cf.est)} pp (95% CI: ${ic(cf.li, cf.ls)}).`),
      puntos: [tx(`La prueba de exogeneidad no rechaza que el uso de TD sea exógeno (p = ${pv(pex)}).`, `The exogeneity test does not reject that DT use is exogenous (p = ${pv(pex)}).`),
               tx("Ambos intervalos incluyen cero y también el valor del logit: no permiten distinguir entre un efecto causal del tamaño estimado y la ausencia de efecto.", "Both intervals include zero as well as the logit value: they cannot distinguish a causal effect of the estimated size from no effect."),
               tx("Con 33 departamentos y seis años, la variación del instrumento es limitada; el supuesto de exclusión es discutible si la expansión digital coincide con cambios en la demanda laboral.", "With 33 departments and six years, the instrument's variation is limited; the exclusion restriction is debatable if digital expansion coincides with changes in labor demand.")],
      cifras: [{v: ent(F), et: tx("F de primera etapa", "First-stage F")}, {v: pv(pex), et: tx("p de exogeneidad", "Exogeneity p")}, {v: nf(mc.est) + " " + t("pp"), et: "MC2E / 2SLS"}],
      consulta: "variables instrumentales MC2E función de control exogeneidad instrumento", ir: "#metodos",
      sig: [tx("¿Cómo se comparan los tres enfoques?", "How do the three approaches compare?"), tx("¿Cuánto se asocia el uso de TD con la participación?", "How strongly is DT use associated with participation?")]},
    metodos: {tema: tx("Métodos", "Methods"), titulo: tx("Los tres enfoques confrontados", "The three approaches compared"),
      lead: tx(`La asociación individual es robusta (${nf(PRIN.est)} p.p. con logit), pero ni la variación territorial en el tiempo (${nf(fd.b, 2)}) ni el instrumento (MC2E ${nf(mc.est)} p.p., intervalo con cero) permiten atribuirle carácter causal.`,
               `The individual association is robust (${nf(PRIN.est)} pp with logit), but neither the territorial variation over time (${nf(fd.b, 2)}) nor the instrument (2SLS ${nf(mc.est)} pp, interval including zero) allow a causal interpretation.`),
      puntos: [tx(`Enfoque 1 · Logit con efectos fijos: ${nf(PRIN.est)} p.p. (IC 95 %: ${ic(PRIN.li, PRIN.ls)}); probit ${nf((ROB["(2) Probit ponderado"] || {}).est)} y modelo lineal ${nf((ROB["(3) Probabilidad lineal (MPL)"] || {}).est)}.`, `Approach 1 · Logit with fixed effects: ${nf(PRIN.est)} pp (95% CI: ${ic(PRIN.li, PRIN.ls)}); probit ${nf((ROB["(2) Probit ponderado"] || {}).est)} and linear model ${nf((ROB["(3) Probabilidad lineal (MPL)"] || {}).est)}.`),
               tx(`Enfoque 2 · Territorial (33 departamentos): ${nf(n24.b, 2)} en niveles ${s1.anio} y ${nf(fd.b, 2)} en primeras diferencias ${s0.anio}–${s1.anio}.`, `Approach 2 · Territorial (33 departments): ${nf(n24.b, 2)} in ${s1.anio} levels and ${nf(fd.b, 2)} in ${s0.anio}–${s1.anio} first differences.`),
               tx(`Enfoque 3 · Variables instrumentales: F = ${ent(F)}; MC2E ${nf(mc.est)} p.p. y función de control ${nf(cf.est)} p.p., intervalos con cero.`, `Approach 3 · Instrumental variables: F = ${ent(F)}; 2SLS ${nf(mc.est)} pp and control function ${nf(cf.est)} pp, intervals including zero.`)],
      cifras: [{v: nf(PRIN.est), et: tx("Enfoque 1 (p.p.)", "Approach 1 (pp)")}, {v: nf(fd.b, 2), et: tx("Enfoque 2 (pendiente)", "Approach 2 (slope)")}, {v: nf(mc.est), et: tx("Enfoque 3 (p.p.)", "Approach 3 (pp)")}],
      consulta: "tres enfoques confrontación logit territorial variables instrumentales Tabla 3", ir: "#metodos",
      sig: [tx("¿Es un efecto causal?", "Is it a causal effect?"), tx("¿Qué tan robusto es el resultado?", "How robust is the result?")]},
    robustez: {tema: tx("Robustez", "Robustness"), titulo: tx("¿Qué tan robusto es el resultado?", "How robust is the result?"),
      lead: tx(`La asociación se mantiene entre ${nf(rmin)} y ${nf(rmax)} p.p. en las siete especificaciones del enfoque 1.`, `The association remains between ${nf(rmin)} and ${nf(rmax)} pp across the seven approach 1 specifications.`),
      puntos: robs.map(r => `${LANG === "en" ? (TR[r.esp] || r.esp) : r.esp}: ${nf(r.est)} ${t("pp")} (${ic(r.li, r.ls)})`),
      cifras: [{v: `${nf(rmin)}–${nf(rmax)}`, et: tx("Rango (p.p.)", "Range (pp)")}],
      consulta: "robustez probit lineal sin ponderar 25 54 tendencias especificaciones", ir: "#metodos",
      sig: [tx("¿Es un efecto causal?", "Is it a causal effect?")]},
    evolucion: {tema: tx("Tendencia", "Trend"), titulo: tx(`Evolución ${s0.anio}–${s1.anio}`, `Trends ${s0.anio}–${s1.anio}`),
      lead: tx(`El uso de TD de las mujeres pasó de ${pct(s0.uso)} a ${pct(s1.uso)} (+${nf(s1.uso - s0.uso)} p.p.) y su participación laboral de ${pct(s0.tgp)} a ${pct(s1.tgp)} (+${nf(s1.tgp - s0.tgp)} p.p.).`,
               `Women's DT use went from ${pct(s0.uso)} to ${pct(s1.uso)} (+${nf(s1.uso - s0.uso)} pp) and their labor force participation from ${pct(s0.tgp)} to ${pct(s1.tgp)} (+${nf(s1.tgp - s0.tgp)} pp).`),
      puntos: [tx(`La participación cayó dentro de ambos grupos: usuarias de ${pct(s0.tgp_usu)} a ${pct(s1.tgp_usu)} y no usuarias de ${pct(s0.tgp_no)} a ${pct(s1.tgp_no)}.`, `Participation fell within both groups: users from ${pct(s0.tgp_usu)} to ${pct(s1.tgp_usu)} and non-users from ${pct(s0.tgp_no)} to ${pct(s1.tgp_no)}.`),
               tx(`El aumento de usuarias sumó ${nf(D.descomposicion.entre)} p.p. y la caída dentro de los grupos restó ${nf(-D.descomposicion.intra)} p.p.`, `The increase in users added ${nf(D.descomposicion.entre)} pp and the decline within groups subtracted ${nf(-D.descomposicion.intra)} pp.`),
               tx(`En 2020 la participación cayó ${nf(s0.tgp - S[1].tgp)} p.p. y se recuperó hasta superar en ${s1.anio} el nivel de ${s0.anio}.`, `In 2020 participation fell ${nf(s0.tgp - S[1].tgp)} pp and recovered until it exceeded its ${s0.anio} level in ${s1.anio}.`)],
      cifras: [{v: "+" + nf(s1.uso - s0.uso) + " " + t("pp"), et: tx("Uso de TD", "DT use")}, {v: "+" + nf(s1.tgp - s0.tgp) + " " + t("pp"), et: tx("Participación", "Participation")}, {v: "+" + nf(D.descomposicion.entre), et: tx("Efecto composición", "Composition effect")}],
      consulta: "evolución uso TD participación 2019 2024 descomposición composición", ir: "#panorama",
      sig: [tx("¿Cambió durante la pandemia?", "Did it change during the pandemic?"), tx("¿Qué muestra el análisis territorial?", "What does the territorial analysis show?")]},
    hipotesis: {tema: tx("Hipótesis", "Hypotheses"), titulo: tx("¿Qué hipótesis se confirman?", "Which hypotheses are confirmed?"),
      lead: tx("H1 se confirma como asociación condicionada; H3 y la dimensión de cuidado de H2 no se confirman.", "H1 is confirmed as a conditional association; H3 and the care dimension of H2 are not confirmed."),
      puntos: [tx(`H1 · El uso de TD se asocia positivamente con la participación: ${nf(PRIN.est)} p.p. (IC 95 %: ${ic(PRIN.li, PRIN.ls)}).`, `H1 · DT use is positively associated with participation: ${nf(PRIN.est)} pp (95% CI: ${ic(PRIN.li, PRIN.ls)}).`),
               tx(`H2 · Atenuación por cargas de cuidado: diferencia de ${nf(cui.est)} p.p. (p = ${pv(cui.p)}), no significativa; área y educación no se contrastaron.`, `H2 · Attenuation by care burdens: ${nf(cui.est)} pp difference (p = ${pv(cui.p)}), not significant; area and education were not tested.`),
               tx(`H3 · Aumento en la pandemia: diferencia de ${nf(pan.est)} p.p. (p = ${pv(pan.p)}), no significativa.`, `H3 · Increase during the pandemic: ${nf(pan.est)} pp difference (p = ${pv(pan.p)}), not significant.`)],
      consulta: "hipótesis H1 H2 H3 se confirma", ir: "#brechas", sig: [tx("¿Es un efecto causal?", "Is it a causal effect?")]},
    diagnostico: {tema: tx("Diagnóstico", "Diagnostics"), titulo: tx("Ajuste del modelo logit", "Fit of the logit model"),
      lead: tx(`El modelo discrimina bien (AUC = ${nf(dg["AUC Modelo 1"], 3)}) y su calibración por deciles sigue la línea de 45°.`, `The model discriminates well (AUC = ${nf(dg["AUC Modelo 1"], 3)}) and its calibration by deciles follows the 45° line.`),
      puntos: [tx(`Puntaje de Brier: ${nf(dg["Puntaje de Brier (Modelo 2)"], 3)}.`, `Brier score: ${nf(dg["Puntaje de Brier (Modelo 2)"], 3)}.`),
               tx(`Hosmer-Lemeshow y el linktest detectan desviaciones pequeñas, esperables con más de medio millón de observaciones; por eso se contrastan probit y modelo lineal.`, `Hosmer-Lemeshow and the linktest detect small deviations, expected with more than half a million observations; probit and linear models are therefore used as checks.`),
               tx(`VIF máximo: ${nf(Math.max(...D.vif.map(r => r.v)), 2)}.`, `Maximum VIF: ${nf(Math.max(...D.vif.map(r => r.v)), 2)}.`)],
      consulta: "AUC calibración Brier Hosmer-Lemeshow linktest", ir: "#metodos", sig: [tx("¿Qué tan robusto es el resultado?", "How robust is the result?")]},
    conclusion: {tema: tx("Conclusiones", "Conclusions"), titulo: tx("Implicaciones para la política regional", "Implications for regional policy"),
      lead: tx(`La adopción digital de los departamentos no se acompañó de aumentos de la participación laboral femenina entre ${s0.anio} y ${s1.anio}, aunque individualmente las usuarias participan más.`, `The digital adoption of departments was not accompanied by increases in female labor force participation between ${s0.anio} and ${s1.anio}, although users participate more individually.`),
      puntos: [tx("En departamentos como Nariño, donde el uso de TD aumentó sin cambios en la participación, la evaluación de los programas de conectividad requiere considerar también la demanda laboral local y la formación de habilidades digitales.", "In departments such as Nariño, where DT use increased without changes in participation, the evaluation of connectivity programs also requires considering local labor demand and digital skills development."),
               tx("Las estimaciones son asociaciones condicionadas: el enfoque de variables instrumentales no permite establecer causalidad.", "The estimates are conditional associations: the instrumental variables approach does not establish causality.")],
      consulta: "conclusiones política regional conectividad demanda laboral Nariño", ir: "#datos", sig: [tx("¿Qué pasa en Nariño?", "What happens in Nariño?")]},
    datos: {tema: tx("Datos", "Data"), titulo: tx("Datos, muestra y definiciones", "Data, sample and definitions"),
      lead: tx(`El estudio usa los microdatos de la ECV del DANE de ${s0.anio} a ${s1.anio}: ${ent(D.meta.n)} mujeres de 15 años o más con información completa en ${D.meta.departamentos} departamentos.`, `The study uses DANE's ECV microdata from ${s0.anio} to ${s1.anio}: ${ent(D.meta.n)} women aged 15 and over with complete information in ${D.meta.departamentos} departments.`),
      puntos: [tx("Participación: 1 si la mujer está ocupada o desocupada (busca empleo y está disponible).", "Participation: 1 if the woman is employed or unemployed (searching and available)."),
               tx("Uso de TD: 1 si usa internet o un teléfono celular inteligente.", "DT use: 1 if she uses the internet or a smartphone."),
               tx(`De ${ent((D.flujo[1] || {}).n)} mujeres de 15 años o más se excluyen las que estudian, a quienes la ECV no pregunta el nivel educativo alcanzado.`, `Of ${ent((D.flujo[1] || {}).n)} women aged 15 and over, those who are studying are excluded because the ECV does not ask them their attained level.`),
               tx("Todas las estimaciones usan el factor de expansión y errores agrupados por departamento.", "All estimates use the expansion factor and errors clustered by department.")],
      cifras: [{v: ent(D.meta.n), et: tx("Observaciones", "Observations")}, {v: String(D.meta.departamentos), et: tx("Departamentos", "Departments")}, {v: `${s0.anio}–${s1.anio}`, et: tx("Periodo", "Period")}],
      consulta: "datos ECV muestra mujeres 15 años casos completos definición", ir: "#datos", sig: [tx("¿Cómo evolucionó la participación?", "How did participation evolve?")]},
    producto: {tema: tx("Productos tecnológicos", "Technological products"), titulo: tx("Observatorio, asistente RAG y código reproducible", "Observatory, RAG assistant and reproducible code"),
      lead: tx("El proyecto entrega tres productos: este observatorio estadístico, el asistente de consulta RAG y un cuaderno de replicación que reproduce los resultados desde los microdatos públicos de la ECV.",
               "The project delivers three products: this statistical observatory, the RAG query assistant and a replication notebook that reproduces the results from the public ECV microdata."),
      puntos: [tx("Observatorio: indicadores, mapa y rastreador departamental, brechas, confrontación de métodos y simulador de escenarios.", "Observatory: indicators, department map and tracker, gaps, comparison of methods and scenario simulator."),
               tx(`Asistente RAG: recupera con BM25 los pasajes del artículo (español e inglés), la propuesta y la ficha técnica (${C.length} pasajes), identifica el tema y el departamento de la pregunta y redacta la respuesta con las cifras del observatorio, citando las fuentes.`, `RAG assistant: retrieves with BM25 the passages of the article (Spanish and English), the proposal and the technical sheet (${C.length} passages), identifies the topic and department of the question and writes the answer with the observatory's figures, citing the sources.`),
               tx("Cuaderno de replicación (Colab): descarga los microdatos, construye la base, estima los tres enfoques y genera las tablas, figuras y el observatorio.", "Replication notebook (Colab): downloads the microdata, builds the dataset, estimates the three approaches and generates the tables, figures and observatory.")],
      consulta: "observatorio estadístico sistema de consulta RAG cuaderno de replicación", ir: "#datos", sig: [tx("¿Qué datos usa el estudio?", "What data does the study use?")]},
    autores: {tema: tx("Autoría", "Authors"), titulo: tx("Equipo de investigación", "Research team"),
      lead: D.meta.autores.map(a => a.nombre).join(", ") + ". " + D.meta.afiliacion + ".",
      puntos: D.meta.autores.map(a => `${a.nombre} · ORCID ${a.orcid}`), consulta: "Universidad de Nariño seminario", ir: "#datos", sig: []},
  };
  const r = R_[id]; if (r) r.id = id;
  return r;
}
const CONS_EN = {efecto: "average marginal effect DT use Model 1 raw gap controls", brecha: "users non-users raw gap participate higher education younger",
  pandemia: "pandemic 2020 2021 difference Model 2 H3 participation fell", cuidado: "care burdens difference H2 flexibility time constraint",
  territorial: "approach 2 territorial departments levels first differences slope", instrumento: "instrumental variables 2SLS control function exogeneity instrument",
  metodos: "three approaches comparison logit territorial instrumental variables Table 3", robustez: "robustness probit linear unweighted specifications trends",
  evolucion: "DT use participation 2019 2024 decomposition composition", hipotesis: "hypotheses H1 H2 H3 confirmed",
  diagnostico: "AUC calibration Brier Hosmer-Lemeshow linktest", conclusion: "conclusions regional policy connectivity labor demand Nariño",
  datos: "ECV data sample women aged 15 complete cases definition", producto: "statistical observatory RAG query system replication notebook", autores: "Universidad de Nariño seminar"};
const DOCS = {articulo_final_es: ["Artículo final (ES)", "Final article (ES)"], articulo_final_en: ["Artículo final (EN)", "Final article (EN)"],
  propuesta_investigacion_es: ["Propuesta de investigación", "Research proposal"], ficha_tecnica_es: ["Ficha técnica (ES)", "Technical sheet (ES)"], ficha_tecnica_en: ["Ficha técnica (EN)", "Technical sheet (EN)"]};
const nomDoc = d => (DOCS[d] || [d.replace(/_/g, " "), d.replace(/_/g, " ")])[LANG === "es" ? 0 : 1];

/* --- respuesta por recuperación (si la pregunta no encaja en un tema) */
function respLibre(q, lang) {
  const {qs, idf, res} = bm25(q, lang, 3);
  if (!res.length) return null;
  const p = C[res[0].i];
  return {tema: tx("Del corpus", "From the corpus"), titulo: p.sec || p.doc, lead: mejorVentana(p.text, qs, idf, 3), puntos: res.slice(1).map(r => mejorVentana(C[r.i].text, qs, idf, 1)),
          libre: true, consulta: q, sig: []};
}

/* --- interfaz de conversación */
const HILO = [];
function evidencias(r, q, lang) {
  const extra = lang === "en" ? (r.id ? CONS_EN[r.id] || "" : (r.consulta_en || "")) : (r.consulta || "");
  const {qs, idf, res} = bm25(q + " " + extra, lang, 3);
  if (!res.length) return "";
  return `<details class="evidencia"><summary>${tx("Fuentes del corpus", "Corpus sources")} (${res.length})</summary><ol class="fuentes">${res.map((x, k) => { const p = C[x.i];
    return `<li><div class="meta"><b>[${k + 1}]</b><span>${esc(nomDoc(p.doc))}</span><span>${esc(p.sec || "—")}</span></div><p>${resaltar(mejorVentana(p.text, qs, idf, 2), qs)}</p></li>`; }).join("")}</ol></details>`;
}
function tarjeta(r, q, lang) {
  const qs = tok(q);
  const cuerpo = r.libre ? `<p class="lead">${resaltar(r.lead, qs)}</p>${r.puntos.length ? `<ul>${r.puntos.map(x => `<li>${resaltar(x, qs)}</li>`).join("")}</ul>` : ""}`
    : `<p class="lead">${esc(r.lead)}</p>${r.puntos && r.puntos.length ? `<ul>${r.puntos.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}`;
  return `<div class="burbuja-a"><span class="tema">${esc(r.tema)}</span><h4>${esc(r.titulo)}</h4>${cuerpo}
    ${r.cifras && r.cifras.length ? `<div class="cifras">${r.cifras.map(c => `<div class="cifra-chip"><b>${esc(c.v)}</b><span>${esc(c.et)}</span></div>`).join("")}</div>` : ""}
    ${r.nota ? `<p class="cautela">${esc(r.nota)}</p>` : ""}${evidencias(r, q, lang)}
    ${r.sig && r.sig.length ? `<div class="siguientes">${r.sig.map(x => `<button class="chip" type="button" data-q="${esc(x)}">${esc(x)}</button>`).join("")}</div>` : ""}
    <div class="acciones-r">${r.ir ? `<button type="button" data-ir="${r.ir}">${tx("Ver en el observatorio →", "See in the observatory →")}</button>` : ""}<button type="button" data-copiar>${tx("Copiar respuesta", "Copy answer")}</button></div></div>`;
}
function responder(q) {
  const sel = $("#rag-lang").value, lang = sel === "auto" ? LANG : sel;
  const cods = departamentos(q), rg = region(q), {principal} = tema(q);
  let r = null;
  if (cods.length > 1 || (cods.length && !["instrumento", "robustez", "diagnostico", "producto"].includes(principal))) r = respDepto(cods);
  else if (rg && !principal) r = respRegion(rg);
  else if (principal) r = respTema(principal);
  if (!r && rg) r = respRegion(rg);
  if (!r) r = respLibre(q, lang);
  if (!r) return `<div class="burbuja-a"><p class="lead">${tx("No encontré información sobre esa pregunta en el estudio. Pruebe con un tema: efecto del uso de TD, pandemia, cargas de cuidado, análisis territorial, variables instrumentales o un departamento.", "I found no information on that question in the study. Try a topic: effect of DT use, pandemic, care burdens, territorial analysis, instrumental variables or a department.")}</p></div>`;
  return tarjeta(r, q, lang);
}
function bienvenida() {
  return `<div class="bienvenida"><h3>${tx("¿Qué quiere saber del estudio?", "What would you like to know about the study?")}</h3>
    <p>${tx("Pregunte por un resultado, un método o un departamento. Las respuestas usan las cifras del observatorio y citan el artículo.", "Ask about a result, a method or a department. Answers use the observatory's figures and cite the article.")}</p>
    <div class="chips">${t("sug").map(s_ => `<button class="chip" type="button" data-q="${esc(s_)}">${esc(s_)}</button>`).join("")}</div></div>`;
}
function pintarHilo() {
  const h = $("#rag-res");
  h.innerHTML = HILO.length ? HILO.map(x => `<div class="burbuja-q">${esc(x.q)}</div>${x.html}`).join("") : bienvenida();
  h.scrollTop = h.scrollHeight;
}
function consultar(q) {
  q = q.trim(); if (!q) return;
  $("#rag-q").value = "";
  const h = $("#rag-res");
  if (!HILO.length) h.innerHTML = "";
  h.insertAdjacentHTML("beforeend", `<div class="burbuja-q">${esc(q)}</div><div class="escribiendo"><i></i><i></i><i></i></div>`);
  h.scrollTop = h.scrollHeight;
  setTimeout(() => { HILO.push({q, html: responder(q)}); pintarHilo(); }, 420);
}
function consulta() {
  const docs = new Set(C.map(p => p.doc)).size;
  $("#rag-n").textContent = t("rag_n")(C.length, docs);
  const temas = LANG === "es" ? [["¿Cuánto se asocia el uso de TD con la participación?", "Enfoque 1 · H1"], ["¿Qué muestra el análisis territorial?", "Enfoque 2"], ["¿Es un efecto causal?", "Enfoque 3"],
    ["¿Cambió durante la pandemia?", "H3"], ["¿Qué pasa con las cargas de cuidado?", "H2"], ["¿Qué pasa en Nariño?", "Departamentos"], ["¿Cómo está la región Pacífica?", "Regiones"], ["¿Qué hipótesis se confirman?", "Síntesis"]]
    : [["How strongly is DT use associated with participation?", "Approach 1 · H1"], ["What does the territorial analysis show?", "Approach 2"], ["Is it a causal effect?", "Approach 3"],
    ["Did it change during the pandemic?", "H3"], ["What about care burdens?", "H2"], ["What happens in Nariño?", "Departments"], ["How is the Pacific region doing?", "Regions"], ["Which hypotheses are confirmed?", "Summary"]];
  $("#rag-sug").innerHTML = temas.map(([q, et]) => `<button class="tema-btn" type="button" data-q="${esc(q)}">${esc(q)}<small>${esc(et)}</small></button>`).join("");
  if (!HILO.length) pintarHilo();
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-q]"); if (b && b.closest("#consulta")) { consultar(b.dataset.q); return; }
  const ir = e.target.closest("[data-ir]"); if (ir) { location.hash = ir.dataset.ir; scrollTo({top: 0, behavior: "smooth"}); return; }
  const cp = e.target.closest("[data-copiar]");
  if (cp) { const card = cp.closest(".burbuja-a"); const txt = [...card.querySelectorAll("h4, .lead, li, .cautela")].map(x => x.innerText).join("\n");
    navigator.clipboard && navigator.clipboard.writeText(txt).then(() => { cp.textContent = tx("Copiado ✓", "Copied ✓"); }); }
});
$("#rag-limpiar").addEventListener("click", () => { HILO.length = 0; pintarHilo(); });
$("#flotante").addEventListener("click", () => setTimeout(() => $("#rag-q").focus(), 200));

/* ------------------------------------------------------------------ datos y método */
function descargar(nombre, texto, tipo = "text/csv") {
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(["﻿" + texto], {type: tipo + ";charset=utf-8"})); a.download = nombre; a.click();
}
const csv = (cols, filas) => [cols.join(",")].concat(filas.map(r => cols.map(c => { const v = r[c]; return typeof v === "string" && /[",]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v ?? ""; }).join(","))).join("\n");
function datos() {
  const es = LANG === "es";
  $("#ficha").innerHTML = `<header><h2>${t("f_titulo")}</h2></header><dl>
    <dt>${es ? "Fuente" : "Source"}</dt><dd>${es ? "DANE, Encuesta Nacional de Calidad de Vida (ECV), microdatos anonimizados." : "DANE, National Quality of Life Survey (ECV), anonymized microdata."}</dd>
    <dt>${es ? "Periodo" : "Period"}</dt><dd>${D.meta.periodo.join("–")} · ${es ? "cortes transversales repetidos" : "repeated cross-sections"}</dd>
    <dt>${es ? "Universo" : "Universe"}</dt><dd>${es ? "Mujeres de 15 años o más; 32 departamentos y Bogotá D. C.; 9 regiones DANE." : "Women aged 15 and over; 32 departments and Bogotá D.C.; 9 DANE regions."}</dd>
    <dt>${es ? "Muestra" : "Sample"}</dt><dd>${ent(D.meta.n)} ${es ? "casos completos; se excluyen quienes estudian (la ECV no les pregunta el nivel alcanzado)." : "complete cases; women currently studying are excluded (the ECV does not ask them their attained level)."}</dd>
    <dt>${es ? "Participación" : "Participation"}</dt><dd>${es ? "1 si la mujer está ocupada o desocupada (busca empleo y está disponible)." : "1 if the woman is employed or unemployed (searching and available)."}</dd>
    <dt>${es ? "Uso de TD" : "DT use"}</dt><dd>${es ? "1 si usa internet o un teléfono celular inteligente." : "1 if she uses the internet or a smartphone."}</dd>
    <dt>${es ? "Controles" : "Controls"}</dt><dd>${es ? "Edad centrada en 40 y su cuadrado, nivel educativo (4), cargas de cuidado, cabecera; efectos fijos de departamento y año." : "Age centered at 40 and its square, education (4 levels), care burdens, municipal seat; department and year fixed effects."}</dd>
    <dt>${es ? "Inferencia" : "Inference"}</dt><dd>${es ? "Factores de expansión; errores agrupados por departamento (33 conglomerados); efectos marginales por método delta." : "Expansion factors; errors clustered by department (33 clusters); marginal effects by the delta method."}</dd>
    <dt>RAG</dt><dd>${es ? "BM25 sobre los pasajes del corpus (artículo ES/EN, propuesta y ficha técnica); respuesta extractiva con citas. Base vectorial complementaria en el cuaderno de replicación." : "BM25 over corpus passages (article ES/EN, proposal and technical sheet); extractive answer with citations. Complementary vector database in the replication notebook."}</dd></dl>`;
  $("#t-flujo").innerHTML = `<table><tbody>${D.flujo.map(f => `<tr><td>${esc(es ? f.paso : f.paso.replace("Personas en los microdatos", "People in the microdata").replace("Mujeres de 15 años o más", "Women aged 15 and over").replace("Casos completos (muestra de estimación)", "Complete cases (estimation sample)"))}</td><td>${ent(f.n)}</td></tr>`).join("")}</tbody></table>`;
  $("#t-armon").innerHTML = `<table><thead><tr><th>${es ? "Año" : "Year"}</th><th>${es ? "Personas" : "People"}</th><th>${es ? "Mujeres 15+" : "Women 15+"}</th><th>${es ? "% con educación" : "% with education"}</th></tr></thead><tbody>` +
    D.armonizacion.map(a => `<tr><td>${a.anio}</td><td>${ent(a.personas)}</td><td>${ent(a.mujeres15)}</td><td>${nf(a.pct_educ, 2)}</td></tr>`).join("") + "</tbody></table>";
  $("#descargas").innerHTML = [["deptos", es ? "Departamentos (CSV)" : "Departments (CSV)"], ["serie", es ? "Serie anual (CSV)" : "Annual series (CSV)"], ["rob", es ? "Estimaciones (CSV)" : "Estimates (CSV)"], ["json", es ? "Todos los datos (JSON)" : "All data (JSON)"]]
    .map(([k, et]) => `<button class="boton" data-d="${k}">${et}</button>`).join("");
  $$("#descargas .boton").forEach(b => b.addEventListener("click", () => {
    const k = b.dataset.d;
    if (k === "deptos") descargar("departamentos.csv", csv(["cod", "nombre", "region", "tgp0", "tgp", "dtgp", "uso0", "uso", "duso", "pob", "n"], D.deptos));
    if (k === "serie") descargar("serie_anual.csv", csv(["anio", "tgp", "tgp_usu", "tgp_no", "uso"], D.serie));
    if (k === "rob") descargar("estimaciones.csv", csv(["esp", "est", "ee", "li", "ls", "p", "n"], D.robustez));
    if (k === "json") descargar("observatorio.json", JSON.stringify(D, null, 1), "application/json");
  }));
  $("#cita").textContent = `Chicaiza Obando, J. V., Guerrero Martínez, M. C., ${es ? "y" : "&"} Meneses Ortega, A. R. (2026). ${es ? "Observatorio de tecnologías digitales y participación laboral femenina en Colombia, 2019–2024" : "Observatory of digital technologies and female labor force participation in Colombia, 2019–2024"} [${es ? "Observatorio estadístico" : "Statistical observatory"}]. Universidad de Nariño. ${location.origin.startsWith("http") ? location.origin : ""}`;
  $("#pie-fuente").textContent = (es ? "Fuente: " : "Source: ") + (es ? D.meta.fuente : "DANE, National Quality of Life Survey (ECV) 2019–2024, microdata. Authors' calculations with expansion factors.");
  $("#pie-fecha").textContent = `${t("generado")} ${D.meta.generado}.`;
}

/* ------------------------------------------------------------------ navegación, idioma y tema */
const VISTAS = ["panorama", "territorio", "brechas", "metodos", "simulador", "consulta", "datos"];
function navegar() {
  const v = VISTAS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "panorama";
  VISTAS.forEach(x => { $("#" + x).hidden = x !== v; });
  VISTA = v; DIBUJAR[v]();
  document.body.classList.toggle("en-consulta", v === "consulta");
  const sec = $("#" + v); if (!sec.classList.contains("visto")) setTimeout(() => sec.classList.add("visto"), 1600);
  if (v !== "territorio" && JUEGO) $("#f-play").click();
  $$(".pestanas a").forEach(a => a.setAttribute("aria-selected", a.getAttribute("href") === "#" + v));
  ocultar();
}
function textos() {
  document.documentElement.lang = LANG;
  $$("[data-i18n]").forEach(e => { const v = t(e.dataset.i18n); if (typeof v === "string") e.textContent = v; });
  $$("[data-i18n-ph]").forEach(e => { e.placeholder = t(e.dataset.i18nPh); });
  $$(".conmutador button").forEach(b => b.setAttribute("aria-pressed", b.dataset.lang === LANG));
}
const DIBUJAR = {panorama, territorio, brechas, metodos, simulador: () => simulador(), consulta, datos};
let VISTA = "panorama";
function todo(inicio) {
  textos(); portada(); if (inicio) simulador(true); consulta(); datos(); DIBUJAR[VISTA]();
}
$$(".conmutador button").forEach(b => b.addEventListener("click", () => { LANG = b.dataset.lang; localStorage.setItem("obs-lang", LANG); todo(); }));
$("#tema").addEventListener("click", () => {
  const r = document.documentElement, n = r.dataset.theme === "dark" ? "light" : "dark";
  r.dataset.theme = n; localStorage.setItem("obs-tema", n); todo();
});
if ((localStorage.getItem("obs-tema") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark") document.documentElement.dataset.theme = "dark";
$("#f-ind").addEventListener("change", e => { estado.ind = e.target.value; territorio(); });
$("#f-anio").addEventListener("change", e => { estado.anio = +e.target.value; territorio(); });
$("#f-reg").addEventListener("change", e => { estado.reg = e.target.value; territorio(); });
$("#f-dep").addEventListener("change", e => seleccionar(+e.target.value));
$("#expl").addEventListener("input", e => { ANIO_P = S[+e.target.value].anio; panorama(); });
let JUEGO = null;
$("#f-play").addEventListener("click", () => {
  const b = $("#f-play");
  if (JUEGO) { clearInterval(JUEGO); JUEGO = null; b.setAttribute("aria-pressed", "false"); b.querySelector("span").textContent = t("f_play"); return; }
  b.setAttribute("aria-pressed", "true"); b.querySelector("span").textContent = t("f_pausa");
  let k = ANIOS.indexOf(estado.anio);
  JUEGO = setInterval(() => { k = (k + 1) % ANIOS.length; estado.anio = ANIOS[k]; territorio(); }, 1400);
});
$("#buscar-dep").addEventListener("input", e => { estado.filtro = e.target.value; tablaDeptos(); });
$("#desc-dep").addEventListener("click", () => descargar("rastreador_departamental.csv", csv(["cod", "nombre", "region", "tgp0", "tgp", "dtgp", "uso0", "uso", "duso", "pob", "n"], D.deptos)));
$("#rag-form").addEventListener("submit", e => { e.preventDefault(); consultar($("#rag-q").value); });
addEventListener("hashchange", navegar);
let reloj; addEventListener("resize", () => { clearTimeout(reloj); reloj = setTimeout(() => DIBUJAR[VISTA](), 150); });

if (GEO) MAPA = prepararGeo(GEO);
VISTA = VISTAS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "panorama";
todo(true); navegar();
if (!MAPA) fetch(GEO_URL).then(r => r.json()).then(g => { MAPA = prepararGeo(g); if (MAPA && VISTA === "territorio") territorio(); }).catch(() => {});
})();
