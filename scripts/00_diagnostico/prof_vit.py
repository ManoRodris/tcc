import sys, pandas as pd
cols=['num_acidente','uf_acidente','ano_acidente','faixa_idade','genero','tp_envolvido','gravidade_lesao','equip_seguranca','ind_motorista','susp_alcool','qtde_obitos']
fr=[]; tot=0
for ch in pd.read_csv(sys.argv[1], sep=';', dtype=str, usecols=cols, chunksize=1_000_000, encoding='latin1', keep_default_na=False):
    tot+=len(ch); fr.append(ch[ch.uf_acidente=='BA'])
ba=pd.concat(fr); print("TOTAL", tot, "BA", len(ba), "BA acidentes distintos", ba.num_acidente.nunique())
print("BA by year", ba.ano_acidente.value_counts().sort_index().to_dict())
for c in cols[3:10]:
    print(f"\n[{c}]", ba[c].value_counts().head(20).to_dict())
ba.to_csv(sys.argv[2], sep=';', index=False)
