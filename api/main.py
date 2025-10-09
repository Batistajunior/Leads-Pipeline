import os
from fastapi import FastAPI
from pydantic import BaseModel
from google.cloud import bigquery, aiplatform
from vertexai.generative_models import GenerativeModel

# =========================
# CONFIGURAÇÕES DO PROJETO
# =========================
PROJECT = os.getenv("PROJECT_ID", "batista-393221")
LOCATION = os.getenv("LOCATION", "us-central1")
DATASET = os.getenv("DATASET", "leads")
TABLE_EMB = f"{PROJECT}.{DATASET}.gd_leads_embeddings"

EMBED_MODEL = "text-embedding-004"
GEN_MODEL = "gemini-1.5-flash-002"

# =========================
# INICIALIZAÇÕES
# =========================
app = FastAPI(title="Leads Intelligence API 🚀")

# Inicializa clientes
bq = bigquery.Client(project=PROJECT)
aiplatform.init(project=PROJECT, location=LOCATION)

# =========================
# MODELO DE REQUISIÇÃO
# =========================
class Ask(BaseModel):
    query: str
    country: str | None = None
    lead_source: str | None = None
    k: int = 8


# =========================
# EMBEDDING DE TEXTO
# =========================
def embed_text(text: str):
    """Gera o embedding do texto com Vertex AI."""
    from vertexai.language_models import TextEmbeddingModel
    model = TextEmbeddingModel.from_pretrained(EMBED_MODEL)
    vec = model.get_embeddings([text])[0].values
    return vec


# =========================
# CONSULTA SEMÂNTICA NO BIGQUERY
# =========================
def bq_vector_search(q_vec, k=8, country=None, lead_source=None):
    """Executa busca vetorial no BigQuery."""
    base = f"""
    SELECT
      lead_id,
      lead_description,
      country,
      lead_source,
      COSINE_DISTANCE(embedding, @q) AS score
    FROM `{TABLE_EMB}`
    WHERE 1=1
    """

    # Filtros dinâmicos
    if country:
        base += " AND country = @country"
    if lead_source:
        base += " AND lead_source = @lead_source"

    base += " ORDER BY score ASC LIMIT @k"

    params = [
        bigquery.ArrayQueryParameter("q", "FLOAT64", q_vec),
        bigquery.ScalarQueryParameter("k", "INT64", k)
    ]

    if country:
        params.append(bigquery.ScalarQueryParameter("country", "STRING", country))
    if lead_source:
        params.append(bigquery.ScalarQueryParameter("lead_source", "STRING", lead_source))

    job_config = bigquery.QueryJobConfig(query_parameters=params)
    job = bq.query(base, job_config=job_config)
    return job.result()


# =========================
# ENDPOINT PRINCIPAL
# =========================
@app.post("/ask")
def ask(body: Ask):
    """Recebe uma pergunta, busca contextos similares no BigQuery e responde com Gemini."""
    q_vec = embed_text(body.query)
    rows = bq_vector_search(q_vec, k=body.k, country=body.country, lead_source=body.lead_source)

    chunks = [
        f"[{r.lead_id} | {r.country}/{r.lead_source}] {r.lead_description[:500]}"
        for r in rows
    ]

    context = "\n\n".join(chunks)
    prompt = (
        "Você é um assistente de análise de leads. "
        "Resuma e responda com base nos dados a seguir, "
        "mantendo um tom objetivo e incluindo os IDs entre colchetes como citações.\n\n"
        f"{context}\n\nPergunta: {body.query}\nResposta:"
    )

    model = GenerativeModel(GEN_MODEL)
    response = model.generate_content(prompt)
    return {"answer": response.text, "sources": chunks}


# =========================
# ENDPOINT DE SAÚDE
# =========================
@app.get("/")
def health_check():
    """Verifica se a API está online e conectada ao GCP."""
    return {
        "status": "online ✅",
        "project": PROJECT,
        "dataset": DATASET,
        "location": LOCATION
    }
