"""Verificação, com os microdados oficiais do Inep, dos números do comparação com as federais (três relatórios HTML).

Convenções reproduzidas do comparação com as federais:
- 2018/2022: estudantes com prova objetiva específica respondida (TP_PR_OB_CE = 555) e vetor completo;
  acerto = média, entre as questões válidas, do % de acerto por questão (peso igual por questão).
- "Demais federais" = cursos de IES federais (CO_CATEGAD = 1), excluída a UFPR.
- 2025: participantes com resultado válido (TP_PRES = 555); FG = posições 1-25 do vetor de 75, CE = 26-75.
Saída: resultados/federais_*.csv e impressão no terminal.
"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from util import num
R = 'resultados'
UFPR = ['12571', '49468']
out = {}

def federais(ano):
    a1 = pd.read_csv(f'dados/{ano}/eco{ano}_arq1.csv', dtype=str)
    a1['CO_CURSO'] = a1.CO_CURSO.str.strip()
    return set(a1[a1.CO_CATEGAD.str.strip() == '1'].CO_CURSO) - set(UFPR)

for ano in [2018, 2022]:
    a = pd.read_csv(f'dados/{ano}/eco{ano}_arq3.csv', dtype=str, keep_default_na=False)
    a['CO_CURSO'] = a.CO_CURSO.str.strip()
    a = a[a.TP_PR_OB_CE.str.strip() == '555']
    v = a.DS_VT_ACE_OCE.str.strip(); a = a[v.str.len() == 27]
    M = np.array([list(s) for s in a.DS_VT_ACE_OCE.str.strip()])
    val = np.where(M == '1', 1.0, np.where(M == '0', 0.0, np.nan))
    validas = ~np.all(np.isnan(val), axis=0)
    fed = federais(ano)
    g = {'UFPR': a.CO_CURSO.isin(UFPR).values, 'Brasil': np.ones(len(a), bool), 'Demais federais': a.CO_CURSO.isin(fed).values,
         'UFPR 12571': (a.CO_CURSO == '12571').values, 'UFPR 49468': (a.CO_CURSO == '49468').values}
    for k, m in g.items():
        if m.sum() == 0: continue
        p = np.nanmean(val[m][:, validas], axis=0)
        out[(ano, k)] = {'n': int(m.sum()), 'acerto_pct': 100 * p.mean(), 'itens_validos': int(validas.sum())}
    # por questão (2022) para conferência
    if ano == 2022:
        q = pd.DataFrame({'questao': np.arange(9, 36), 'ufpr': 100 * np.nanmean(val[g['UFPR']], axis=0),
                          'brasil': 100 * np.nanmean(val, axis=0), 'federais': 100 * np.nanmean(val[g['Demais federais']], axis=0)})
        q['dif_brasil'] = q.ufpr - q.brasil; q['dif_fed'] = q.ufpr - q.federais
        q.to_csv(f'{R}/federais_itens_2022.csv', index=False)
        # discursivas do componente específico
        b = pd.read_csv(f'dados/{ano}/eco{ano}_arq3.csv', dtype=str, keep_default_na=False)
        b['CO_CURSO'] = b.CO_CURSO.str.strip(); b = b[b.TP_PR_OB_CE.str.strip() == '555']
        for c in ['NT_CE_D1', 'NT_CE_D2', 'NT_CE_D3', 'NT_DIS_CE']:
            b[c] = num(b[c])
        disc = {}
        for k, m in {'UFPR': b.CO_CURSO.isin(UFPR), 'Brasil': b.CO_CURSO.notna()}.items():
            disc[k] = b.loc[m, ['NT_CE_D1', 'NT_CE_D2', 'NT_CE_D3', 'NT_DIS_CE']].mean()
        pd.DataFrame(disc).to_csv(f'{R}/federais_discursivas_2022.csv')
        print('Discursivas 2022 (0-100):'); print(pd.DataFrame(disc).round(2))
ver = pd.DataFrame(out).T
print(ver.round(2))

# ---------- 2025 ----------
a = pd.read_csv('dados/2025/eco2025_arq3.csv', dtype=str, keep_default_na=False)
a['CO_CURSO'] = a.CO_CURSO.str.strip()
a = a[(a.TP_PRES.str.strip() == '555')]
for c in ['NT_OBJ', 'NT_DIS', 'NT_GER']:
    a[c] = num(a[c])
ok = a.DS_VT_ACE_OBJ.str.len() == 75
M = np.array([list(s) for s in a.loc[ok, 'DS_VT_ACE_OBJ']])
val = np.where(M == '1', 1.0, np.where(M == '0', 0.0, np.nan))
fed25 = federais(2025)
gm = {'UFPR': a.CO_CURSO.eq('12571'), 'Brasil': a.CO_CURSO.notna(), 'Demais federais': a.CO_CURSO.isin(fed25)}
dec = {}
for k, m in gm.items():
    mv = m[ok].values
    fg = np.nanmean(val[mv][:, :25]); ce = np.nanmean(val[mv][:, 25:])  # média ponderada pelas exposições
    dec[k] = {'n': int(m.sum()), 'acerto_FG': 100 * fg, 'acerto_CE': 100 * ce, 'nota_objetiva': a.loc[m, 'NT_OBJ'].mean(),
              'discursiva_0a20': a.loc[m, 'NT_DIS'].mean(), 'nota_geral': a.loc[m, 'NT_GER'].mean()}
dec = pd.DataFrame(dec).T
dec.loc['UFPR - demais federais'] = dec.loc['UFPR'] - dec.loc['Demais federais']
dif = dec.loc['UFPR - demais federais']
dec.loc['contribuição (pontos na nota geral)'] = [np.nan, np.nan, np.nan, 0.8 * dif.nota_objetiva, dif.discursiva_0a20, dif.nota_geral]
dec.to_csv(f'{R}/federais_decomposicao_2025.csv')
print(dec.round(2))

# itens CE acima das federais e por caderno
mu, mf = gm['UFPR'][ok].values, gm['Demais federais'][ok].values
pu = np.nanmean(val[mu][:, 25:], axis=0); pf = np.nanmean(val[mf][:, 25:], axis=0)
print('Itens CE com UFPR > demais federais:', int((pu > pf).sum()), 'de 50')
cad = a.loc[ok, 'CO_CADERNO'].str.strip().values
for k in ['2001', '2002', '2003', '2004', '2005']:
    su = mu & (cad == k); sf = mf & (cad == k)
    print('caderno', k, 'n UFPR', su.sum(), 'CE UFPR', round(100 * np.nanmean(val[su][:, 25:]), 1), 'fed', round(100 * np.nanmean(val[sf][:, 25:]), 1))

# ---------- painel de cursos constantes 2022-2025 ----------
c = pd.read_csv(f'{R}/painel_cursos.csv', dtype={'CO_CURSO': str})
k22 = c[(c.ano == 2022) & c.cc.notna()][['CO_CURSO', 'CO_IES', 'cc']]
k25 = c[(c.ano == 2025) & c.cc.notna()][['CO_CURSO', 'CO_IES', 'cc']]
p = k22.merge(k25, on=['CO_CURSO', 'CO_IES'], suffixes=('_22', '_25'))
p['pos22'] = p.cc_22.rank(ascending=False, method='min'); p['pos25'] = p.cc_25.rank(ascending=False, method='min')
print('Painel constante:', len(p), 'cursos; UFPR', p.loc[p.CO_CURSO == '12571', ['pos22', 'pos25']].values)
p.to_csv(f'{R}/federais_painel_constante.csv', index=False)

# ---------- itens de econometria e item 162871 ----------
it = pd.read_csv(f'{R}/itens_2025.csv')
print(it[it.oc1.isin(['OC01', 'OC02', 'OC03']) | it.oc2.isin(['OC01', 'OC02', 'OC03'])][['ordem_item', 'codigo_item', 'oc1', 'oc1_nome', 'oc2', 'p_UFPR', 'n_UFPR', 'p_Brasil']].round(3).to_string())
