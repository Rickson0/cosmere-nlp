from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta
import httpx
import polars as pl

from airflow.sdk import dag, task
from airflow.providers.postgres.hooks.postgres import PostgresHook

ARCANUM_API_URL = "https://wob.coppermind.net/api/entry/"
POSTGRES_CONN_ID = "postgres_cosmere"

default_args = {
    "owner": "rickson",
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
}


def _canonical_hash(payload: dict) -> str:
    """Gera SHA-256 determinístico do JSON bruto para deduplicação no Bronze."""
    serialized = json.dumps(
        payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


@dag(
    dag_id="arcanum_schema_pipeline",
    description="Pipeline Bronze -> Silver -> Gold/Relacional no Airflow SDK (Airflow 3+)",
    schedule="@weekly",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["cosmere", "airflow-sdk", "polars", "postgres"],
)
def arcanum_schema_pipeline():

    @task
    def get_last_source_id() -> int:
        """Busca o maior source_id numérico já inserido em public.bronze_wobs."""
        hook = PostgresHook(postgres_conn_id=POSTGRES_CONN_ID)
        sql = """
        SELECT COALESCE(
            MAX(CASE WHEN source_id ~ '^[0-9]+$' THEN source_id::bigint END),
            0
        )
        FROM public.bronze_wobs;
        """
        row = hook.get_first(sql)
        return int(row[0]) if row else 0

    @task.short_circuit
    def has_new_wobs(last_id: int) -> bool:
        """Interrompe a execução com 'skipped' caso não haja entradas novas na API."""
        resp = httpx.get(
            ARCANUM_API_URL,
            params={"ordering": "-id", "limit": 1},
            timeout=15.0,
        )
        resp.raise_for_status()
        results = resp.json().get("results", [])
        if not results:
            return False

        latest_remote_id = int(results[0]["id"])
        delta = latest_remote_id - last_id
        print(
            f"Último source_id no Bronze: {last_id} | Remoto: {latest_remote_id} | Delta: {delta}"
        )
        return delta > 0

    @task
    def ingest_bronze_wobs(last_id: int) -> list[str]:
        """Baixa os registros com id > last_id e insere com deduplicação em public.bronze_wobs."""
        fetched = []
        next_url = f"{ARCANUM_API_URL}?ordering=-id&limit=100"

        with httpx.Client(timeout=20.0) as client:
            while next_url:
                resp = client.get(next_url)
                resp.raise_for_status()
                data = resp.json()

                stop = False
                for entry in data.get("results", []):
                    entry_id = int(entry["id"])
                    if entry_id <= last_id:
                        stop = True
                        break
                    fetched.append(entry)

                if stop:
                    break
                next_url = data.get("next")

        if not fetched:
            return []

        df_bronze = pl.DataFrame(
            [
                {
                    "source_id": str(item["id"]),
                    "content_hash": _canonical_hash(item),
                    "raw_data": json.dumps(item, ensure_ascii=False),
                }
                for item in fetched
            ]
        ).unique(subset=["source_id", "content_hash"], keep="first")

        rows = [
            (r["source_id"], r["content_hash"], r["raw_data"])
            for r in df_bronze.iter_rows(named=True)
        ]

        insert_sql = """
        INSERT INTO public.bronze_wobs (source_id, content_hash, raw_data)
        VALUES (%s, %s, %s::jsonb)
        ON CONFLICT (source_id, content_hash) DO NOTHING;
        """

        hook = PostgresHook(postgres_conn_id=POSTGRES_CONN_ID)
        conn = hook.get_conn()
        try:
            with conn.cursor() as cur:
                cur.executemany(insert_sql, rows)
            conn.commit()
        finally:
            conn.close()

        source_ids = df_bronze["source_id"].to_list()
        print(f"Bronze processou {len(source_ids)} source_ids.")
        return source_ids

    @task
    def build_silver_tables(source_ids: list[str]) -> list[str]:
        """Normaliza com Polars e popula silver_wobs, silver_wob_lines e silver_wob_tags."""
        if not source_ids:
            return []

        hook = PostgresHook(postgres_conn_id=POSTGRES_CONN_ID)
        conn = hook.get_conn()

        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT record_id, source_id, content_hash, raw_data::text, ingested_at
                    FROM public.bronze_wobs
                    WHERE source_id = ANY(%s)
                    ORDER BY record_id ASC;
                    """,
                    (source_ids,),
                )
                bronze_rows = cur.fetchall()

            if not bronze_rows:
                return []

            df_b = pl.DataFrame(
                [
                    {
                        "bronze_record_id": r[0],
                        "source_id": r[1],
                        "content_hash": r[2],
                        "raw_json": json.loads(r[3]),
                        "ingested_at": r[4],
                    }
                    for r in bronze_rows
                ]
            ).unique(subset=["source_id"], keep="last")

            silver_wobs_records = []
            silver_lines_records = []
            silver_tags_records = []

            for row in df_b.iter_rows(named=True):
                sid = row["source_id"]
                payload = row["raw_json"]

                silver_wobs_records.append(
                    (
                        row["bronze_record_id"],
                        sid,
                        row["content_hash"],
                        json.dumps(payload, ensure_ascii=False),
                        row["ingested_at"],
                    )
                )

                raw_lines = payload.get("lines") or []
                for idx, ln in enumerate(raw_lines, start=1):
                    if isinstance(ln, dict):
                        speaker = (ln.get("speaker") or "Unknown").strip()
                        text = (ln.get("text") or "").strip()
                    else:
                        speaker = "Unknown"
                        text = str(ln).strip()
                    silver_lines_records.append((sid, idx, speaker, text))

                raw_tags = payload.get("tags") or []
                for t_idx, tg in enumerate(raw_tags, start=1):
                    tag_name = (
                        tg.get("name") if isinstance(tg, dict) else str(tg)
                    ).strip()
                    if tag_name:
                        silver_tags_records.append((sid, t_idx, tag_name))

            with conn.cursor() as cur:
                cur.executemany(
                    """
                    INSERT INTO public.silver_wobs (
                        bronze_record_id, source_id, content_hash, raw_data, ingested_at
                    )
                    VALUES (%s, %s, %s, %s::jsonb, %s)
                    ON CONFLICT (source_id) DO UPDATE SET
                        bronze_record_id = EXCLUDED.bronze_record_id,
                        content_hash     = EXCLUDED.content_hash,
                        raw_data         = EXCLUDED.raw_data,
                        ingested_at      = EXCLUDED.ingested_at;
                    """,
                    silver_wobs_records,
                )

                if silver_lines_records:
                    cur.executemany(
                        """
                        INSERT INTO public.silver_wob_lines (
                            source_id, line_number, speaker, line_text
                        )
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (source_id, line_number) DO UPDATE SET
                            speaker   = EXCLUDED.speaker,
                            line_text = EXCLUDED.line_text;
                        """,
                        silver_lines_records,
                    )

                if silver_tags_records:
                    cur.executemany(
                        """
                        INSERT INTO public.silver_wob_tags (
                            source_id, tag_number, tag
                        )
                        VALUES (%s, %s, %s)
                        ON CONFLICT (source_id, tag_number) DO UPDATE SET
                            tag = EXCLUDED.tag;
                        """,
                        silver_tags_records,
                    )

            conn.commit()
        finally:
            conn.close()

        return source_ids

    @task
    def load_gold_relational(source_ids: list[str]) -> dict:
        """Consolida events, wobs, lines, tags e wob_tags no PostgreSQL."""
        if not source_ids:
            return {"wobs_loaded": 0}

        hook = PostgresHook(postgres_conn_id=POSTGRES_CONN_ID)
        conn = hook.get_conn()

        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT source_id, raw_data::text
                    FROM public.silver_wobs
                    WHERE source_id = ANY(%s);
                    """,
                    (source_ids,),
                )
                sw_rows = cur.fetchall()

                cur.execute(
                    """
                    SELECT source_id, line_number, speaker, line_text
                    FROM public.silver_wob_lines
                    WHERE source_id = ANY(%s)
                    ORDER BY source_id, line_number;
                    """,
                    (source_ids,),
                )
                sl_rows = cur.fetchall()

                cur.execute(
                    """
                    SELECT source_id, tag_number, tag
                    FROM public.silver_wob_tags
                    WHERE source_id = ANY(%s)
                    ORDER BY source_id, tag_number;
                    """,
                    (source_ids,),
                )
                st_rows = cur.fetchall()

            events_map: dict[int, tuple[int, str | None, str | None]] = {}
            wobs_records = []

            for sid_str, raw_text in sw_rows:
                if not sid_str.isdigit():
                    continue
                wob_id = int(sid_str)
                payload = json.loads(raw_text)

                ev = payload.get("event") if isinstance(
                    payload.get("event"), dict) else {}
                event_id = int(ev.get("id") or payload.get("event_id") or 0)
                event_name = ev.get("name") or payload.get("event_name")
                event_date = payload.get("event_date") or ev.get("date")
                wob_date = payload.get("date")
                paraphrased = bool(payload.get("paraphrased", False))

                if event_id > 0:
                    events_map[event_id] = (event_id, event_name, event_date)
                    wobs_records.append(
                        (wob_id, event_id, event_date, wob_date, paraphrased)
                    )

            with conn.cursor() as cur:
                if events_map:
                    cur.executemany(
                        """
                        INSERT INTO public.events (id, name, event_date)
                        VALUES (%s, %s, %s::date)
                        ON CONFLICT (id) DO UPDATE SET
                            name       = COALESCE(EXCLUDED.name, public.events.name),
                            event_date = COALESCE(EXCLUDED.event_date, public.events.event_date);
                        """,
                        list(events_map.values()),
                    )

                if wobs_records:
                    cur.executemany(
                        """
                        INSERT INTO public.wobs (id, event_id, event_date, date, paraphrased)
                        VALUES (%s, %s, %s::date, %s::date, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            event_id    = EXCLUDED.event_id,
                            event_date  = EXCLUDED.event_date,
                            date        = EXCLUDED.date,
                            paraphrased = EXCLUDED.paraphrased;
                        """,
                        wobs_records,
                    )

                lines_records = []
                for sid_str, line_num, speaker, line_text in sl_rows:
                    if not sid_str.isdigit():
                        continue
                    wob_id = int(sid_str)
                    line_pk = wob_id * 10_000 + int(line_num)
                    lines_records.append((line_pk, wob_id, speaker, line_text))

                if lines_records:
                    cur.executemany(
                        """
                        INSERT INTO public.lines (id, wob_id, speaker, text)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            wob_id  = EXCLUDED.wob_id,
                            speaker = EXCLUDED.speaker,
                            text    = EXCLUDED.text;
                        """,
                        lines_records,
                    )

                unique_tags = sorted({t[2] for t in st_rows if t[2]})
                tag_id_map: dict[str, int] = {}

                for tag_name in unique_tags:
                    cur.execute(
                        "SELECT id FROM public.tags WHERE name = %s;",
                        (tag_name,),
                    )
                    existing = cur.fetchone()
                    if existing:
                        tag_id_map[tag_name] = int(existing[0])
                    else:
                        cur.execute(
                            """
                            INSERT INTO public.tags (id, name)
                            VALUES (
                                (SELECT COALESCE(MAX(id), 0) + 1 FROM public.tags),
                                %s
                            )
                            RETURNING id;
                            """,
                            (tag_name,),
                        )
                        new_id = cur.fetchone()[0]
                        tag_id_map[tag_name] = int(new_id)

                wob_tag_pairs = set()
                for sid_str, _, tag_name in st_rows:
                    if sid_str.isdigit() and tag_name in tag_id_map:
                        wob_tag_pairs.add((int(sid_str), tag_id_map[tag_name]))

                if wob_tag_pairs:
                    cur.executemany(
                        """
                        INSERT INTO public.wob_tags (wob_id, tags_id)
                        VALUES (%s, %s)
                        ON CONFLICT (wob_id, tags_id) DO NOTHING;
                        """,
                        list(wob_tag_pairs),
                    )

            conn.commit()
        finally:
            conn.close()

        return {
            "wobs_loaded": len(wobs_records),
            "lines_loaded": len(lines_records),
            "wob_tags_loaded": len(wob_tag_pairs),
        }

    last_id = get_last_source_id()
    should_run = has_new_wobs(last_id)
    bronze_ids = ingest_bronze_wobs(last_id)
    silver_ids = build_silver_tables(bronze_ids)

    should_run >> bronze_ids
    load_gold_relational(silver_ids)


arcanum_schema_pipeline()
