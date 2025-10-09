import json
import time
import pandas as pd
from google.cloud import pubsub_v1

# --- 1. Configurações ---
PROJECT_ID = "bjunior"
TOPIC_ID = "leads.raw"

# --- 2. Carrega dataset local ---
print("📦 Carregando dataset de leads localmente...")
file_path = r"C:\Users\junio\Downloads\SampleData.csv"

# Lê o CSV com tratamento para colunas de tipos mistos
df = pd.read_csv(file_path, encoding="latin1", low_memory=False)
print(f"✅ Dataset carregado: {len(df)} linhas")

# --- 2.1 Normaliza colunas numéricas ---
# Converte valores inválidos para NaN (evita erro ao converter)
df["Age"] = pd.to_numeric(df.get("Age", pd.Series()), errors="coerce")
df["Revenue"] = pd.to_numeric(df.get("Revenue", pd.Series()), errors="coerce")

print(f"Total de linhas após limpeza: {len(df)}")

# --- 3. Cria publisher ---
publisher = pubsub_v1.PublisherClient()
topic_path = publisher.topic_path(PROJECT_ID, TOPIC_ID)

# --- 4. Publica mensagens no Pub/Sub ---
print("🚀 Enviando mensagens para o Pub/Sub...")

for _, row in df.iterrows():
    message = {
        "event_ts": pd.Timestamp.now().isoformat(),
        "lead_id": str(row.get("Lead ID", "")),
        "lead_source": str(row.get("Lead Source", "")),
        "country": str(row.get("Country", "")),
        "age": int(row["Age"]) if not pd.isna(row["Age"]) else None,
        "revenue": float(row["Revenue"]) if not pd.isna(row["Revenue"]) else None,
        "lead_description": str(row.get("Lead Description", "")),
        "converted": bool(row.get("Converted", False)),
    }

    # Converte o dicionário em JSON e envia para o Pub/Sub
    data = json.dumps(message).encode("utf-8")
    publisher.publish(topic_path, data=data)

    # Intervalo entre mensagens (pode ajustar)
    time.sleep(0.05)

print("✅ Publicação concluída com sucesso!")
