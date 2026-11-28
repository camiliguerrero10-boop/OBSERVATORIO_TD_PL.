# Observatorio de tecnologías digitales y participación laboral femenina · Colombia, 2019–2024

Observatorio estadístico, rastreador departamental y consulta documental (RAG) del proyecto
*Uso de tecnologías digitales y participación laboral femenina en Colombia, 2019–2024*
(Chicaiza Obando, Guerrero Martínez y Meneses Ortega · Programa de Economía, Universidad de Nariño ·
Seminario de Investigación Regional II).

Fuente: DANE, Encuesta Nacional de Calidad de Vida (ECV) 2019–2024, microdatos. Muestra de estimación:
541.759 mujeres de 15 años o más en 33 departamentos. Cálculos de los autores con factores de expansión.

## Qué contiene el sitio
| Sección | Contenido |
|---|---|
| Panorama | Indicadores clave, participación de usuarias y no usuarias de TD, adopción digital y descomposición del cambio 2019–2024 |
| Territorio | Mapa coroplético por departamento (nivel 2019 o 2024, o cambio), perfil del departamento frente al total nacional, ranking, dispersión uso–participación, I de Moran y tabla descargable |
| Brechas | Perfil de usuarias y no usuarias; asociación por cargas de cuidado y pandemia (H2 y H3) |
| Métodos | Confrontación de los tres enfoques (logit con efectos fijos, análisis territorial departamental, variables instrumentales), robustez, diagnósticos y coeficientes |
| Simulador | Traduce el coeficiente del logit en cambio de probabilidad y en mujeres adicionales que participan, por departamento |
| Consulta | Buscador RAG en el navegador (BM25) sobre el artículo en español e inglés, la propuesta y la ficha técnica, con respuesta extractiva citada |
| Datos y método | Ficha técnica, flujo muestral, armonización, descargas (CSV y JSON) y cita sugerida |

Interfaz en español e inglés, modo claro y oscuro, adaptable a celular. Sin dependencias externas de JavaScript.

## Publicar en Netlify
**Opción 1 · Arrastrar y soltar (2 minutos).** Entrar a <https://app.netlify.com/drop> y arrastrar la carpeta
`observatorio` completa. La carpeta `data/` ya viene construida; el mapa descarga los límites departamentales
al abrir la página.

**Opción 2 · Desde GitHub (actualización automática).** Subir la carpeta a un repositorio y, en Netlify,
*Add new site → Import an existing project*. `netlify.toml` ya define todo: Netlify ejecuta `python3 app.py`,
que reconstruye `data/` a partir de `fuentes/` y guarda los límites departamentales en `data/geo.js`.

## Estructura
```
observatorio/
├── index.html              página única del observatorio
├── assets/                 styles.css, app.js (lógica y gráficos SVG), favicon.svg
├── data/                   observatorio.js, corpus.js y, si se construyó con internet, geo.js
├── fuentes/
│   ├── tablas/             tablas de la corrida nueva (tabla1 … tabla7, tabla_A0 … tabla_A4)
│   ├── corrida_cuaderno/   (opcional) resultados del cuaderno de replicación
│   └── corpus/             documentos de la consulta RAG (.docx, .md, .txt)
├── app.py                  construye data/ desde fuentes/ (solo biblioteca estándar de Python)
├── requirements.txt        sin paquetes adicionales
├── netlify.toml            publicación, encabezados y caché
└── 404.html
```

## Actualizar los datos
1. Ejecutar el cuaderno `ECV_entrega_final_todo_en_uno.ipynb` en Colab.
2. Copiar los archivos de `resultados/` del cuaderno en `fuentes/corrida_cuaderno/`
   (rastreador_depto_anio.csv, comparacion_metodos.csv, comparacion_por_periodo.csv, m1_heterogeneidad.csv,
   m1_por_anio.csv, oster_sensibilidad.csv). El observatorio agrega el AIPW (extensión del cuaderno), la serie anual por departamento y la
   heterogeneidad por educación, área y región.
3. Reemplazar `fuentes/corpus/articulo_final_es.docx` y `articulo_final_en.docx` por los artículos que genera el cuaderno.
4. Ejecutar `python app.py` (o `python app.py --servir` para verlo en http://localhost:8000) y volver a publicar.

Mientras no se reemplacen, `app.py` excluye del corpus las oraciones del artículo con cifras pendientes del
cuaderno (marcadores `{{…}}`), de modo que el buscador nunca muestra marcadores.

## Notas metodológicas
- Las estimaciones son asociaciones condicionadas: el enfoque de variables instrumentales no permite descartar un efecto nulo.
- El simulador aplica el coeficiente del logit (β = 0,379; EE = 0,035) a una probabilidad base elegida por el usuario;
  es un escenario ilustrativo, no un pronóstico.
- El I de Moran usa 32 departamentos con frontera terrestre (sin San Andrés) y matriz de contigüidad.
- Paleta de datos con separación verificada para daltonismo; los colores nunca son la única señal (leyendas, etiquetas y tablas).
