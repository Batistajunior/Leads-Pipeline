output "topic" {
  description = "Nome do tópico Pub/Sub"
  value       = google_pubsub_topic.leads_raw.name
}

output "dataset" {
  description = "Dataset criado no BigQuery"
  value       = google_bigquery_dataset.ds.dataset_id
}

output "dataflow_bucket" {
  description = "Bucket criado para Dataflow (staging/temp)"
  value       = google_storage_bucket.dataflow_bucket.name
}
