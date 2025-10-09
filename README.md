🧠 Leads Pipeline — GCP Streaming + Dataflow + BigQuery + dbt + Vertex AI
📌 Visão Geral

O Leads Pipeline é uma arquitetura moderna de ingestão, processamento e análise de leads de marketing em tempo real, construída sobre o Google Cloud Platform.
O projeto captura eventos de leads via Pub/Sub, processa-os com Dataflow (Apache Beam), armazena e modela dados no BigQuery com dbt, e permite consultas inteligentes via FastAPI + Vertex AI.



📱 Origem dos Leads (CRM / Formulário / Script)
        │
        ▼
  Pub/Sub  →  tópico: leads.raw
        │
        ▼
  Dataflow (Apache Beam)
        │
        ▼
  BigQuery  ──►  br_leads_raw  (Bronze)
                sv_leads_clean (Silver)
                gd_leads_kpis  (Gold)
        │
        ▼
  dbt  →  Modelagem SQL / KPIs
        │
        ▼
  FastAPI + Vertex AI  →  Perguntas inteligentes sobre leads



⚙️ Pré-requisitos

Projeto GCP ativo (ex: batista-393221)

SDKs instalados:

gcloud init
gcloud auth login
pip install apache-beam[gcp] dbt-bigquery fastapi uvicorn google-cloud-pubsub google-cloud-bigquery google-cloud-aiplatform


Instale as dependências:

pip install apache-beam[gcp] dbt-bigquery fastapi uvicorn google-cloud-pubsub google-cloud-bigquery google-cloud-aiplatform


Crie o bucket para o Dataflow:

gsutil mb -l us-central1 gs://batista-bigquery-export

🗂️ Estrutura do Projeto
leads-pipeline/
│
├── dataflow/
│   └── streaming_pipeline.py        # Ingestão em tempo real (Pub/Sub → BigQuery)
│
├── dbt/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   └── models/
│       ├── bronze/br_leads_raw.sql
│       ├── silver/sv_leads_clean.sql
│       └── gold/gd_leads_kpis.sql
│
├── api/
│   ├── main.py                      # FastAPI + Vertex AI (consultas inteligentes)
│   └── requirements.txt
│
├── simulate_leads.py                # Simulador de eventos Pub/Sub
└── README.md

🚀 1️⃣ Criar o Pub/Sub
gcloud pubsub topics create leads.raw
gcloud pubsub subscriptions create leads.raw.sub --topic=leads.raw


Publicar uma mensagem de teste:

gcloud pubsub topics publish leads.raw --message '{
  "event_ts":"2025-10-09T18:00:00Z",
  "lead_id":"L001",
  "lead_source":"LinkedIn",
  "country":"Brazil",
  "age":32,
  "revenue":150000.0,
  "lead_description":"Lead brasileiro interessado em soluções SaaS.",
  "converted":true
}'

🧮 2️⃣ Criar Dataset no BigQuery
bq --location=US mk --dataset batista-393221:leads

Testar localmente:
python streaming_pipeline.py --runner_mode=auto

⚙️ 3️⃣ Rodar o Pipeline de Streaming no Dataflow

py -3.10 -m venv venv310

.\venv310\Scripts\activate

Dentro da pasta dataflow/:

python streaming_pipeline.py `
  --project=batista-393221 `
  --region=us-central1 `
  --runner=DataflowRunner `
  --input_topic=projects/batista-393221/topics/leads.raw `
  --output_table=batista-393221:leads.br_leads_raw `
  --temp_location=gs://batista-bigquery-export/temp `
  --staging_location=gs://batista-bigquery-export/staging


Verificar no BigQuery:

SELECT * FROM `batista-393221.leads.br_leads_raw` ORDER BY ingest_ts DESC LIMIT 10;

🧱 4️⃣ Modelagem com dbt
Inicializar e testar conexão
cd dbt
dbt debug

Executar build completo (Bronze → Silver → Gold)
dbt build


Tabelas criadas:

br_leads_raw → dados crus

sv_leads_clean → dados limpos

gd_leads_kpis → KPIs agregados

🤖 5️⃣ Consultas Inteligentes com IA (FastAPI + Vertex AI)

Dentro da pasta api/:

Rodar localmente:

uvicorn main:app --reload --port 8080


Acesse a documentação interativa:
👉 http://127.0.0.1:8080/docs

Exemplo de requisição:
POST /ask
{
  "query": "Quais leads do Brasil tiveram maior receita?",
  "country": "Brazil",
  "lead_source": "LinkedIn",
  "k": 5
}


A API:

Gera embeddings (text-embedding-004)

Busca similaridade em gd_leads_embeddings

Usa Gemini 1.5-flash para gerar resposta com contexto real dos leads

🧰 6️⃣ Simulador de Leads (opcional)

Crie o arquivo simulate_leads.py:

import json, time
from google.cloud import pubsub_v1

publisher = pubsub_v1.PublisherClient()
topic_path = publisher.topic_path("batista-393221", "leads.raw")

for i in range(5):
    lead = {
        "event_ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "lead_id": f"L{i+100}",
        "lead_source": "LinkedIn",
        "country": "Brazil",
        "age": 25+i,
        "revenue": 100000 + (i*5000),
        "lead_description": f"Simulação automática {i}",
        "converted": bool(i % 2)
    }
    publisher.publish(topic_path, json.dumps(lead).encode("utf-8"))
    print(f"📨 Publicado: {lead}")
    time.sleep(1)


Rodar:

python simulate_leads.py

📊 7️⃣ Consultas Analíticas no BigQuery
SELECT
  country,
  lead_source,
  COUNT(*) AS total_leads,
  AVG(revenue) AS receita_media,
  SUM(CASE WHEN converted THEN 1 ELSE 0 END)/COUNT(*) AS taxa_conversao
FROM `batista-393221.leads.sv_leads_clean`
GROUP BY 1,2
ORDER BY receita_media DESC;



🧾 Resumo Técnico
Camada	Tecnologia	Função
Ingestão	Pub/Sub	Recebe eventos JSON de leads
Processamento	Dataflow (Apache Beam)	Decodifica e grava no BigQuery
Armazenamento	BigQuery	Dataset analítico
Transformação	dbt	Modelagem (Bronze/Silver/Gold)
Exposição	FastAPI + Vertex AI	Consultas em linguagem natural
Simulação	Python + Pub/Sub SDK	Geração automática de eventos
🏁 Resultado Final

✅ Pipeline 100% funcional e escalável:

Leads em tempo real chegam via Pub/Sub

São processados no Dataflow

Gravados e modelados no BigQuery via dbt

Consultados com IA generativa (Vertex AI)

👨‍💻 Autor

Antonio Carlos Batista Junior
🧠 Engenheiro de Dados | Especialista em MLOps | GCP | Databricks | Big Data
📧 junior.engenheirobatista@gmail.com

🔗 linkedin.com/in/antonio-carlos-a5367494


---

✅ **Instruções:**  
1. Copie **todo o bloco acima (incluindo as primeiras e últimas crases)**.  
2. Cole no arquivo `README.md` da raiz do seu projeto.  
3. O GitHub renderiza automaticamente com ícones, blocos de código e formatação.  

Quer que eu te gere logo em seguida o `streaming_pipeline.py` e `main.py` organizados no mesmo padrão para subir junto com esse README?
