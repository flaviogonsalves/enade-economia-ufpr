"""Diagnóstico por área de conhecimento em 2015, 2018, 2022 e 2025, com a mesma classificação.

2015-2022: objetivas do componente específico (questões 9-35), classificadas a partir da leitura
das provas (resultados/classificacao_itens_historico.csv), pelo objeto de conhecimento principal,
nas 16 categorias do Mapa da Prova 2025. Itens anulados ficam fora.
2025: classificação oficial do Mapa da Prova (resultados/itens_2025.csv), mesmos blocos.
UFPR = todos os códigos do curso no ano (12571 e 49468 em 2015/2018).
Medida: diferença média de acerto por item (p.p.) da UFPR em relação ao Brasil e aos cursos de
referência; IC 95% por bootstrap dos estudantes da UFPR (1.000 réplicas).
"""
import numpy as np, pandas as pd
R = 'resultados'
BLOCO = {'OC01': 'Quantitativos', 'OC02': 'Quantitativos', 'OC03': 'Quantitativos',
         'OC04': 'Teoria econômica', 'OC05': 'Teoria econômica', 'OC06': 'Teoria econômica',
         'OC13': 'Teoria econômica', 'OC15': 'Teoria econômica',
         'OC08': 'História e pensamento', 'OC09': 'História e pensamento',
         'OC11': 'História e pensamento', 'OC12': 'História e pensamento',
         'OC07': 'Economia aplicada e brasileira', 'OC10': 'Economia aplicada e brasileira',
         'OC14': 'Economia aplicada e brasileira', 'OC16': 'Economia aplicada e brasileira'}
NOMES = {'OC01': 'Estatística', 'OC02': 'Matemática', 'OC03': 'Econometria', 'OC04': 'Contabilidade social',
         'OC05': 'Macroeconomia', 'OC06': 'Microeconomia', 'OC07': 'Economia industrial', 'OC08': 'Economia política',
         'OC09': 'Formação econômica do Brasil', 'OC10': 'Economia brasileira contemporânea',
         'OC11': 'História econômica geral', 'OC12': 'História do pensamento', 'OC13': 'Economia internacional',
         'OC14': 'Setor público', 'OC15': 'Monetária e financeira', 'OC16': 'Desenvolvimento'}
c = pd.read_csv(f'{R}/painel_cursos.csv', dtype={'CO_CURSO': str})
UFPR = ['12571', '49468']
cls = pd.read_csv(f'{R}/classificacao_itens_historico.csv')

def matriz(ano):
    a = pd.read_csv(f'dados/{ano}/eco{ano}_arq3.csv', dtype=str, keep_default_na=False)
    a = a[a.TP_PRES.str.strip() == '555'].copy(); a['CO_CURSO'] = a.CO_CURSO.str.strip()
    col = 'DS_VT_ACE_OCE' if ano < 2025 else 'DS_VT_ACE_OBJ'
    v = a[col].str.strip(); L = v.str.len().mode()[0]; a = a[v.str.len() == L]
    M = np.array([list(s) for s in a[col].str.strip()])
    val = np.where(M == '1', 1.0, np.where(M == '0', 0.0, np.nan))
    if ano == 2025:  # só os 50 itens do componente específico (posições 26-75 do vetor)
        val = val[:, 25:]
    return a, val

def itens_meta(ano):
    if ano < 2025:
        d = cls[(cls.ano == ano)].sort_values('questao').reset_index(drop=True)
        d['col'] = range(len(d)); return d[d.anulada == 0][['col', 'oc1']]
    it = pd.read_csv(f'{R}/itens_2025.csv')
    fg = [o for o in range(1, 76) if o <= 15 or 46 <= o <= 50 or 61 <= o <= 65]
    ce = [o for o in range(1, 76) if o not in fg]
    it = it[it.componente == 'CE'].set_index('ordem_item')
    return pd.DataFrame({'col': range(50), 'oc1': [it.loc[o, 'oc1'] for o in ce]})

rows = []
rng = np.random.default_rng(42)
for ano in [2015, 2018, 2022, 2025]:
    a, val = matriz(ano)
    meta = itens_meta(ano)
    bench = c[(c.ano == ano) & c.rotulo.notna() & ~c.CO_CURSO.isin(UFPR)].CO_CURSO
    g_u = a.CO_CURSO.isin(UFPR).values; g_r = a.CO_CURSO.isin(bench).values
    pB = np.nanmean(val, axis=0); pR = np.nanmean(val[g_r], axis=0); U = val[g_u]
    meta['bloco'] = meta.oc1.map(BLOCO)
    for nivel in ['bloco', 'oc1', 'todos']:
        grupos = meta.groupby(nivel) if nivel != 'todos' else [('Componente específico (todos)', meta)]
        for k, gm in grupos:
            idx = gm.col.values
            pu = np.nanmean(U[:, idx], axis=0)
            boots = [np.nanmean(np.nanmean(U[rng.integers(0, len(U), len(U))][:, idx], axis=0) - pB[idx]) for _ in range(1000)]
            rows.append({'ano': ano, 'nivel': nivel, 'area': k, 'nome': NOMES.get(k, k), 'n_itens': len(idx),
                         'n_ufpr': int(g_u.sum()), 'n_ref_cursos': int(len(bench)),
                         'acerto_ufpr': 100 * pu.mean(), 'acerto_brasil': 100 * pB[idx].mean(), 'acerto_ref': 100 * pR[idx].mean(),
                         'dif_brasil_pp': 100 * (pu - pB[idx]).mean(),
                         'ic95_inf': 100 * np.percentile(boots, 2.5), 'ic95_sup': 100 * np.percentile(boots, 97.5),
                         'dif_ref_pp': 100 * (pu - pR[idx]).mean()})
d = pd.DataFrame(rows)
d.to_csv(f'{R}/areas_historico.csv', index=False)
pd.set_option('display.width', 250)
b = d[d.nivel.isin(['bloco', 'todos'])]
print(b.pivot_table(index='area', columns='ano', values='dif_brasil_pp').round(1))
print(b.pivot_table(index='area', columns='ano', values='dif_ref_pp').round(1))
print(b.pivot_table(index='area', columns='ano', values='n_itens'))
print(b[['ano', 'area', 'ic95_inf', 'ic95_sup']].round(1).to_string(index=False))
o = d[d.nivel == 'oc1']
print(o.pivot_table(index='nome', columns='ano', values='dif_ref_pp').round(1))
print(o.pivot_table(index='nome', columns='ano', values='n_itens'))
