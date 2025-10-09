import json
import argparse
import apache_beam as beam
from apache_beam.options.pipeline_options import PipelineOptions, StandardOptions

# -------------------------------------------------------------------
# 🎛️ Configurações do pipeline
# -------------------------------------------------------------------
class CustomOptions(PipelineOptions):
    @classmethod
    def _add_argparse_args(cls, parser):
        parser.add_argument(
            "--input_topic",
            default="projects/batista-393221/topics/leads.raw",
            help="Tópico Pub/Sub de entrada"
        )
        parser.add_argument(
            "--output_table",
            default="batista-393221:leads.br_leads_raw",
            help="Tabela de saída no BigQuery (formato: projeto:dataset.tabela)"
        )

# -------------------------------------------------------------------
# 🧩 Transformação: decodificar e validar mensagens
# -------------------------------------------------------------------
class ParsePubSubMessage(beam.DoFn):
    def process(self, element, timestamp=beam.DoFn.TimestampParam):
        try:
            # Decodifica mensagem JSON recebida do Pub/Sub
            message = json.loads(element.decode("utf-8"))

            parsed = {
                "event_ts": message.get("event_ts"),
                "lead_id": str(message.get("lead_id", "")),
                "lead_source": message.get("lead_source", ""),
                "country": message.get("country", ""),
                "age": int(message.get("age", 0)) if message.get("age") not in [None, ""] else None,
                "revenue": float(message.get("revenue", 0)) if message.get("revenue") not in [None, ""] else None,
                "lead_description": message.get("lead_description", ""),
                "converted": bool(message.get("converted", False)),
                # Captura o timestamp real de ingestão no pipeline
                "ingest_ts": str(timestamp.to_rfc3339()),
            }

            print(f"✅ Mensagem processada com sucesso: {parsed}")
            yield parsed

        except Exception as e:
            print(f"⚠️ Erro ao processar mensagem: {e}")
            return []

# -------------------------------------------------------------------
# 🚀 Execução principal do pipeline
# -------------------------------------------------------------------
def run(argv=None):
    parser = argparse.ArgumentParser()
    known_args, pipeline_args = parser.parse_known_args(argv)

    pipeline_options = PipelineOptions(pipeline_args)
    pipeline_options.view_as(StandardOptions).streaming = True
    custom_options = pipeline_options.view_as(CustomOptions)

    # Esquema BigQuery
    schema = {
        "fields": [
            {"name": "event_ts", "type": "TIMESTAMP", "mode": "NULLABLE"},
            {"name": "lead_id", "type": "STRING", "mode": "NULLABLE"},
            {"name": "lead_source", "type": "STRING", "mode": "NULLABLE"},
            {"name": "country", "type": "STRING", "mode": "NULLABLE"},
            {"name": "age", "type": "INTEGER", "mode": "NULLABLE"},
            {"name": "revenue", "type": "FLOAT", "mode": "NULLABLE"},
            {"name": "lead_description", "type": "STRING", "mode": "NULLABLE"},
            {"name": "converted", "type": "BOOLEAN", "mode": "NULLABLE"},
            {"name": "ingest_ts", "type": "TIMESTAMP", "mode": "NULLABLE"},
        ]
    }

    # Montagem do pipeline
    with beam.Pipeline(options=pipeline_options) as p:
        (
            p
            | "📥 Ler mensagens do Pub/Sub" >> beam.io.ReadFromPubSub(topic=custom_options.input_topic)
            | "🧩 Decodificar mensagens" >> beam.ParDo(ParsePubSubMessage())
            | "💾 Escrever no BigQuery" >> beam.io.WriteToBigQuery(
                table=custom_options.output_table,
                schema=schema,
                write_disposition=beam.io.BigQueryDisposition.WRITE_APPEND,
                create_disposition=beam.io.BigQueryDisposition.CREATE_IF_NEEDED
            )
        )

# -------------------------------------------------------------------
# 🏁 Ponto de entrada
# -------------------------------------------------------------------
if __name__ == "__main__":
    run()
