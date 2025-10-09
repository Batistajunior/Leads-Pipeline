terraform {
  required_version = ">= 1.4.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.34"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# -------------------------------------------------------------------
# 🟢 Pub/Sub - Tópico e Assinatura
# -------------------------------------------------------------------
resource "google_pubsub_topic" "leads_raw" {
  name                       = "leads.raw"
  message_retention_duration = "604800s" # 7 dias
}

resource "google_pubsub_subscription" "leads_raw_sub" {
  name                 = "leads.raw.sub"
  topic                = google_pubsub_topic.leads_raw.name
  ack_deadline_seconds = 20
}

# -------------------------------------------------------------------
# 🟣 BigQuery - Dataset e Tabelas
# -------------------------------------------------------------------
resource "google_bigquery_dataset" "ds" {
  dataset_id                 = var.dataset
  location                   = var.region
  delete_contents_on_destroy = true

  # Evita erro de billing e expiração
  default_table_expiration_ms     = null
  default_partition_expiration_ms = null
}

# --- Tabela Bronze (Raw) ---
resource "google_bigquery_table" "br_leads_raw" {
  dataset_id          = google_bigquery_dataset.ds.dataset_id
  table_id            = "br_leads_raw"
  deletion_protection = false

  time_partitioning {
    type  = "DAY"
    field = "ingest_ts"
  }

  clustering = ["lead_source", "country"]

  schema = jsonencode([
    { name = "event_ts", type = "TIMESTAMP", mode = "REQUIRED" },
    { name = "lead_id", type = "STRING", mode = "REQUIRED" },
    { name = "lead_source", type = "STRING", mode = "NULLABLE" },
    { name = "country", type = "STRING", mode = "NULLABLE" },
    { name = "age", type = "INT64", mode = "NULLABLE" },
    { name = "revenue", type = "FLOAT64", mode = "NULLABLE" },
    { name = "lead_description", type = "STRING", mode = "NULLABLE" },
    { name = "converted", type = "BOOL", mode = "NULLABLE" },
    { name = "ingest_ts", type = "TIMESTAMP", mode = "REQUIRED" },
    { name = "raw_payload", type = "JSON", mode = "NULLABLE" }
  ])
}

# --- Tabela Gold (Embeddings / IA) ---
resource "google_bigquery_table" "gd_leads_embeddings" {
  dataset_id          = google_bigquery_dataset.ds.dataset_id
  table_id            = "gd_leads_embeddings"
  deletion_protection = false

  time_partitioning {
    type  = "DAY"
    field = "created_at"
  }

  clustering = ["lead_source", "country"]

  schema = jsonencode([
    { name = "lead_id", type = "STRING", mode = "REQUIRED" },
    { name = "lead_description", type = "STRING", mode = "REQUIRED" },
    { name = "embedding", type = "FLOAT64", mode = "REPEATED" },
    { name = "lead_source", type = "STRING", mode = "NULLABLE" },
    { name = "country", type = "STRING", mode = "NULLABLE" },
    { name = "created_at", type = "TIMESTAMP", mode = "REQUIRED" }
  ])
}

# -------------------------------------------------------------------
# ☁️ GCS - Bucket para o Dataflow (staging e temp)
# -------------------------------------------------------------------
resource "google_storage_bucket" "dataflow_bucket" {
  name                        = "${var.project_id}-dataflow"
  location                    = var.region
  force_destroy               = true
  uniform_bucket_level_access = true

  versioning {
    enabled = true
  }

  lifecycle_rule {
    action {
      type = "Delete"
    }
    condition {
      age = 30 # Deleta arquivos temporários após 30 dias
    }
  }
}
