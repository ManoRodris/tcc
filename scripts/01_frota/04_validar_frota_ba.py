"""Valida a frota municipal da Bahia (Senatran) contra a frota_total da tabela Localidade do RENAEST
e procura descontinuidades na série.

Uso: python 04_validar_frota_ba.py <frota_municipio_BA_largo.csv> <Localidade_RENAEST.csv> <saida.txt>
"""
import sys
import pandas as pd

fr = pd.read_csv(sys.argv[1], sep=";")
loc = pd.read_csv(sys.argv[2], sep=";", dtype=str, encoding="latin1")
loc = loc[(loc.uf == "BA") & (loc.codigo_ibge != "0")].copy()
loc["ano"] = loc.ano_referencia.astype(int); loc["mes"] = loc.mes_referencia.astype(int)
loc["codigo_ibge"] = loc.codigo_ibge.astype(int)
loc["frota_renaest"] = pd.to_numeric(loc.frota_total)
out = []

tipos = [c for c in fr.columns if c not in ("ano", "mes", "uf", "codigo_ibge", "municipio_senatran", "municipio_ibge", "total")]
na = fr.groupby("ano")[tipos].apply(lambda d: d.isna().sum())
out.append("Células vazias por tipo e ano (BA):\n" + na.loc[:, na.sum() > 0].to_string() if na.values.sum() else "Nenhuma célula vazia por tipo (BA).")

j = fr.merge(loc[["ano", "mes", "codigo_ibge", "frota_renaest"]], on=["ano", "mes", "codigo_ibge"], how="outer", indicator=True)
out.append("\nCasamento Senatran x RENAEST (município-mês): " + j._merge.value_counts().to_string())
t = j.groupby(["ano", "mes"])[["total", "frota_renaest"]].sum()
t["dif_pct"] = (t.total / t.frota_renaest - 1) * 100
out.append("\nTotal BA Senatran x RENAEST frota_total (dif %, por mês):\n" + t.dif_pct.describe().round(4).to_string())
out.append("Meses com |dif| > 0,5%:\n" + t[t.dif_pct.abs() > 0.5].to_string())
jm = j[j._merge == "both"].copy()
jm["dif"] = (jm.total - jm.frota_renaest).abs()
out.append(f"\nMunicípio-mês com frota idêntica nas duas fontes: {(jm.dif == 0).mean():.1%}")

# descontinuidades: variação mensal do total por município acima de 10%
fr = fr.sort_values(["codigo_ibge", "ano", "mes"])
fr["var"] = fr.groupby("codigo_ibge").total.pct_change() * 100
saltos = fr[fr["var"].abs() > 10][["ano", "mes", "municipio_ibge", "total", "var"]]
out.append(f"\nSaltos mensais > 10% no total municipal: {len(saltos)}\n" + saltos.head(20).to_string())

# indicadores-resumo
fr["motos"] = fr[["motocicleta", "motoneta", "ciclomotor"]].sum(axis=1)
r = fr.groupby(["ano", "mes"])[["total", "automovel", "motos"]].sum()
r["pct_motos"] = (r.motos / r.total * 100).round(2)
out.append("\nBA – frota total, automóveis, motos (motocicleta+motoneta+ciclomotor), jul de cada ano:\n"
           + r.xs(7, level="mes").to_string())

txt = "\n".join(out)
open(sys.argv[3], "w", encoding="utf-8").write(txt)
print(txt)
