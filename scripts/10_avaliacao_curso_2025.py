"""Avaliação do curso pelos concluintes (Questionário do Estudante 2025, itens 18 a 44).

Itens 18-42: escala de 1 (discordo totalmente) a 6 (concordo totalmente); 7 = não sei,
8 = não se aplica e branco ficam fora. Itens 28, 29, 40 e 41 tratam de EAD/polos e são
excluídos (a UFPR é presencial); a comparação usa só cursos presenciais.
Itens 43-44: recomendação de 0 a 10; NPS = % de 9-10 menos % de 0-6.
Agrupamento em dimensões: proposta deste estudo, inspirada nas dimensões usadas pelo
Inep no CPC (organização didático-pedagógica, infraestrutura, oportunidades de ampliação
da formação), não a classificação oficial.
O questionário é respondido pelos inscritos (inclusive ausentes à prova); não é possível
ligá-lo às notas individuais.
"""
import numpy as np, pandas as pd
R = 'resultados'
TXT = {18: 'Oportunidades de extensão', 19: 'TCC contribuiu para a formação', 20: 'Relação professor-aluno estimulou o estudo',
       21: 'Planos de ensino apresentados e discutidos', 22: 'Bibliografia indicada contribuiu', 23: 'Avaliações compatíveis com os conteúdos',
       24: 'Domínio dos conteúdos pelos professores', 25: 'Avaliações diversificadas', 26: 'Devolutivas das avaliações',
       27: 'Participação ativa nas aulas', 30: 'Oportunidades para superar dificuldades', 31: 'Coordenação disponível',
       32: 'Articulação teoria e prática', 33: 'Conhecimentos atualizados', 34: 'Disciplinas contribuíram para a formação profissional',
       35: 'Metodologias desafiaram a posição crítica', 36: 'Avaliações periódicas do curso pelos estudantes', 37: 'Ambiente virtual (AVA) adequado',
       38: 'Acesso à bibliografia', 39: 'Salas de aula adequadas', 42: 'Ambientes de aulas práticas adequados'}
DIM = {**{k: 'Didático-pedagógica' for k in [20, 21, 22, 23, 24, 25, 26, 27, 30, 31, 32, 33, 34, 35, 36]},
       **{k: 'Infraestrutura' for k in [37, 38, 39, 42]}, **{k: 'Ampliação da formação' for k in [18, 19]}}
c = pd.read_csv(f'{R}/painel_cursos.csv', dtype={'CO_CURSO': str})
c25 = c[c.ano == 2025].copy()
pres = set(c25[c25.presencial].CO_CURSO)
bench = set(c25[c25.rotulo.notna() & (c25.CO_CURSO != '12571')].CO_CURSO)
fed = set(c25[c25.federal & c25.presencial].CO_CURSO)
a = pd.read_csv('dados/2025/eco2025_arq4.csv', dtype=str)
a['CO_CURSO'] = a.CO_CURSO.str.strip()
a = a[a.CO_CURSO.isin(pres)]
L = a.melt(id_vars='CO_CURSO', value_vars=[f'QE_I{k}' for k in TXT], var_name='item', value_name='v')
L['item'] = L.item.str[4:].astype(int)
L['v'] = pd.to_numeric(L.v.str.strip(), errors='coerce')
L = L[L.v.between(1, 6)]
L['concorda'] = (L.v >= 5).astype(float)
L['dim'] = L.item.map(DIM)

def resumo(df):
    return pd.Series({'n': len(df), 'media': df.v.mean(), 'pct_concorda': 100 * df.concorda.mean()})

grp = {'UFPR': L[L.CO_CURSO == '12571'], 'Referência': L[L.CO_CURSO.isin(bench)],
       'Federais presenciais': L[L.CO_CURSO.isin(fed)], 'Presenciais (Brasil)': L}
it = pd.concat({g: d.groupby('item').apply(resumo) for g, d in grp.items()}, axis=1)
it.columns = [f'{a_}_{b_}' for a_, b_ in it.columns]
# posição da UFPR entre cursos presenciais com >= 10 respostas no item
cm = L.groupby(['item', 'CO_CURSO']).v.agg(['mean', 'size']).reset_index()
cm = cm[cm['size'] >= 10]
cm['pct'] = cm.groupby('item')['mean'].rank(pct=True) * 100
it['percentil_ufpr'] = cm[cm.CO_CURSO == '12571'].set_index('item').pct
it['dif_media_ref'] = it['UFPR_media'] - it['Referência_media']
it['dif_concorda_ref_pp'] = it['UFPR_pct_concorda'] - it['Referência_pct_concorda']
it['texto'] = it.index.map(TXT); it['dimensao'] = it.index.map(DIM)
it.to_csv(f'{R}/avaliacao_itens_2025.csv')

dim = pd.concat({g: d.groupby('dim').apply(resumo) for g, d in grp.items()}, axis=1)
dim.columns = [f'{a_}_{b_}' for a_, b_ in dim.columns]
dim.to_csv(f'{R}/avaliacao_dimensoes_2025.csv')

# NPS
nps = {}
for col, f in [('curso', 24), ('ies', 25)]:
    d = pd.read_csv(f'dados/2025/eco2025_arq{f}.csv', dtype=str)
    d['CO_CURSO'] = d.CO_CURSO.str.strip(); d = d[d.CO_CURSO.isin(pres)]
    q = f'QE_I{43 if f == 24 else 44}'
    d['v'] = pd.to_numeric(d[q].str.strip(), errors='coerce'); d = d.dropna(subset=['v'])
    for g, sel in {'UFPR': d.CO_CURSO == '12571', 'Referência': d.CO_CURSO.isin(bench),
                   'Federais presenciais': d.CO_CURSO.isin(fed), 'Presenciais (Brasil)': d.CO_CURSO.notna()}.items():
        x = d[sel].v
        nps[(col, g)] = {'n': len(x), 'pct_promotores': 100 * (x >= 9).mean(), 'pct_detratores': 100 * (x <= 6).mean(),
                         'nps': 100 * ((x >= 9).mean() - (x <= 6).mean())}
    # NPS por curso (>=10 respostas) e posição da UFPR
    pc = d.groupby('CO_CURSO').v.agg(lambda s: 100 * ((s >= 9).mean() - (s <= 6).mean())).rename('nps').to_frame()
    pc['n'] = d.groupby('CO_CURSO').size(); pc = pc[pc.n >= 10]
    pc['pct'] = pc.nps.rank(pct=True) * 100
    nps[(col, 'percentil_ufpr')] = {'nps': pc.loc['12571', 'pct'] if '12571' in pc.index else np.nan, 'n': len(pc)}
nps = pd.DataFrame(nps).T
nps.to_csv(f'{R}/avaliacao_nps_2025.csv')

# associação (ecológica) entre avaliação média do curso e desempenho
sat = L[L.dim == 'Didático-pedagógica'].groupby('CO_CURSO').v.agg(['mean', 'size'])
sat = sat[sat['size'] >= 100].join(c25.set_index('CO_CURSO')[['media_NT_GER', 'participantes', 'federal', 'publica']])
sat = sat[sat.participantes >= 5]
r_all = sat[['mean', 'media_NT_GER']].corr().iloc[0, 1]
r_pub = sat[sat.publica][['mean', 'media_NT_GER']].corr().iloc[0, 1]
pd.Series({'r_satisfacao_nota_todos': r_all, 'n_todos': len(sat), 'r_publicas': r_pub, 'n_publicas': int(sat.publica.sum())}).to_csv(f'{R}/avaliacao_correlacao_2025.csv')

pd.set_option('display.width', 250)
print(it[['texto', 'UFPR_n', 'UFPR_media', 'Referência_media', 'Federais presenciais_media', 'Presenciais (Brasil)_media', 'UFPR_pct_concorda', 'Referência_pct_concorda', 'dif_concorda_ref_pp', 'percentil_ufpr']].round(2).sort_values('dif_concorda_ref_pp').to_string())
print(dim.round(2).to_string())
print(nps.round(1).to_string())
print('correlação satisfação x nota:', round(r_all, 2), len(sat), '| públicas:', round(r_pub, 2))
