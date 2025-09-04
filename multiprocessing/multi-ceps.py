import time
import requests
import json
import logging
from multiprocessing import Pool, cpu_count

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)


def consulta_cep(cep: str):
    url = f"https://brasilapi.com.br/api/cep/v1/{cep}"
    try:
        resp = requests.get(url, timeout=5)

        if resp.status_code == 200:
            data = resp.json()
            logger.debug(f"CEP {cep} válido: {data.get('city')} - {data.get('state')}")
            return data
        elif resp.status_code == 404:
            logger.warning(f"CEP {cep} não encontrado (404).")
            return {"cep": cep, "erro": True, "status": 404}
        else:
            logger.error(f"Erro {resp.status_code} ao consultar CEP {cep}")
            return {"cep": cep, "erro": True, "status": resp.status_code}

    except requests.Timeout:
        logger.error(f"Timeout ao consultar CEP {cep}")
        return {"cep": cep, "erro": True, "mensagem": "timeout"}
    except requests.RequestException as e:
        logger.error(f"Erro de rede ao consultar CEP {cep}: {e}")
        return {"cep": cep, "erro": True, "mensagem": str(e)}
    except Exception as e:
        logger.exception(f"Erro inesperado ao consultar CEP {cep}")
        return {"cep": cep, "erro": True, "mensagem": str(e)}


def carregar_ceps(arquivo="./ceps.json"):
    with open(arquivo, "r", encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    start_time = time.time()

    ceps = carregar_ceps("./multiprocessing/ceps.json")

    processos = min(8, cpu_count())
    logger.info(f"Iniciando consulta de {len(ceps)} CEPs com {processos} processos...")

    resultados = []
    with Pool(processes=processos) as pool:
        for idx, r in enumerate(pool.imap_unordered(consulta_cep, ceps, chunksize=20), 1):
            resultados.append(r)

            if not r.get("erro"):
                logger.info(f"[{idx}/{len(ceps)}] ✔️ CEP válido: {r['cep']} - {r.get('city')} ({r.get('state')})")
            else:
                logger.debug(f"[{idx}/{len(ceps)}] ❌ CEP inválido/erro: {r['cep']}")

    validos = [r for r in resultados if not r.get("erro")]

    logger.info(f"\n🔎 Total consultado: {len(resultados)}")
    logger.info(f"✔️ Total válidos: {len(validos)}")

    elapsed_time = time.time() - start_time
    logger.info(f"⏱️ Tempo total de execução: {elapsed_time:.2f} segundos")
