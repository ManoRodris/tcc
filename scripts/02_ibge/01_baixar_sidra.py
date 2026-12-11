"""Baixa do SIDRA/IBGE (API apisidra.ibge.gov.br) as tabelas municipais usadas no TCC.

Uso: python 01_baixar_sidra.py <pasta_saida> [codigo_uf=29]
Grava em <pasta_saida>/<nome>.json (resposta bruta) e <nome>.csv (formato longo arrumado).

Tabelas (nível N6 = município, restrito à UF informada; 29 = Bahia):
  pop_estimada      6579  População residente estimada (anual; IBGE não publicou 2022 e 2023)
  censo2022_pop     4709  Censo 2022: população, variação absoluta desde 2010 e taxa de crescimento
  sexo_idade        9514  Censo 2022: população por sexo e grupos quinquenais de idade
  instrucao         10061 Censo 2022: pessoas de 25 anos ou mais por nível de instrução e sexo
  alfabetizacao     9543  Censo 2022: taxa de alfabetização (15 anos ou mais) por sexo
  urbanizacao       9923  Censo 2022: população por situação do domicílio (urbana/rural)
  pib               5938  PIB municipal a preços correntes (mil R$), 2018 em diante
"""
import json, re, sys, time, unicodedata, urllib.request
from pathlib import Path

import pandas as pd

API = "https://apisidra.ibge.gov.br/values"
META = "https://servicodados.ibge.gov.br/api/v3/agregados/{}/metadados"
UA = {"User-Agent": "Mozilla/5.0 (pesquisa academica)"}


def get_json(url, tentativas=4):
    for t in range(1, tentativas + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            erro = e
            time.sleep(5 * t)
    raise RuntimeError(f"falha em {url}: {erro!r}")


def faixas_quinquenais_idade():
    """IDs da classificação 287 (Idade) da tabela 9514 que são grupos de 5 anos (0 a 4 ... 95 a 99) e 100+."""
    meta = get_json(META.format(9514))
    idade = next(c for c in meta["classificacoes"] if c["id"] == 287)
    ids = []
    for cat in idade["categorias"]:
        m = re.fullmatch(r"(\d+) a (\d+) anos", cat["nome"])
        if (m and int(m.group(2)) - int(m.group(1)) == 4 and int(m.group(1)) % 5 == 0) \
                or cat["nome"] == "100 anos ou mais":
            ids.append(str(cat["id"]))
    return ids


def consultas(uf):
    terr = f"n6/in%20n3%20{uf}"
    idades = ",".join(faixas_quinquenais_idade())
    return {
        "pop_estimada": f"t/6579/{terr}/v/9324/p/2018,2019,2020,2021,2024,2025,2026",
        "censo2022_pop": f"t/4709/{terr}/v/93,5936,10605/p/2022",
        "sexo_idade": f"t/9514/{terr}/v/93/p/2022/c2/4,5/c287/{idades}/c286/113635",
        "instrucao": f"t/10061/{terr}/v/2667/p/2022/c1568/all/c58/108866/c2/6794,4,5/c86/95251",
        "alfabetizacao": f"t/9543/{terr}/v/2513/p/2022/c2/6794,4,5/c86/95251/c287/100362",
        "urbanizacao": f"t/9923/{terr}/v/93/p/2022/c1/all",
        "pib": f"t/5938/{terr}/v/37/p/2018,2019,2020,2021,2022,2023",
    }


def arrumar(dados):
    """Converte a resposta do apisidra (1ª linha = rótulos) num DataFrame com nomes legíveis."""
    rotulos, linhas = dados[0], dados[1:]
    df = pd.DataFrame(linhas)
    ren = {}
    for k, v in rotulos.items():
        v = "".join(c for c in unicodedata.normalize("NFKD", v) if not unicodedata.combining(c))
        nome = re.sub(r"\W+", "_", v.lower()).strip("_")
        ren[k] = nome
    df = df.rename(columns=ren)
    if "valor" in df.columns:
        df["valor"] = pd.to_numeric(df["valor"].replace({"-": "0", "...": None, "X": None}), errors="coerce")
    return df


def main(saida, uf="29"):
    saida = Path(saida); saida.mkdir(parents=True, exist_ok=True)
    for nome, q in consultas(uf).items():
        url = f"{API}/{q}"
        print(f"{nome}: {url}", flush=True)
        dados = get_json(url)
        (saida / f"{nome}.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        df = arrumar(dados)
        df.to_csv(saida / f"{nome}.csv", index=False, sep=";", encoding="utf-8")
        print(f"   {len(df)} linhas; colunas: {list(df.columns)}", flush=True)
        time.sleep(1)


if __name__ == "__main__":
    main(*sys.argv[1:])
