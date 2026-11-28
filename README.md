# Uso de tecnologías digitales y participación laboral femenina en Colombia, 2019–2024

**Jennifer Valentina Chicaiza Obando · María Camila Guerrero Martínez · Andrés Rodrigo Meneses Ortega**
Seminario de Investigación Regional II · Universidad de Nariño

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/camiliguerrero10-boop/OBSERVATORIO_TD_PL/blob/main/notebooks/ECV_entrega_final_todo_en_uno.ipynb)

Repositorio de replicación del artículo y de sus productos tecnológicos:

| Producto | Dónde |
|---|---|
| Código de replicación comentado | `notebooks/ECV_entrega_final_todo_en_uno.ipynb` y `codigo/` |
| Observatorio estadístico | https://clinquant-douhua-f7e62f.netlify.app (código en `observatorio/`) |
| Sistema de consulta RAG | https://clinquant-douhua-f7e62f.netlify.app/#consulta |
| Artículo final (ES / EN) | `articulo/` |

## Cómo reproducir los resultados

1. Pulse el botón **Abrir en Colab**.
2. En Colab: *Entorno de ejecución → Ejecutar todo*. No hay que editar ni copiar nada, y no se pide acceso a Google Drive.
3. El cuaderno descarga los microdatos públicos de la ECV-DANE 2019–2024, construye la base, estima los modelos, genera tablas y figuras y descarga al final `entrega_final_completa.zip`.

## Datos

Encuesta Nacional de Calidad de Vida (ECV), DANE, 2019–2024. Microdatos de acceso público en el Archivo Nacional de Datos (https://microdatos.dane.gov.co/). Los microdatos no se incluyen en el repositorio: el cuaderno los descarga.

- Población: mujeres de 15 años o más; casos completos **N = 541.759**.
- Llave de persona: `DIRECTORIO + SECUENCIA_P + ORDEN`.
- Se excluyen quienes estudian (P8586 = 1), porque la ECV no les pregunta P8587.

## Estrategia empírica

| Enfoque | Descripción |
|---|---|
| 1. Microeconométrico | Logit ponderado con efectos fijos de departamento y año, efectos marginales promedio y errores agrupados por departamento; robustez con probit, MPL, sin ponderar, 25–54 años, sin 2020–2021 y tendencias departamentales |
| 2. Territorial | Panel de 33 departamentos: mínimos cuadrados ponderados por población de mujeres 15+ (errores HC1), en niveles 2019 y 2024 y en primeras diferencias; índice I de Moran |
| 3. Variables instrumentales | Intensidad digital departamento-año excluyendo a la propia mujer: MC2E y función de control |

Extensiones en el cuaderno: interacciones con cuidado y pandemia (modelo 2), descomposición shift-share y AIPW.

## Estructura

```
notebooks/     Cuaderno único para Google Colab (incluye todo el código)
codigo/        Los mismos módulos como archivos .py comentados
  construir_base_ecv.py        descarga, lectura y unión de módulos de la ECV
  metodos_confrontados_ecv.py  estimaciones, tablas, figuras y cifras del artículo
  completar_articulo.py        inserta cifras y figuras en el artículo (plantillas .docx)
  observatorio_rag.py          observatorio y corpus de consulta
  rag_vectorial.py             RAG con vectores multilingües (opcional)
observatorio/  Sitio estático publicado en Netlify (HTML + JS, sin servidor)
  fuentes/tablas/              tablas de resultados de la corrida (CSV)
  fuentes/corpus/              documentos que alimentan el RAG
  app.py                       reconstruye data/ a partir de fuentes/
articulo/      Artículo final en español e inglés (.docx y .pdf)
```

## Requisitos

En Colab no hay que instalar nada manualmente. Para ejecutarlo localmente: Python 3.10+ y `pip install -r requirements.txt`. El observatorio solo necesita la biblioteca estándar de Python para regenerar sus datos (`python observatorio/app.py`).

## Cita sugerida

Chicaiza Obando, J. V., Guerrero Martínez, M. C. y Meneses Ortega, A. R. (2026). *Uso de tecnologías digitales y participación laboral femenina en Colombia, 2019–2024* [Código y datos de replicación]. Universidad de Nariño. [https://github.com/camiliguerrero10-boop/OBSERVATORIO_TD_PL](https://github.com/camiliguerrero10-boop/OBSERVATORIO_TD_PL..git) 
