import sys, pandas as pd, collections, json
path = sys.argv[1]
cnt_uf_year = collections.Counter()
ba_frames = []
for ch in pd.read_csv(path, sep=';', dtype=str, chunksize=1_000_000, encoding='latin1', keep_default_na=False):
    cnt_uf_year.update(zip(ch.uf_acidente, ch.ano_acidente))
    ba_frames.append(ch[ch.uf_acidente=='BA'])
ba = pd.concat(ba_frames)
ba.to_parquet(sys.argv[2]) if False else ba.to_csv(sys.argv[2], sep=';', index=False)
tot = sum(cnt_uf_year.values())
print("TOTAL rows", tot)
years = collections.Counter(); ufs=collections.Counter()
for (u,y),n in cnt_uf_year.items(): years[y]+=n; ufs[u]+=n
print("by year", sorted(years.items()))
print("by uf", ufs.most_common())
print("BA rows", len(ba))
print("BA by year", ba.ano_acidente.value_counts().sort_index().to_dict())
print("BA date range", ba.data_acidente.min(), ba.data_acidente.max())
print("BA n municipios", ba.codigo_ibge.nunique(), "chv unique", ba.chv_localidade.nunique())
print("BA num_acidente unique", ba.num_acidente.nunique())
print("BA lat filled", (ba.latitude_acidente!='').mean())
for c in ['dia_semana','fase_dia','tp_acidente','cond_meteorologica','tp_rodovia','cond_pista','tp_cruzamento','tp_pavimento','tp_curva','lim_velocidade','tp_pista','ind_guardrail','ind_cantcentral','ind_acostamento']:
    vc = ba[c].value_counts()
    print(f"\n[{c}] ", vc.head(15).to_dict())
for c in ['qtde_acidente','qtde_acid_com_obitos','qtde_envolvidos','qtde_feridosilesos','qtde_obitos']:
    s = pd.to_numeric(ba[c], errors='coerce')
    print(c, "sum", s.sum(), "mean", round(s.mean(),3), "max", s.max(), "vc", s.value_counts().head(5).to_dict())
print("BA top munic", ba.codigo_ibge.value_counts().head(10).to_dict())
