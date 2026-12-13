import psycopg
import json
import hashlib
from psycopg.types.json import Jsonb

DATABASE_URL = "host=localhost port=5432 dbname=wobs user=postgres password=1234"


records = json.load(open('data/raw/wobs_raw.json', encoding='utf-8'))


with psycopg.connect(DATABASE_URL) as conn:
    with conn.cursor() as cur:
        with cur.copy("""COPY bronze_wobs(source_id, content_hash, raw_data) FROM STDIN""") as copy:
            for record in records:
                conteudo = json.dumps(
                    record,
                    sort_keys=True,
                    ensure_ascii=False
                )
                content_hash = hashlib.sha256(
                    conteudo.encode("utf-8")
                ).hexdigest()
                copy.write_row((str(record['id']), content_hash,
                                Jsonb(record)))
