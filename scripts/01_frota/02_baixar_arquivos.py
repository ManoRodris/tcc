"""Baixa os arquivos mensais de frota (UF e município) listados no manifesto.

Uso: python 02_baixar_arquivos.py <manifesto.csv> <pasta_destino> [AAAAMM_ini] [AAAAMM_fim]
Grava <pasta_destino>/<tipo>/frota_<tipo>_<AAAA>_<MM>.<ext> e um log 'download_log.csv'.
Arquivos já baixados e válidos são pulados; inválidos (HTML) são baixados de novo, então o script pode ser reexecutado.
"""
import csv, sys, time, urllib.request
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (pesquisa academica; script de download)"}


def valido(caminho: Path) -> bool:
    """O gov.br às vezes devolve a página HTML do arquivo em vez do arquivo: rejeita esses casos."""
    if not caminho.exists() or caminho.stat().st_size == 0:
        return False
    ini = caminho.open("rb").read(64)
    if ini.startswith(b"\xd0\xcf\x11\xe0") or ini.startswith(b"PK"):  # .xls (OLE2) / .xlsx (zip)
        return True
    return caminho.suffix.lower() == ".csv" and b"<!doctype" not in ini.lower() and b"<html" not in ini.lower()


def baixar(url, destino, tentativas=4):
    for t in range(1, tentativas + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=180) as r, open(destino, "wb") as f:
                f.write(r.read())
            if valido(destino):
                return "ok", destino.stat().st_size
            erro = "resposta_html_em_vez_de_planilha"
            destino.unlink()
        except Exception as e:  # rede instável do gov.br: tenta de novo
            erro = repr(e)
            time.sleep(5 * t)
    return erro, 0


def main(manifesto, pasta, ini=201801, fim=202607):
    pasta = Path(pasta); log = []
    linhas = [r for r in csv.DictReader(open(manifesto, encoding="utf-8"))
              if int(ini) <= int(r["ano"]) * 100 + int(r["mes"]) <= int(fim)]
    for r in linhas:
        ext = Path(r["arquivo"]).suffix.lower() or ".xls"
        destino = pasta / r["tipo"] / f"frota_{r['tipo']}_{r['ano']}_{int(r['mes']):02d}{ext}"
        destino.parent.mkdir(parents=True, exist_ok=True)
        if valido(destino):
            status, tam = "existente", destino.stat().st_size
        else:
            status, tam = baixar(r["url"], destino)
            time.sleep(1)
        print(r["tipo"], r["ano"], r["mes"], status, tam, flush=True)
        log.append({**r, "destino": destino.name, "status": status, "bytes": tam})
    with open(pasta / "download_log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0].keys())); w.writeheader(); w.writerows(log)
    print("falhas:", [(l["tipo"], l["ano"], l["mes"]) for l in log if l["status"] not in ("ok", "existente")])


if __name__ == "__main__":
    main(*sys.argv[1:])
