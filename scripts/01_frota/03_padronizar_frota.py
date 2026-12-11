"""Lê os arquivos mensais de frota do Senatran (formatos .xls/.xlsx/.csv de 2018 a 2026),
padroniza colunas e nomes, atribui o código IBGE e gera bases únicas.

Uso:
  python 03_padronizar_frota.py <pasta_senatran> <municipios_ibge.json> <pasta_saida> [Localidade_RENAEST.csv]

Entradas esperadas em <pasta_senatran>: uf/frota_uf_AAAA_MM.* e municipio/frota_municipio_AAAA_MM.*
Saídas em <pasta_saida>:
  frota_uf_2018_2026_longo.csv         ano, mes, nivel, uf, tipo_veiculo, qtde
  frota_uf_2018_2026_largo.csv         uma coluna por tipo de veículo
  frota_municipio_2018_2026_longo.csv  ano, mes, uf, codigo_ibge, municipio, tipo_veiculo, qtde
  frota_municipio_2018_2026_largo.csv
  frota_municipio_BA_2018_2026_largo.csv  recorte Bahia
  relatorio_padronizacao.txt           checagens de qualidade
"""
import csv, json, re, sys, unicodedata
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------- utilidades

def norm(s) -> str:
    """Maiúsculas, sem acento, sem pontuação redundante, espaços simples."""
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return ""
    s = "".join(c for c in unicodedata.normalize("NFKD", str(s)) if not unicodedata.combining(c))
    s = s.upper().replace("\n", " ").replace("�", "")
    s = re.sub(r"[\s]+", " ", s).strip()
    return s


def norm_nome_municipio(s) -> str:
    s = norm(s)
    s = s.replace("'", " ").replace("`", " ").replace("´", " ").replace("-", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


# nomes de coluna -> nome padronizado do tipo de veículo
SINONIMOS = {
    "AUTOMOVEL": "AUTOMOVEL", "BONDE": "BONDE", "CAMINHAO": "CAMINHAO",
    "CAMINHAO TRATOR": "CAMINHAO TRATOR", "CAMINHAO-TRATOR": "CAMINHAO TRATOR",
    "CAMINHONETE": "CAMINHONETE", "CAMIONETA": "CAMIONETA",
    "CHASSI PLATAF": "CHASSI PLATAFORMA", "CHASSI PLATAFORMA": "CHASSI PLATAFORMA",
    "CICLOMOTOR": "CICLOMOTOR", "MICRO-ONIBUS": "MICROONIBUS", "MICROONIBUS": "MICROONIBUS",
    "MICRO ONIBUS": "MICROONIBUS", "MOTOCICLETA": "MOTOCICLETA", "MOTONETA": "MOTONETA",
    "ONIBUS": "ONIBUS", "QUADRICICLO": "QUADRICICLO", "REBOQUE": "REBOQUE",
    "SEMI-REBOQUE": "SEMIRREBOQUE", "SEMIRREBOQUE": "SEMIRREBOQUE", "SEMI REBOQUE": "SEMIRREBOQUE",
    "SIDE-CAR": "SIDECAR", "SIDECAR": "SIDECAR", "SIDE CAR": "SIDECAR", "OUTROS": "OUTROS",
    "TRATOR ESTEI": "TRATOR ESTEIRA", "TRATOR ESTEIRA": "TRATOR ESTEIRA",
    "TRATOR RODAS": "TRATOR RODAS", "TRICICLO": "TRICICLO", "UTILITARIO": "UTILITARIO",
    "TOTAL": "TOTAL",
}

UF_NOME_SIGLA = {
    "ACRE": "AC", "ALAGOAS": "AL", "AMAPA": "AP", "AMAZONAS": "AM", "BAHIA": "BA", "CEARA": "CE",
    "DISTRITO FEDERAL": "DF", "ESPIRITO SANTO": "ES", "GOIAS": "GO", "MARANHAO": "MA",
    "MATO GROSSO": "MT", "MATO GROSSO DO SUL": "MS", "MINAS GERAIS": "MG", "PARA": "PA",
    "PARAIBA": "PB", "PARANA": "PR", "PERNAMBUCO": "PE", "PIAUI": "PI", "RIO DE JANEIRO": "RJ",
    "RIO GRANDE DO NORTE": "RN", "RIO GRANDE DO SUL": "RS", "RONDONIA": "RO", "RORAIMA": "RR",
    "SANTA CATARINA": "SC", "SAO PAULO": "SP", "SERGIPE": "SE", "TOCANTINS": "TO",
}
REGIOES = {"NORTE", "NORDESTE", "SUDESTE", "SUL", "CENTRO-OESTE", "CENTRO OESTE"}

# Nomes do Senatran que divergem da grafia do IBGE (chave: UF + nome normalizado do Senatran).
# A lista é completada a partir do relatório de não-casados (ver relatorio_padronizacao.txt).
EXCECOES_NOMES = {
    ("BA", "LAGEDO DO TABOCAL"): "LAJEDO DO TABOCAL",
    ("BA", "SANTA TERESINHA"): "SANTA TEREZINHA",
    # municípios renomeados / grafia antiga no Senatran
    ("GO", "BOM JESUS"): "BOM JESUS DE GOIAS",
    ("PB", "SANTAREM"): "JOCA CLAUDINO",
    ("PB", "SAO DOMINGOS DE POMBAL"): "SAO DOMINGOS",
    ("RJ", "PARATI"): "PARATY",
    ("RN", "BOA SAUDE"): "JANUARIO CICCO",
    ("SP", "EMBU"): "EMBU DAS ARTES",
    ("TO", "SAO VALERIO DA NATIVIDADE"): "SAO VALERIO",
}

# ---------------------------------------------------------------- leitura bruta

def ler_bruto(caminho: Path) -> pd.DataFrame:
    """Devolve a planilha como DataFrame sem cabeçalho (todas as células como texto/número)."""
    if caminho.suffix.lower() == ".csv":
        for enc in ("utf-8-sig", "latin1"):
            try:
                txt = caminho.read_text(encoding=enc)
                break
            except UnicodeDecodeError:
                continue
        sep = ";" if txt.count(";") > txt.count(",") else ","
        from io import StringIO
        return pd.read_csv(StringIO(txt), sep=sep, header=None, dtype=str)
    folhas = pd.read_excel(caminho, sheet_name=None, header=None)
    # a planilha útil é a maior (alguns arquivos têm abas auxiliares)
    return max(folhas.values(), key=len)


def achar_cabecalho(df: pd.DataFrame) -> int:
    for i in range(min(len(df), 30)):
        valores = {norm(v) for v in df.iloc[i].tolist()}
        if "TOTAL" in valores and ({"AUTOMOVEL", "MOTOCICLETA"} & valores):
            return i
    raise ValueError("cabeçalho não encontrado")


def para_numero(s: pd.Series) -> pd.Series:
    s = s.astype(str).str.replace(r"\.0$", "", regex=True).str.replace(r"[^\d\-]", "", regex=True)
    return pd.to_numeric(s, errors="coerce")


def padronizar_colunas(df: pd.DataFrame, i_cab: int):
    cab = [norm(v) for v in df.iloc[i_cab].tolist()]
    corpo = df.iloc[i_cab + 1:].copy()
    corpo.columns = range(corpo.shape[1])
    mapa, nao_mapeadas = {}, []
    for j, c in enumerate(cab):
        if c in SINONIMOS:
            mapa[j] = SINONIMOS[c]
        elif c in ("UF",):
            mapa[j] = "UF"
        elif c.startswith("MUNICIPIO"):
            mapa[j] = "MUNICIPIO"
        elif c.startswith("GRANDES REGIOES") or c.startswith("UNIDADE"):
            mapa[j] = "LOCAL"
        elif c:
            nao_mapeadas.append(c)
    corpo = corpo[list(mapa)].rename(columns=mapa)
    return corpo, nao_mapeadas


# ---------------------------------------------------------------- leitores por tipo

def ler_municipio(caminho: Path):
    bruto = ler_bruto(caminho)
    df, extras = padronizar_colunas(bruto, achar_cabecalho(bruto))
    df["UF"] = df["UF"].map(norm)
    df["MUNICIPIO"] = df["MUNICIPIO"].map(norm)
    # remove cabeçalhos repetidos, linhas de total e rodapés
    df = df[df["UF"].str.fullmatch(r"[A-Z]{2}") & (df["UF"] != "UF") & (df["MUNICIPIO"] != "")]
    tipos = [c for c in df.columns if c not in ("UF", "MUNICIPIO")]
    for c in tipos:
        df[c] = para_numero(df[c])
    return df, extras


def ler_uf(caminho: Path):
    bruto = ler_bruto(caminho)
    i = achar_cabecalho(bruto)
    df, extras = padronizar_colunas(bruto, i)
    if "LOCAL" not in df.columns:  # 1ª coluna sem rótulo reconhecível
        df = df.rename(columns={df.columns[0]: "LOCAL"})
    df["LOCAL"] = df["LOCAL"].map(norm)
    df = df[df["LOCAL"] != ""]

    def nivel_sigla(nome):
        if nome == "BRASIL":
            return "BRASIL", "BR"
        if nome in REGIOES:
            return "REGIAO", nome.replace(" ", "-")
        if nome in UF_NOME_SIGLA:
            return "UF", UF_NOME_SIGLA[nome]
        return None, None

    df[["NIVEL", "UF"]] = df["LOCAL"].apply(lambda n: pd.Series(nivel_sigla(n)))
    df = df[df["NIVEL"].notna()].drop(columns="LOCAL")
    tipos = [c for c in df.columns if c not in ("NIVEL", "UF")]
    for c in tipos:
        df[c] = para_numero(df[c])
    return df, extras


# ---------------------------------------------------------------- código IBGE

def tabela_ibge(json_path: Path) -> pd.DataFrame:
    dados = json.load(open(json_path, encoding="utf-8"))
    linhas = []
    for m in dados:
        uf = (m.get("microrregiao") or {}).get("mesorregiao", {}).get("UF", {}).get("sigla") \
            or m["regiao-imediata"]["regiao-intermediaria"]["UF"]["sigla"]
        linhas.append({"codigo_ibge": m["id"], "uf": uf, "municipio_ibge": m["nome"],
                       "chave_nome": norm_nome_municipio(m["nome"])})
    return pd.DataFrame(linhas)


class Casador:
    """Atribui código IBGE a (UF, nome Senatran), em etapas, registrando o método usado:
    1) nome normalizado igual ao do IBGE (após a tabela de exceções);
    2) nome igual ao da tabela Localidade do RENAEST (grafia DENATRAN, que já traz o código);
    3) prefixo (o Senatran trunca nomes em 30 caracteres);
    4) semelhança de texto (difflib >= 0,85) dentro da mesma UF, sem empate.
    """
    def __init__(self, ibge: pd.DataFrame, renaest_localidade: Path | None):
        self.ibge = ibge
        self.por_nome = {(u, k): c for u, k, c in zip(ibge.uf, ibge.chave_nome, ibge.codigo_ibge)}
        self.nome_oficial = dict(zip(ibge.codigo_ibge, ibge.municipio_ibge))
        self.renaest = {}
        if renaest_localidade and Path(renaest_localidade).exists():
            loc = pd.read_csv(renaest_localidade, sep=";", dtype=str, encoding="latin1",
                              usecols=["uf", "codigo_ibge", "municipio"]).drop_duplicates()
            loc = loc[loc.codigo_ibge != "0"]
            self.renaest = {(u, norm_nome_municipio(m)): int(c)
                            for u, m, c in zip(loc.uf, loc.municipio, loc.codigo_ibge)}
        self.cache, self.log = {}, {}

    def codigo(self, uf, nome):
        if (uf, nome) in self.cache:
            return self.cache[(uf, nome)]
        n = norm_nome_municipio(nome)
        alvo = EXCECOES_NOMES.get((uf, n))
        k = norm_nome_municipio(alvo) if alvo else n
        cod, metodo = self.por_nome.get((uf, k)), "exato_ibge" if not alvo else "excecao_manual"
        if cod is None and (uf, k) in self.renaest:
            cod, metodo = self.renaest[(uf, k)], "nome_renaest"
        if cod is None and len(n) >= 28:
            cands = [c for (u, kk), c in self.por_nome.items() if u == uf and kk.startswith(n)]
            if len(cands) == 1:
                cod, metodo = cands[0], "prefixo_truncado"
        if cod is None and n and "NAO INFORMADO" not in n:
            import difflib
            nomes_uf = {kk: c for (u, kk), c in self.por_nome.items() if u == uf}
            m = difflib.get_close_matches(n, list(nomes_uf), n=2, cutoff=0.85)
            if len(m) == 1 or (len(m) == 2 and difflib.SequenceMatcher(None, n, m[0]).ratio()
                               - difflib.SequenceMatcher(None, n, m[1]).ratio() > 0.05):
                cod, metodo = nomes_uf[m[0]], "similaridade"
        if cod is None:
            metodo = "sem_correspondencia"
        self.cache[(uf, nome)] = cod
        self.log[(uf, nome)] = (cod, self.nome_oficial.get(cod, ""), metodo)
        return cod


def atribuir_codigo(df: pd.DataFrame, casador: "Casador"):
    df = df.copy()
    df["codigo_ibge"] = [casador.codigo(u, m) for u, m in zip(df["UF"], df["MUNICIPIO"])]
    df["municipio_ibge"] = df["codigo_ibge"].map(casador.nome_oficial)
    return df


# ---------------------------------------------------------------- execução

def periodo(nome_arquivo: str):
    a, m = re.search(r"(\d{4})_(\d{2})", nome_arquivo).groups()
    return int(a), int(m)


def main(pasta, json_ibge, saida, renaest_localidade=None):
    pasta, saida = Path(pasta), Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    rel = []
    ibge = tabela_ibge(Path(json_ibge))
    casador = Casador(ibge, renaest_localidade)

    # ---- UF
    partes = []
    for arq in sorted((pasta / "uf").glob("frota_uf_*")):
        ano, mes = periodo(arq.name)
        try:
            df, extras = ler_uf(arq)
        except Exception as e:
            rel.append(f"[ERRO UF] {arq.name}: {e!r}"); continue
        df.insert(0, "MES", mes); df.insert(0, "ANO", ano)
        partes.append(df)
        n_uf = (df.NIVEL == "UF").sum()
        if n_uf != 27 or extras:
            rel.append(f"[AVISO UF] {arq.name}: {n_uf} UFs; colunas não mapeadas={extras}")
    if not partes:
        raise SystemExit("nenhum arquivo de UF lido; veja os erros: " + " | ".join(rel))
    uf = pd.concat(partes, ignore_index=True)
    tipos_uf = [c for c in uf.columns if c not in ("ANO", "MES", "NIVEL", "UF")]
    uf = uf[["ANO", "MES", "NIVEL", "UF"] + sorted(t for t in tipos_uf if t != "TOTAL") + ["TOTAL"]]
    uf.columns = [c.lower().replace(" ", "_") for c in uf.columns]
    # soma dos tipos deve bater com o TOTAL
    tipos_cols = [c for c in uf.columns if c not in ("ano", "mes", "nivel", "uf", "total")]
    dif = (uf[tipos_cols].sum(axis=1) - uf["total"]).abs()
    rel.append(f"UF: {len(uf)} linhas, {uf[['ano','mes']].drop_duplicates().shape[0]} meses; "
               f"linhas com soma(tipos)≠TOTAL: {(dif > 0).sum()}")

    # ---- Município
    partes, nao_casados = [], {}
    for arq in sorted((pasta / "municipio").glob("frota_municipio_*")):
        ano, mes = periodo(arq.name)
        try:
            df, extras = ler_municipio(arq)
        except Exception as e:
            rel.append(f"[ERRO MUN] {arq.name}: {e!r}"); continue
        df = atribuir_codigo(df, casador)
        for _, r in df[df.codigo_ibge.isna()].iterrows():
            nao_casados.setdefault((r.UF, r.MUNICIPIO), []).append(f"{ano}-{mes:02d}")
        df.insert(0, "MES", mes); df.insert(0, "ANO", ano)
        partes.append(df)
        if extras:
            rel.append(f"[AVISO MUN] {arq.name}: colunas não mapeadas={extras}")
        rel.append(f"MUN {ano}-{mes:02d}: {len(df)} municípios, BA={int((df.UF=='BA').sum())}, "
                   f"sem código={int(df.codigo_ibge.isna().sum())}, total={int(df.TOTAL.sum())}")
    mun = pd.concat(partes, ignore_index=True)
    tipos_m = [c for c in mun.columns if c not in ("ANO", "MES", "UF", "MUNICIPIO", "codigo_ibge",
                                                     "municipio_ibge", "TOTAL")]
    mun["codigo_ibge"] = mun["codigo_ibge"].astype("Int64")
    mun = mun[["ANO", "MES", "UF", "codigo_ibge", "MUNICIPIO", "municipio_ibge"] + sorted(tipos_m) + ["TOTAL"]]
    mun.columns = [c.lower().replace(" ", "_") for c in mun.columns]
    mun = mun.rename(columns={"municipio": "municipio_senatran"})
    mun.to_csv(saida / "frota_municipio_2018_2026_largo.csv", index=False, sep=";")
    mun.drop(columns="municipio_ibge").melt(
        id_vars=["ano", "mes", "uf", "codigo_ibge", "municipio_senatran"],
        var_name="tipo_veiculo", value_name="qtde").query("qtde > 0") \
        .to_csv(saida / "frota_municipio_2018_2026_longo.csv", index=False, sep=";")  # zeros omitidos
    mun[mun.uf == "BA"].to_csv(saida / "frota_municipio_BA_2018_2026_largo.csv", index=False, sep=";")

    pd.DataFrame([(u, m, c, o, met) for (u, m), (c, o, met) in sorted(casador.log.items())],
                 columns=["uf", "municipio_senatran", "codigo_ibge", "municipio_ibge", "metodo"]) \
      .to_csv(saida / "correspondencia_municipios_senatran_ibge.csv", index=False, sep=";")
    rel.append("\nCORRESPONDÊNCIAS NÃO EXATAS (conferir): ")
    for (u, m), (c, o, met) in sorted(casador.log.items()):
        if met not in ("exato_ibge",):
            rel.append(f"  {u} | {m} -> {c} {o} [{met}]")
    rel.append("\nMUNICÍPIOS SEM CÓDIGO IBGE (UF, nome Senatran: meses):")
    for (u, m), meses in sorted(nao_casados.items()):
        rel.append(f"  {u} | {m} | {len(meses)} meses ({meses[0]} .. {meses[-1]})")

    # ---- consistência UF x soma dos municípios
    def comparar(uf_df):
        soma_mun = mun.groupby(["ano", "mes", "uf"])["total"].sum().rename("total_mun")
        c = uf_df[uf_df.nivel == "UF"].set_index(["ano", "mes", "uf"])["total"].to_frame().join(soma_mun)
        c["dif_pct"] = (c.total_mun / c.total - 1) * 100
        return c

    comp = comparar(uf)
    ruins = sorted({(a, m) for (a, m, _), d in comp.dif_pct.items() if abs(d) > 0.5})
    uf["fonte"] = "arquivo_uf"
    if ruins:
        # Arquivo de UF publicado com defeito (ex.: fev/2024 traz valores embaralhados entre UFs e
        # total Brasil de dez/2023). Nesses meses a frota por UF é reconstruída somando os municípios.
        tipos = [c for c in uf.columns if c not in ("ano", "mes", "nivel", "uf", "fonte")]
        regiao_da_uf = {u: r for r, us in {
            "NORTE": "AC AP AM PA RO RR TO", "NORDESTE": "AL BA CE MA PB PE PI RN SE",
            "SUDESTE": "ES MG RJ SP", "SUL": "PR RS SC", "CENTRO-OESTE": "DF GO MT MS"}.items()
            for u in us.split()}
        novos = []
        for a, m in ruins:
            mm = mun[(mun.ano == a) & (mun.mes == m)]
            por_uf = mm.groupby("uf")[[t for t in tipos if t in mm.columns]].sum().reset_index()
            por_uf.insert(0, "nivel", "UF")
            por_reg = por_uf.assign(uf=por_uf.uf.map(regiao_da_uf)).groupby("uf").sum(numeric_only=True).reset_index()
            por_reg.insert(0, "nivel", "REGIAO")
            br = por_uf.sum(numeric_only=True).to_frame().T.assign(nivel="BRASIL", uf="BR")
            bloco = pd.concat([br, por_reg, por_uf], ignore_index=True).assign(ano=a, mes=m, fonte="soma_municipios")
            novos.append(bloco)
            rel.append(f"[CORRIGIDO UF] {a}-{m:02d}: arquivo de UF inconsistente com a soma dos municípios; "
                       "substituído pela soma dos municípios (coluna fonte='soma_municipios').")
        uf = uf[~uf.set_index(["ano", "mes"]).index.isin(ruins)]
        uf = pd.concat([uf] + novos, ignore_index=True)[list(uf.columns)]
        for t in tipos:
            uf[t] = pd.to_numeric(uf[t]).astype("Int64")
        uf = uf.sort_values(["ano", "mes"], kind="stable")
    uf.to_csv(saida / "frota_uf_2018_2026_largo.csv", index=False, sep=";")
    uf.melt(id_vars=["ano", "mes", "nivel", "uf", "fonte"], var_name="tipo_veiculo", value_name="qtde") \
      .dropna(subset=["qtde"]).to_csv(saida / "frota_uf_2018_2026_longo.csv", index=False, sep=";")

    comp = comparar(uf)
    rel.append("\nUF x soma dos municípios (após correção): |dif| máx = "
               f"{comp.dif_pct.abs().max():.4f}% ; meses/UF com |dif|>0,01%: {(comp.dif_pct.abs() > 0.01).sum()}")
    ba = comp.xs("BA", level="uf")
    rel.append("BA (amostra):\n" + ba.iloc[::12].to_string())

    (saida / "relatorio_padronizacao.txt").write_text("\n".join(rel), encoding="utf-8")
    print("\n".join(rel[-40:]))


if __name__ == "__main__":
    main(*sys.argv[1:])
