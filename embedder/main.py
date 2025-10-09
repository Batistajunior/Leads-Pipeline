import os, time
import pandas as pd
from google.cloud import bigquery
from google.cloud import aiplatform

PROJECT = os.getenv("PROJECT_ID", "PROJECT_ID")
LOCATION = os.getenv("LOCATION", "us-central1")
DATASET  = os.getenv("DATASET", "leads")
SRC_TABLE = f"{PROJECT}.{DATASET}.sv_leads_clean"
DST_TABLE = f"{PROJECT}.{DATASET}.gd_leads_embeddings"

# Vertex AI embedding model name (ajuste se necessário)
EMBED_MODEL = "text-embedding-004"

def get_batches(client, limit=1000):
    query = f"""
    SELECT lead_id, lead_description, lead_source, country
    FROM `{SRC_TABLE}`
    WHERE lead_description IS NOT NULL AND length(lead_description) > 0
      AND lead_id NOT IN (SELECT lead_id FROM `{DST_TABLE}`)
    LIMIT {limit}
    """
    return client.query(query).to_dataframe()

def upsert_embeddings(client, df):
    # BigQuery suporta VECTOR<768>: insere via SQL com array de FLOAT64
    # Aqui, usamos API Python com parâmetro struct.
    rows = []
    for _, r in df.iterrows():
        rows.append({
          "lead_id": r["lead_id"],
          "lead_description": r["lead_description"],
          "embedding": r["embedding"],  # list[float] de tamanho 768
          "lead_source": r["lead_source"],
          "country": r["country"],
          "created_at": pd.Timestamp.utcnow().to_pydatetime()
        })
    client.insert_rows_json(DST_TABLE, rows)

def main():
    aiplatform.init(project=PROJECT, location=LOCATION)
    bq = bigquery.Client(project=PROJECT)
    # carrega o modelo de embeddings
    from vertexai.language_models import TextEmbeddingModel
    model = TextEmbeddingModel.from_pretrained(EMBED_MODEL)

    while True:
        df = get_batches(bq, limit=500)
        if df.empty:
            print("No pending rows. Done.")
            break
        # gera embeddings
        embeddings = model.get_embeddings(texts=df["lead_description"].tolist())
        vecs = [e.values for e in embeddings]  # list[list[float]]
        df["embedding"] = vecs
        upsert_embeddings(bq, df)
        print(f"Upserted {len(df)} embeddings")
        time.sleep(2)

if __name__ == "__main__":
    main()
