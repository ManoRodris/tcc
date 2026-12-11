import sys, pandas as pd, unicodedata
m = pd.read_excel(sys.argv[1], header=3)
print("cols", list(m.columns))
print("tail", m.tail(3).iloc[:, :4].to_string())
ba = m[m.UF=='BA']; print("BA munic", len(ba), "total frota BA", ba.TOTAL.sum())
print(ba[ba.MUNICIPIO.isin(['SALVADOR','FEIRA DE SANTANA','VITORIA DA CONQUISTA'])].iloc[:, :6].to_string())
loc = pd.read_csv(sys.argv[2], sep=';', dtype=str, encoding='latin1')
lb = loc[(loc.uf=='BA')&(loc.mes_ano_referencia=='072026')]
names_loc=set(lb.municipio); names_sen=set(ba.MUNICIPIO)
print("in senatran not in renaest:", sorted(names_sen-names_loc)[:30])
print("in renaest not in senatran:", sorted(names_loc-names_sen)[:30])
print("renaest BA frota_total jul26", pd.to_numeric(lb.frota_total).sum())
u = pd.read_excel(sys.argv[3], header=2); print("UF cols", list(u.columns))
