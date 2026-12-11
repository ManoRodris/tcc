import sys, pandas as pd
tot=0; vc=None
for ch in pd.read_csv(sys.argv[1], sep=';', dtype=str, chunksize=2_000_000, encoding='latin1', keep_default_na=False):
    tot+=len(ch); v=ch.tipo_veiculo.value_counts(); vc=v if vc is None else vc.add(v, fill_value=0)
print("TOTAL", tot); print(vc.sort_values(ascending=False).head(25).to_dict())
