"""Modelos associativos (ecológicos) do desempenho dos cursos, ajustados pelo perfil discente.

Os microdados públicos não permitem vincular a nota ao questionário no nível do
estudante (LGPD). Por isso, a unidade de análise é o curso-ano: média padronizada
(z) da Nota Geral dos participantes, explicada por composição agregada dos
inscritos e características do curso. O resíduo da UFPR indica o desempenho
"acima/abaixo do esperado dado o perfil observável" - não é valor agregado causal.
Também: decomposição 2022->2025 e análise de sensibilidade à não participação.
"""
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
R = 'resultados'
c = pd.read_csv(f'{R}/painel_cursos.csv', dtype={'CO_CURSO': str})
p = pd.read_csv(f'{R}/perfil_cursos.csv', dtype={'CO_CURSO': str})
d = c.merge(p, on=['CO_CURSO', 'ano'], how='left')
# parcela de inscritos do turno noturno (arquivo 2 dos microdados; 2015: IN_NOTURNO; demais: CO_TURNO_GRADUACAO = 4)
tn = []
for ano in [2015, 2018, 2022, 2025]:
    a2 = pd.read_csv(f'dados/{ano}/eco{ano}_arq2.csv', dtype=str)
    a2['CO_CURSO'] = a2.CO_CURSO.str.strip()
    a2['noturno'] = (a2.IN_NOTURNO.str.strip() == '1') if ano == 2015 else (a2.CO_TURNO_GRADUACAO.str.strip() == '4')
    tn.append(a2.groupby('CO_CURSO').noturno.mean().reset_index().assign(ano=ano))
d = d.merge(pd.concat(tn), on=['CO_CURSO', 'ano'], how='left')
d = d[(d.participantes >= 5) & d.z_nt_ger.notna()].copy()
d['ln_part'] = np.log(d.participantes)
d['regiao'] = d.CO_REGIAO_CURSO.astype(str).str.strip()
d['categ'] = np.select([d.federal, d.publica], ['federal', 'estadual_municipal'], 'privada')
d['ufpr'] = d.CO_CURSO.isin(['12571', '49468'])
X = 'mae_superior + renda_mais10sm + renda_ate3sm + branca + nao_trabalha + acao_afirmativa + estudo_8h_mais + noturno + C(categ) + presencial + C(regiao) + ln_part + taxa_participacao'

out, resid = [], []
for ano, g in d.groupby('ano'):
    g = g.dropna(subset=['mae_superior', 'renda_mais10sm', 'nao_trabalha', 'estudo_8h_mais'])
    m = smf.wls(f'z_nt_ger ~ {X}', data=g, weights=g.participantes).fit(cov_type='HC1')
    g = g.assign(pred=m.fittedvalues, resid=m.resid)
    g['rank_resid'] = g.resid.rank(ascending=False, method='min')
    g['n'] = len(g)
    resid.append(g)
    for k in m.params.index:
        out.append({'ano': ano, 'termo': k, 'coef': m.params[k], 'ep': m.bse[k], 'p': m.pvalues[k], 'r2': m.rsquared, 'n': int(m.nobs)})
coefs = pd.DataFrame(out); coefs.to_csv(f'{R}/modelo_coeficientes.csv', index=False)
resid = pd.concat(resid)
u = resid[resid.ufpr][['ano', 'CO_CURSO', 'z_nt_ger', 'pred', 'resid', 'rank_resid', 'n', 'posicao']]
u.to_csv(f'{R}/modelo_ufpr_residuos.csv', index=False)
resid[['ano', 'CO_CURSO', 'sigla', 'rotulo', 'participantes', 'z_nt_ger', 'pred', 'resid', 'rank_resid', 'noturno']].to_csv(f'{R}/modelo_residuos_todos.csv', index=False)

# modelo empilhado com efeitos fixos de ano (z já é relativo ao ano)
dd = d.dropna(subset=['mae_superior', 'renda_mais10sm', 'nao_trabalha', 'estudo_8h_mais'])
mp_ = smf.wls(f'z_nt_ger ~ {X} + C(ano)', data=dd, weights=dd.participantes).fit(cov_type='cluster', cov_kwds={'groups': dd.CO_CURSO})
pd.DataFrame({'coef': mp_.params, 'ep': mp_.bse, 'p': mp_.pvalues}).to_csv(f'{R}/modelo_empilhado.csv')

# decomposição 2022 -> 2025 (coeficientes do modelo empilhado)
vars_ = ['mae_superior', 'renda_mais10sm', 'renda_ate3sm', 'branca', 'nao_trabalha', 'acao_afirmativa', 'estudo_8h_mais', 'noturno', 'ln_part', 'taxa_participacao']
a22 = dd[(dd.ano == 2022) & (dd.CO_CURSO == '12571')].iloc[0]
a25 = dd[(dd.ano == 2025) & (dd.CO_CURSO == '12571')].iloc[0]
dec = pd.DataFrame({'2022': a22[vars_], '2025': a25[vars_]})
dec['variacao'] = dec['2025'] - dec['2022']
dec['coef_empilhado'] = mp_.params[vars_]
dec['contribuicao_z'] = dec.variacao * dec.coef_empilhado
dec.loc['TOTAL explicado pela composição'] = [np.nan, np.nan, np.nan, np.nan, dec.contribuicao_z.sum()]
dec.loc['Variação observada de z'] = [a22.z_nt_ger, a25.z_nt_ger, a25.z_nt_ger - a22.z_nt_ger, np.nan, np.nan]
dec.to_csv(f'{R}/decomposicao_2022_2025.csv')

# sensibilidade à não participação (2025): ausentes recebem nota hipotética
e = pd.read_csv(f'{R}/estudantes_notas.csv', dtype={'CO_CURSO': str})
e25 = e[e.ano == 2025]
cc = c[c.ano == 2025].set_index('CO_CURSO')
okc = cc[cc.participantes >= 2]
uf = e25[e25.CO_CURSO == '12571'].NT_GER
aus = int(cc.loc['12571', 'inscritos'] - cc.loc['12571', 'participantes'])
cen = {'Oficial (só participantes)': None,
       'Ausentes = p25 da UFPR': uf.quantile(.25), 'Ausentes = p10 da UFPR': uf.quantile(.10),
       'Ausentes = mediana nacional': e25.NT_GER.median(), 'Ausentes = p25 nacional': e25.NT_GER.quantile(.25)}
rows = []
mu, sd = okc.media_NT_GER.mean(), okc.media_NT_GER.std(ddof=1)
z = (okc.media_NT_GER - mu) / sd
inr = z[(z >= -3) & (z <= 3)]
for k, v in cen.items():
    med = uf.mean() if v is None else (uf.sum() + v * aus) / (len(uf) + aus)
    zz = (med - mu) / sd
    nc = float(np.clip(5 * (zz - inr.min()) / (inr.max() - inr.min()), 0, 5))
    pos = int((okc.drop('12571').cc > nc).sum() + 1)
    rows.append({'cenario': k, 'media_nt_ger': med, 'conceito_continuo_aprox': nc, 'posicao_aprox': pos})
sens = pd.DataFrame(rows); sens.to_csv(f'{R}/sensibilidade_participacao_2025.csv', index=False)

pd.set_option('display.width', 250)
print(u.round(3).to_string(index=False))
print(coefs[coefs.ano == 2025].round(3).to_string(index=False))
print(pd.DataFrame({'coef': mp_.params, 'p': mp_.pvalues}).round(3).to_string(), 'R2', round(mp_.rsquared, 3), 'n', int(mp_.nobs))
print(dec.round(3).to_string())
print(sens.round(3).to_string(index=False))
