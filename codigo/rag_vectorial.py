# =============================================================================
# Sistema RAG con base vectorial sobre el corpus del proyecto
# Uso de tecnologías digitales y participación laboral femenina, Colombia 2019–2024
#
# 1. Indexa: divide en pasajes el artículo final (ES y EN) y los demás documentos de
#    la carpeta CORPUS (.docx, .pdf, .md, .txt), calcula un vector por pasaje y guarda
#    la base vectorial en BASE/ (vectores.npy + pasajes.json + meta.json).
# 2. Recupera: convierte la pregunta en vector y devuelve los k pasajes más cercanos
#    por similitud coseno, en cualquiera de los dos idiomas.
# 3. Genera: si hay una clave de API de Anthropic (ANTHROPIC_API_KEY), redacta una
#    respuesta que solo usa los pasajes recuperados y los cita [n]. Sin clave, compone
#    una respuesta extractiva con las frases más cercanas a la pregunta, también citadas.
#
# Vectores: modelo multilingüe de sentence-transformers
# (paraphrase-multilingual-MiniLM-L12-v2) si está instalado; si no, TF-IDF + LSA
# (scikit-learn). En Colab:  !pip -q install sentence-transformers pypdf anthropic
# Uso:  python rag_vectorial.py indexar   ·   python rag_vectorial.py "¿pregunta?"
# =============================================================================
import os, re, sys, json, datetime
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from observatorio_rag import construir_corpus          # lectura y división en pasajes

CORPUS = os.environ.get("RAG_CORPUS", "corpus")
BASE = os.environ.get("RAG_BASE", "base_vectorial")
MODELO_EMB = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MODELO_LLM = os.environ.get("RAG_MODELO", "claude-sonnet-5-5")


# ----------------------------- vectorización ---------------------------------
class Vectorizador:
    """Embeddings densos multilingües o, como respaldo, TF-IDF + LSA."""

    def __init__(self, textos=None, tipo=None):
        self.tipo = tipo
        if self.tipo in (None, "st"):
            try:
                from sentence_transformers import SentenceTransformer
                self.st = SentenceTransformer(MODELO_EMB)
                self.tipo = "st"
                return
            except Exception as e:
                if tipo == "st":
                    raise
                print(f"  sentence-transformers no disponible ({type(e).__name__}); se usa TF-IDF + LSA")
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.decomposition import TruncatedSVD
        self.tipo = "lsa"
        self.tfidf = TfidfVectorizer(strip_accents="unicode", lowercase=True, ngram_range=(1, 2),
                                     min_df=1, sublinear_tf=True)
        X = self.tfidf.fit_transform(textos)
        k = max(2, min(256, X.shape[0] - 1, X.shape[1] - 1))
        self.svd = TruncatedSVD(n_components=k, random_state=2026).fit(X)

    def __call__(self, textos):
        if self.tipo == "st":
            V = self.st.encode(textos, normalize_embeddings=True, show_progress_bar=False)
        else:
            V = self.svd.transform(self.tfidf.transform(textos))
            V = V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
        return np.asarray(V, dtype=np.float32)


# ------------------------------- indexación ----------------------------------
def indexar(corpus=CORPUS, base=BASE):
    pasajes = construir_corpus(corpus)
    if not pasajes:
        raise SystemExit(f"No hay documentos en {corpus}.")
    textos = [f"{p['sec']}. {p['text']}" for p in pasajes]
    vec = Vectorizador(textos, os.environ.get("RAG_VECTORES") or None)   # "lsa" = rápido, sin descargar modelos
    V = vec(textos)
    os.makedirs(base, exist_ok=True)
    np.save(os.path.join(base, "vectores.npy"), V)
    with open(os.path.join(base, "pasajes.json"), "w", encoding="utf8") as fh:
        json.dump(pasajes, fh, ensure_ascii=False)
    meta = {"vectorizador": vec.tipo, "modelo": MODELO_EMB if vec.tipo == "st" else "TF-IDF (1–2 gramas) + LSA",
            "dimensiones": int(V.shape[1]), "pasajes": len(pasajes),
            "documentos": sorted({p["doc"] for p in pasajes}), "fecha": datetime.date.today().isoformat()}
    with open(os.path.join(base, "meta.json"), "w", encoding="utf8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    print(f"Base vectorial: {len(pasajes)} pasajes × {V.shape[1]} dimensiones ({meta['modelo']}) en {base}/")
    return vec, V, pasajes


class RAG:
    def __init__(self, base=BASE, corpus=CORPUS):
        meta_f = os.path.join(base, "meta.json")
        if not os.path.exists(meta_f):
            self.vec, self.V, self.P = indexar(corpus, base)
            return
        self.V = np.load(os.path.join(base, "vectores.npy"))
        self.P = json.load(open(os.path.join(base, "pasajes.json"), encoding="utf8"))
        tipo = json.load(open(meta_f))["vectorizador"]
        textos = [f"{p['sec']}. {p['text']}" for p in self.P]
        self.vec = Vectorizador(textos, tipo)   # LSA se reajusta con el mismo corpus (determinista)

    # ------------------------------ recuperación ------------------------------
    def recuperar(self, pregunta, k=5, idioma=None):
        q = self.vec([pregunta])[0]
        s = self.V @ q
        if idioma in ("es", "en"):
            s = np.where([p["lang"] == idioma for p in self.P], s, -np.inf)
        orden = np.argsort(-s)[:k]
        return [dict(self.P[i], score=float(s[i]), n=j + 1) for j, i in enumerate(orden) if np.isfinite(s[i])]

    # ------------------------------- generación -------------------------------
    def responder(self, pregunta, k=5, idioma=None):
        hits = self.recuperar(pregunta, k, idioma)
        clave = os.environ.get("ANTHROPIC_API_KEY")
        if clave:
            try:
                import anthropic
                contexto = "\n\n".join(f"[{h['n']}] ({h['doc']} · {h['sec']})\n{h['text']}" for h in hits)
                msg = anthropic.Anthropic(api_key=clave).messages.create(
                    model=MODELO_LLM, max_tokens=600,
                    system=("Responde solo con información de los pasajes numerados. Cita cada afirmación con [n]. "
                            "Si los pasajes no contienen la respuesta, dilo. Responde en el idioma de la pregunta."),
                    messages=[{"role": "user", "content": f"Pasajes:\n{contexto}\n\nPregunta: {pregunta}"}])
                return msg.content[0].text, hits, "generativa"
            except Exception as e:
                print(f"  generación no disponible ({type(e).__name__}); respuesta extractiva")
        return self._extractiva(pregunta, hits), hits, "extractiva"

    def _extractiva(self, pregunta, hits, n=3):
        frases = [(f.strip(), h["n"]) for h in hits
                  for f in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿(])", h["text"]) if len(f.split()) > 5]
        if not frases:
            return "No se encontraron pasajes pertinentes."
        F = self.vec([f for f, _ in frases])
        sim = F @ self.vec([pregunta])[0]
        elegidas, vistas = [], set()
        for i in np.argsort(-sim):
            f, num = frases[i]
            if f not in vistas:
                elegidas.append(f"{f} [{num}]"); vistas.add(f)
            if len(elegidas) == n:
                break
        return " ".join(elegidas)


def mostrar(pregunta, rag, k=5):
    texto, hits, modo = rag.responder(pregunta, k)
    print(f"\nPregunta: {pregunta}\nRespuesta ({modo}): {texto}\nFuentes:")
    for h in hits:
        print(f"  [{h['n']}] {h['doc']} · {h['sec'][:60]} · {h['lang']} · similitud {h['score']:.3f}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "indexar":
        indexar()
    else:
        rag = RAG()
        preguntas = sys.argv[1:] or [
            "¿Qué métodos se confrontan y qué supuesto de identificación tiene cada uno?",
            "Why is the association not significant in the Pacific region?",
            "¿Cómo cambió la relación entre internet y participación durante la pandemia?",
        ]
        for q in preguntas:
            mostrar(q, rag)
