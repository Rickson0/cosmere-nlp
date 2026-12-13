import json
import time
from pathlib import Path
from urllib.parse import urljoin

import requests


# Configurações
BASE_URL = "https://wob.coppermind.net/api"
ENDPOINT = "entry"

PAGE_SIZE = 50
MAX_ATTEMPTS = 3
TIMEOUT = 15

RETRY_DELAY = 5
RATE_LIMIT_WAIT = 30

HEADERS = {
    "User-Agent": (
        "cosmere-nlp/0.1 "
        "(+https://github.com/Rickson0/cosmere_nlp; "
        "contact: ricksonkeu@gmail.com)"
    ),
    "Accept": "application/json",
}

# Raiz do projeto
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Arquivo de saída
OUTPUT_PATH = PROJECT_ROOT / "data" / "raw" / "wobs_raw.json"


def esperar_retry(response, tentativa):
    """
    Define quanto tempo esperar antes de tentar novamente.
    Respeita Retry-After quando a API fornece essa informação.
    """
    if response is not None and response.status_code == 429:
        retry_after = response.headers.get("Retry-After")

        if retry_after:
            try:
                return float(retry_after)
            except ValueError:
                pass

        return RATE_LIMIT_WAIT

    return RETRY_DELAY * (2 ** (tentativa - 1))


def requisitar_pagina(session, url, pagina):
    """
    Faz uma requisição HTTP com tentativas de recuperação.
    """

    for tentativa in range(1, MAX_ATTEMPTS + 1):

        try:
            response = session.get(
                url,
                timeout=TIMEOUT
            )

        except requests.RequestException as erro:

            if tentativa == MAX_ATTEMPTS:
                raise RuntimeError(
                    f"Falha na página {pagina}: {erro}"
                ) from erro

            espera = esperar_retry(None, tentativa)

            print(
                f"Erro na página {pagina}: {erro}. "
                f"Tentativa {tentativa}/{MAX_ATTEMPTS}. "
                f"Aguardando {espera}s..."
            )

            time.sleep(espera)
            continue

        # Limite de requisições da API
        if response.status_code == 429:

            if tentativa == MAX_ATTEMPTS:
                raise RuntimeError(
                    f"Limite de requisições atingido "
                    f"na página {pagina}."
                )

            espera = esperar_retry(response, tentativa)

            print(
                f"429 na página {pagina}. "
                f"Aguardando {espera}s..."
            )

            time.sleep(espera)
            continue

        # Erros temporários do servidor
        if 500 <= response.status_code <= 599:

            if tentativa == MAX_ATTEMPTS:
                raise RuntimeError(
                    f"Erro HTTP {response.status_code} "
                    f"na página {pagina}."
                )

            espera = esperar_retry(response, tentativa)

            print(
                f"Erro HTTP {response.status_code} "
                f"na página {pagina}. "
                f"Aguardando {espera}s..."
            )

            time.sleep(espera)
            continue

        # Outros erros HTTP não são tratados como temporários
        response.raise_for_status()

        return response

    raise RuntimeError(f"Falha na página {pagina}.")


def fetch_all(endpoint=ENDPOINT, page_size=PAGE_SIZE):
    """
    Busca todos os registros de um endpoint da API.
    """

    url = f"{BASE_URL}/{endpoint}/?page_size={page_size}"

    entries = []
    pagina = 1
    total_esperado = None

    urls_visitadas = set()

    with requests.Session() as session:

        session.headers.update(HEADERS)

        while url:

            if url in urls_visitadas:
                raise RuntimeError(
                    f"Loop de paginação detectado: {url}"
                )

            urls_visitadas.add(url)

            response = requisitar_pagina(
                session,
                url,
                pagina
            )

            try:
                data = response.json()
            except ValueError as erro:
                raise RuntimeError(
                    f"Resposta JSON inválida na página {pagina}."
                ) from erro

            if not isinstance(data, dict):
                raise RuntimeError(
                    f"Formato inesperado na página {pagina}."
                )

            results = data.get("results")

            if not isinstance(results, list):
                raise RuntimeError(
                    f"Campo 'results' inválido na página {pagina}."
                )

            if pagina == 1:
                total_esperado = data.get("count")

            quantidade = len(results)

            entries.extend(results)

            print(
                f"Página {pagina}: "
                f"+{quantidade} registros "
                f"(total: {len(entries)}/{total_esperado})"
            )

            next_url = data.get("next")

            url = (
                urljoin(response.url, next_url)
                if next_url
                else None
            )

            pagina += 1

            if url:
                time.sleep(0.5)

    if total_esperado is not None and len(entries) != total_esperado:
        print(
            f"ATENÇÃO: a API informou {total_esperado} registros, "
            f"mas foram recebidos {len(entries)}."
        )

    return entries


def save_snapshot(entries):
    """
    Salva o resultado em JSON.
    A gravação temporária evita substituir o snapshot
    válido por um arquivo incompleto em caso de falha.
    """

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_path = OUTPUT_PATH.with_suffix(".json.tmp")

    with temporary_path.open("w", encoding="utf-8") as arquivo:

        json.dump(
            entries,
            arquivo,
            ensure_ascii=False,
            indent=2
        )

    temporary_path.replace(OUTPUT_PATH)

    print(f"Snapshot salvo em: {OUTPUT_PATH}")


def extract_and_save():
    """
    Função principal da extração.

    Retorna apenas metadados, não o dataset inteiro.
    Isso será útil quando integrarmos com o Airflow.
    """

    print("Iniciando extração dos WoBs...")

    entries = fetch_all()

    save_snapshot(entries)

    resultado = {
        "total_registros": len(entries),
        "arquivo": str(OUTPUT_PATH)
    }

    print(f"Extração concluída: {len(entries)} registros.")

    return resultado


if __name__ == "__main__":
    resultado = extract_and_save()
    print(resultado)
