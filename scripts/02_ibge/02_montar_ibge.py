"""Monta, a partir das tabelas do SIDRA, as bases do IBGE prontas para integração.

Uso:
  python 02_montar_ibge.py <pasta_sidra> <municipios_ibge.json> <Localidade_RENAEST.csv> <pasta_saida>

Saídas (separador ';'):
  dim_municipio_BA.csv          1 linha por município: território, Censo 2022 (população, sexo, idade,
                                urbanização, instrução, alfabetização) e PIB per capita médio
  populacao_pib_BA_2018_2026.csv  painel município × ano com população (oficial e para análise) e PIB
  sexo_idade_BA_censo2022.csv     população por município, sexo e grupo quinquenal (para taxas por idade)
  relatorio_ibge.txt

Série de população para análise (coluna pop_analise):
  - 2022: Censo 2022.
  - 2024–2026: estimativas oficiais do IBGE (já calibradas pelo Censo 2022).
  - 2023: o IBGE não publicou estimativa; interpolação geométrica entre 2022 e 2024.
  - 2018–2021: as estimativas oficiais desses anos são projeções a partir do Censo 2010 e ficaram
    descoladas do Censo 2022. Por isso usa-se a interpolação geométrica entre o Censo 2010
    (compatibilizado com a malha de 2022) e o Censo 2022. As estimativas oficiais ficam na coluna
    pop_estimativa_oficial para comparação.
"""
import json, re, sys
from pathlib import Path

import pandas as pd


def ler(pasta, nome):
    df = pd.read_csv(Path(pasta) / f"{nome}.csv", sep=";", dtype={"municipio_codigo": int})
    return df.rename(columns={"municipio_codigo": "codigo_ibge"})


def main(pasta, json_ibge, localidade, saida):
    saida = Path(saida); saida.mkdir(parents=True, exist_ok=True)
    rel = []

    # ---------------- território
    mun = json.load(open(json_ibge, encoding="utf-8"))
    terr = pd.DataFrame([{
        "codigo_ibge": m["id"], "municipio": m["nome"],
        "uf": m["regiao-imediata"]["regiao-intermediaria"]["UF"]["sigla"],
        "regiao_intermediaria": m["regiao-imediata"]["regiao-intermediaria"]["nome"],
        "regiao_imediata": m["regiao-imediata"]["nome"],
    } for m in mun])
    terr = terr[terr.uf == "BA"]
    loc = pd.read_csv(localidade, sep=";", dtype=str, encoding="latin1", usecols=["uf", "codigo_ibge", "regiao_metropolitana"])
    loc = loc[(loc.uf == "BA") & (loc.codigo_ibge != "0")].drop_duplicates("codigo_ibge")
    loc["codigo_ibge"] = loc.codigo_ibge.astype(int)
    terr = terr.merge(loc[["codigo_ibge", "regiao_metropolitana"]], on="codigo_ibge", how="left")
    terr["regiao_metropolitana"] = terr.regiao_metropolitana.eq("sim")

    # ---------------- Censo 2022: população e crescimento desde 2010
    c = ler(pasta, "censo2022_pop").pivot_table(index="codigo_ibge", columns="variavel_codigo", values="valor")
    censo = pd.DataFrame({
        "pop_censo2022": c[93],
        "pop_censo2010": c[93] - c[5936],          # 2010 compatibilizada com a malha de 2022
        "tx_cresc_anual_2010_2022": c[10605],      # % ao ano (geométrica)
    }).reset_index()

    # ---------------- sexo e idade
    si = ler(pasta, "sexo_idade")
    si["idade_ini"] = si.idade.str.extract(r"^(\d+)").astype(int)
    si[["codigo_ibge", "sexo", "idade", "idade_ini", "valor"]].rename(columns={"valor": "populacao"}) \
        .sort_values(["codigo_ibge", "sexo", "idade_ini"]) \
        .to_csv(saida / "sexo_idade_BA_censo2022.csv", index=False, sep=";")
    tot = si.groupby("codigo_ibge").valor.sum()
    def soma(mask): return si[mask].groupby("codigo_ibge").valor.sum().reindex(tot.index, fill_value=0)
    h = si.sexo.eq("Homens")
    ida = si.idade_ini
    estrutura = pd.DataFrame({
        "pct_homens": soma(h) / tot * 100,
        "pct_0_14": soma(ida < 15) / tot * 100,
        "pct_15_29": soma(ida.between(15, 29)) / tot * 100,
        "pct_30_59": soma(ida.between(30, 59)) / tot * 100,
        "pct_60_mais": soma(ida >= 60) / tot * 100,
        "pct_homens_15_29": soma(h & ida.between(15, 29)) / tot * 100,
        "pct_homens_18_59_aprox": soma(h & ida.between(20, 59)) / tot * 100,  # grupos quinquenais: 20–59
    })
    estrutura["razao_dependencia"] = (soma(ida < 15) + soma(ida >= 65)) / soma(ida.between(15, 64)) * 100
    estrutura["razao_sexo"] = soma(h) / soma(~h) * 100
    estrutura = estrutura.reset_index()
    dif_tot = (tot - censo.set_index("codigo_ibge").pop_censo2022).abs().max()
    rel.append(f"Sexo×idade: soma dos grupos vs população do Censo – diferença máx = {dif_tot}")

    # ---------------- urbanização
    u = ler(pasta, "urbanizacao").pivot_table(index="codigo_ibge", columns="situacao_do_domicilio", values="valor")
    urb = pd.DataFrame({"pct_urbana": u["Urbana"] / u["Total"] * 100}).reset_index()

    # ---------------- instrução (25 anos ou mais)
    ins = ler(pasta, "instrucao")
    ins = ins[ins.sexo == "Total"].pivot_table(index="codigo_ibge", columns="nivel_de_instrucao", values="valor")
    tot_i = ins["Total"]
    instr = pd.DataFrame({
        "pct_sem_instr_fund_incompleto": ins["Sem instrução e fundamental incompleto"] / tot_i * 100,
        "pct_fund_completo_medio_incompleto": ins["Fundamental completo e médio incompleto"] / tot_i * 100,
        "pct_medio_completo_sup_incompleto": ins["Médio completo e superior incompleto"] / tot_i * 100,
        "pct_superior_completo": ins["Superior completo"] / tot_i * 100,
    }).reset_index()

    # ---------------- alfabetização (15 anos ou mais)
    alf = ler(pasta, "alfabetizacao").pivot_table(index="codigo_ibge", columns="sexo", values="valor")
    alf = alf.rename(columns={"Total": "tx_alfabetizacao", "Homens": "tx_alfabetizacao_homens",
                              "Mulheres": "tx_alfabetizacao_mulheres"}).reset_index()

    # ---------------- população anual
    est = ler(pasta, "pop_estimada")[["codigo_ibge", "ano", "valor"]].rename(columns={"valor": "pop_estimativa_oficial"})
    anos = pd.DataFrame({"ano": range(2018, 2027)})
    painel = terr[["codigo_ibge"]].merge(anos, how="cross").merge(est, on=["codigo_ibge", "ano"], how="left")
    painel = painel.merge(censo[["codigo_ibge", "pop_censo2010", "pop_censo2022"]], on="codigo_ibge")
    p24 = painel[painel.ano == 2024].set_index("codigo_ibge").pop_estimativa_oficial

    def pop_analise(r):
        if r.ano <= 2021:
            return r.pop_censo2010 * (r.pop_censo2022 / r.pop_censo2010) ** ((r.ano - 2010) / 12), "interp_censos_2010_2022"
        if r.ano == 2022:
            return r.pop_censo2022, "censo_2022"
        if r.ano == 2023:
            return (r.pop_censo2022 * p24[r.codigo_ibge]) ** 0.5, "interp_censo2022_estim2024"
        return r.pop_estimativa_oficial, "estimativa_ibge"

    painel[["pop_analise", "fonte_pop_analise"]] = painel.apply(lambda r: pd.Series(pop_analise(r)), axis=1)
    painel["pop_analise"] = painel.pop_analise.round().astype(int)
    painel.loc[painel.ano == 2022, "pop_estimativa_oficial"] = painel.loc[painel.ano == 2022, "pop_censo2022"]

    pib = ler(pasta, "pib")[["codigo_ibge", "ano", "valor"]].rename(columns={"valor": "pib_mil_reais"})
    painel = painel.merge(pib, on=["codigo_ibge", "ano"], how="left")
    painel["pib_per_capita_reais"] = (painel.pib_mil_reais * 1000 / painel.pop_analise).round(2)
    painel = painel.drop(columns=["pop_censo2010", "pop_censo2022"])
    painel["pop_estimativa_oficial"] = painel.pop_estimativa_oficial.astype("Int64")
    painel.to_csv(saida / "populacao_pib_BA_2018_2026.csv", index=False, sep=";")

    pib_pc = painel.groupby("codigo_ibge").pib_per_capita_reais.mean().rename("pib_per_capita_medio_2018_2023").reset_index()

    # ---------------- dimensão município
    dim = terr.merge(censo, on="codigo_ibge", how="left").merge(estrutura, on="codigo_ibge", how="left") \
        .merge(urb, on="codigo_ibge", how="left").merge(instr, on="codigo_ibge", how="left") \
        .merge(alf, on="codigo_ibge", how="left").merge(pib_pc, on="codigo_ibge", how="left")
    num = dim.select_dtypes("float").columns
    dim[num] = dim[num].round(3)
    dim.to_csv(saida / "dim_municipio_BA.csv", index=False, sep=";")

    # ---------------- relatório
    rel.append(f"dim_municipio_BA: {len(dim)} municípios; colunas com vazios: "
               f"{dim.columns[dim.isna().any()].tolist()}")
    rel.append(f"painel: {len(painel)} linhas ({painel.codigo_ibge.nunique()} municípios × {painel.ano.nunique()} anos)")
    ba = painel.groupby("ano")[["pop_estimativa_oficial", "pop_analise", "pib_mil_reais"]].sum(min_count=1)
    rel.append("\nBahia – população oficial (estimativas/Censo) x série para análise, e PIB:\n" + ba.to_string())
    ssa = painel[painel.codigo_ibge == 2927408].set_index("ano")[["pop_estimativa_oficial", "pop_analise"]]
    rel.append("\nSalvador:\n" + ssa.to_string())
    rel.append("\nResumo dim_municipio_BA:\n" + dim.drop(columns=["codigo_ibge"]).describe().T.round(2).to_string())
    (saida / "relatorio_ibge.txt").write_text("\n".join(rel), encoding="utf-8")
    print("\n".join(rel))


if __name__ == "__main__":
    main(*sys.argv[1:])
