"""Benchmarking 2025 e posição relativa histórica (UFPR x cursos de referência x Brasil).

Saídas em resultados/:
  benchmark_2025.csv         cursos de referência, estatísticas de estudantes
  ufpr_historico.csv         série relativa da UFPR (curso e estudantes)
  quantis_2025.csv           quantis da Nota Geral: UFPR x Brasil x referência
  benchmark_historico.csv    posição/percentil dos cursos de referência por ano
"""
import pandas as pd, numpy as np

R = 'resultados'
c = pd.read_csv(f'{R}/painel_cursos.csv', dtype={'CO_CURSO': str})
e = pd.read_csv(f'{R}/estudantes_notas.csv', dtype={'CO_CURSO': str})
UFPR = ['12571', '49468']
BENCH = c.dropna(subset=['rotulo']).set_index('CO_CURSO').rotulo.to_dict()

# ---------- 2025: estatísticas de estudantes por curso de referência ----------
e25 = e[e.ano == 2025].copy()
p90 = e25.NT_GER.quantile(0.9); p75 = e25.NT_GER.quantile(0.75); p50 = e25.NT_GER.median()
def stats(d):
    return pd.Series({
        'participantes': len(d), 'media_nt_ger': d.NT_GER.mean(), 'dp': d.NT_GER.std(),
        'p10': d.NT_GER.quantile(.1), 'p25': d.NT_GER.quantile(.25), 'mediana': d.NT_GER.median(),
        'p75': d.NT_GER.quantile(.75), 'p90': d.NT_GER.quantile(.9),
        'media_obj': d.NT_OBJ.mean(), 'media_dis': d.NT_DIS.mean(),
        'pct_top10_nacional': (d.NT_GER >= p90).mean() * 100,
        'pct_top25_nacional': (d.NT_GER >= p75).mean() * 100,
        'pct_abaixo_mediana': (d.NT_GER < p50).mean() * 100,
    })
sel = e25[e25.CO_CURSO.isin(list(BENCH))]
b = sel.groupby('CO_CURSO').apply(stats)
b['curso'] = b.index.map(BENCH)
cc25 = c[c.ano == 2025].set_index('CO_CURSO')
b = b.join(cc25[['cc', 'faixa', 'posicao', 'inscritos', 'taxa_participacao', 'federal']])
nac = stats(e25); nac['curso'] = 'Brasil (todos os estudantes)'
fed = stats(e25[e25.CO_CURSO.isin(cc25[cc25.federal & cc25.presencial].index)]); fed['curso'] = 'Federais presenciais'
b = pd.concat([b.sort_values('cc', ascending=False), nac.to_frame().T, fed.to_frame().T])
b.to_csv(f'{R}/benchmark_2025.csv')

# posição entre universidades federais
f25 = cc25[cc25.federal & cc25.cc.notna()].sort_values('cc', ascending=False)
f25['pos_federais'] = range(1, len(f25) + 1)
f25[['sigla', 'municipio', 'uf', 'participantes', 'cc', 'faixa', 'pos_federais']].to_csv(f'{R}/ranking_federais_2025.csv')

# ---------- quantis 2025 ----------
qs = [.05, .1, .25, .5, .75, .9, .95]
ref = [k for k in BENCH if k not in UFPR]
q = pd.DataFrame({
    'UFPR': e25[e25.CO_CURSO == '12571'].NT_GER.quantile(qs),
    'Brasil': e25.NT_GER.quantile(qs),
    'Referência (11 cursos)': e25[e25.CO_CURSO.isin(ref)].NT_GER.quantile(qs),
})
q['UFPR - Brasil'] = q.UFPR - q.Brasil
q.index = [f'p{int(x*100)}' for x in qs]
q.to_csv(f'{R}/quantis_2025.csv')

# ---------- série histórica relativa da UFPR ----------
rows = []
for ano in [2015, 2018, 2022, 2025]:
    ea = e[e.ano == ano]; ca = c[c.ano == ano]
    u = ea[ea.CO_CURSO.isin(UFPR)]
    cu = ca[ca.CO_CURSO.isin(UFPR)]
    # curso "UFPR agregado": média dos estudantes dos dois códigos, posicionada na distribuição de médias de cursos
    med = u.NT_GER.mean()
    ok = ca[ca.participantes >= 2]
    z_agr = (med - ok.media_NT_GER.mean()) / ok.media_NT_GER.std(ddof=1)
    pct_agr = (ok.media_NT_GER < med).mean() * 100
    pos_agr = (ok.media_NT_GER > med).sum() + 1
    rows.append({
        'ano': ano, 'codigos': '+'.join(sorted(u.CO_CURSO.unique())),
        'inscritos': int(cu.inscritos.sum()), 'participantes': len(u),
        'taxa_participacao': len(u) / cu.inscritos.sum(),
        'taxa_participacao_brasil': ca.participantes.sum() / ca.inscritos.sum(),
        'media_nt_ger_ufpr': med, 'media_nt_ger_brasil_estud': ea.NT_GER.mean(),
        'z_estudante_medio': u.z_est.mean(), 'percentil_estudante_mediano': u.pct_nacional.median(),
        'pct_top10_nacional': (u.NT_GER >= ea.NT_GER.quantile(.9)).mean() * 100,
        'pct_top25_nacional': (u.NT_GER >= ea.NT_GER.quantile(.75)).mean() * 100,
        'z_curso_agregado': z_agr, 'percentil_curso_agregado': pct_agr,
        'posicao_curso_agregado_por_nota_geral': pos_agr, 'n_cursos': len(ok),
        'cc_12571': cu.loc[cu.CO_CURSO == '12571', 'cc'].squeeze(),
        'posicao_12571': cu.loc[cu.CO_CURSO == '12571', 'posicao'].squeeze(),
        'cc_49468': cu.loc[cu.CO_CURSO == '49468', 'cc'].squeeze() if (cu.CO_CURSO == '49468').any() else np.nan,
        'media_fg': u.NT_FG.mean() if ano < 2025 else np.nan,
        'media_ce': u.NT_CE.mean() if ano < 2025 else np.nan,
        'z_fg': ((u.NT_FG - ea.NT_FG.mean()) / ea.NT_FG.std()).mean() if ano < 2025 else np.nan,
        'z_ce': ((u.NT_CE - ea.NT_CE.mean()) / ea.NT_CE.std()).mean() if ano < 2025 else np.nan,
    })
h = pd.DataFrame(rows)
h.to_csv(f'{R}/ufpr_historico.csv', index=False)

# ---------- histórico dos cursos de referência ----------
bh = c[c.CO_CURSO.isin(list(BENCH))][['ano', 'CO_CURSO', 'rotulo', 'participantes', 'cc', 'faixa', 'posicao', 'n_cursos_conceito', 'percentil', 'z_nt_ger']]
bh.to_csv(f'{R}/benchmark_historico.csv', index=False)

pd.set_option('display.width', 250)
print(b[['curso', 'participantes', 'media_nt_ger', 'dp', 'mediana', 'pct_top10_nacional', 'pct_abaixo_mediana', 'cc', 'posicao', 'taxa_participacao']].round(2).to_string())
print(q.round(1).to_string())
print(h.round(3).T.to_string())
print(bh.pivot_table(index='rotulo', columns='ano', values='posicao').to_string())
print('UFPR entre federais:', f25.loc['12571', 'pos_federais'], 'de', len(f25))
