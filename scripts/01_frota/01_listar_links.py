"""Extrai das páginas anuais 'Frota de Veículos' do Senatran (gov.br) os links dos
arquivos mensais 'Frota por UF e tipo' e 'Frota por município e tipo'.

Uso: python 01_listar_links.py <pasta_html> <saida_manifesto.csv>
A pasta deve conter <ano>.html para 2018..2026 (baixados de
https://www.gov.br/transportes/pt-br/assuntos/transito/conteudo-Senatran/frota-de-veiculos-<ano>).
"""
import csv, re, sys, unicodedata
from pathlib import Path

MESES = {
    "janeiro": 1, "jan": 1, "fevereiro": 2, "fev": 2, "marco": 3, "mar": 3,
    "abril": 4, "abr": 4, "maio": 5, "mai": 5, "junho": 6, "jun": 6,
    "julho": 7, "jul": 7, "agosto": 8, "ago": 8, "setembro": 9, "set": 9,
    "outubro": 10, "out": 10, "novembro": 11, "nov": 11, "dezembro": 12, "dez": 12,
}
BASE = "https://www.gov.br"


def sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def classificar(nome: str):
    n = sem_acento(nome).lower()
    # arquivos detalhados (a_..h_: cep, cor, combustível, potência, ano fab., etc.) ficam de fora
    if re.match(r"^[a-i]_", n) or "marca" in n:
        return None
    if "munic" in n and "uf_munic" not in n:
        return "municipio"
    if re.search(r"uf.?e?.?tipo|uftipo|reg_uf", n) and "munic" not in n:
        return "uf"
    return None


def mes_de(caminho: str):
    """Identifica o mês no nome do arquivo (aceita nomes colados, ex.: 'FrotaporUFDezembro2024')."""
    n = sem_acento(caminho).lower().replace("maro", "marco")  # 'Março' corrompido como 'Maro'
    completos = [m for m in MESES if len(m) > 3]
    achados = [(i.start(), MESES[m]) for m in completos for i in re.finditer(m, n)]
    if not achados:  # abreviações só quando seguidas de dígito/sep. (ex.: 'jan_18', 'Dez2023')
        achados = [(i.start(), MESES[i.group(1)]) for i in
                   re.finditer(r"(jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)(?=[_\-.]?\d|[_\-.]|$)", n)]
    return max(achados)[1] if achados else None


def main(pasta, saida):
    linhas, vistos = [], set()
    for html in sorted(Path(pasta).glob("*.html")):
        ano_pag = int(html.stem[:4])
        texto = html.read_text(encoding="utf-8", errors="replace")
        for href in re.findall(r'href="([^"]+\.(?:xls|xlsx|csv|zip|rar)(?:/@@download/file)?)"', texto, re.I):
            arq = href.split("/@@download")[0].rsplit("/", 1)[-1]
            tipo = classificar(arq)
            if not tipo:
                continue
            mes = mes_de(arq) or mes_de(href)
            anos = re.findall(r"20\d\d", arq)
            ano = int(anos[-1]) if anos else ano_pag
            if re.search(r"[-_](\d\d)\.xls", arq) and not anos:  # ex.: frota_por_uf_e_tipo-jan_18.xls
                ano = 2000 + int(re.search(r"[-_](\d\d)\.xls", arq).group(1))
            url = href if href.startswith("http") else BASE + href
            chave = (ano, mes, tipo)
            if chave in vistos:
                continue
            vistos.add(chave)
            linhas.append({"ano": ano, "mes": mes, "tipo": tipo, "arquivo": arq, "url": url})
    linhas.sort(key=lambda r: (r["tipo"], r["ano"], r["mes"] or 0))
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ano", "mes", "tipo", "arquivo", "url"])
        w.writeheader(); w.writerows(linhas)
    print(f"{len(linhas)} links gravados em {saida}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
