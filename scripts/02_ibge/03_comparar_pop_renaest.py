"""Compara a população da tabela Localidade do RENAEST (qtde_habitantes, mensal) com o IBGE.

Uso: python 03_comparar_pop_renaest.py <Localidade_RENAEST.csv> <populacao_pib_BA.csv> <saida.txt>
"""
import sys
import pandas as pd

loc = pd.read_csv(sys.argv[1], sep=";", dtype=str, encoding="latin1")
loc = loc[(loc.uf == "BA") & (loc.codigo_ibge != "0")].copy()
loc["ano"] = loc.ano_referencia.astype(int); loc["mes"] = loc.mes_referencia.astype(int)
loc["codigo_ibge"] = loc.codigo_ibge.astype(int); loc["pop_renaest"] = pd.to_numeric(loc.qtde_habitantes)
jul = loc[loc.mes == 7][["codigo_ibge", "ano", "pop_renaest"]]
ibge = pd.read_csv(sys.argv[2], sep=";")
j = ibge.merge(jul, on=["codigo_ibge", "ano"], how="left")
t = j.groupby("ano")[["pop_estimativa_oficial", "pop_analise", "pop_renaest"]].sum(min_count=1)
t["renaest_vs_analise_%"] = ((t.pop_renaest / t.pop_analise - 1) * 100).round(2)
out = ["Bahia – população em julho: RENAEST x IBGE\n" + t.to_string()]
j["dif_abs_%"] = ((j.pop_renaest / j.pop_analise - 1) * 100).abs()
d = j.groupby("ano")["dif_abs_%"].describe(percentiles=[.5, .9])[["50%", "90%", "max"]].round(1)
out.append("\nDiferença absoluta por município (RENAEST x pop_analise), em %:\n" + d.to_string())
# variação mês a mês dentro do ano (a população não deveria oscilar mensalmente)
osc = loc.groupby(["codigo_ibge", "ano"]).pop_renaest.nunique()
out.append(f"\nMunicípio-ano com mais de um valor de população no RENAEST: {(osc > 1).mean():.0%}")
txt = "\n".join(out); open(sys.argv[3], "w", encoding="utf-8").write(txt); print(txt)
