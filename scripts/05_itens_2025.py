"""Diagnóstico por item e por área de conhecimento (Enade 2025, Ciências Econômicas).

Vetor DS_VT_ACE_OBJ (75 posições): bloco de 25 itens de Formação Geral seguido
do bloco de 50 itens de Componente Específico, cada bloco em ordem crescente de
ORDEM_ITEM do mapa de rotação (planilha '20'). Código 7 = item não aplicado no
caderno do estudante; 1 = acerto; 0 = erro. O mapeamento foi verificado
recalculando os acertos a partir de escolhas e gabaritos (0 divergências).
Classificação do conteúdo: Mapa da Prova oficial (competência, habilidade e
objetos de conhecimento), associado à posição do item no caderno.
Denominador de cada item = estudantes presentes (TP_PRES=555) que receberam o item.
"""
import sys, os
import numpy as np, pandas as pd
R = 'resultados'
ROT = sys.argv[1]
mp = pd.read_csv('mapa_prova_2025.csv')
rot = pd.read_excel(ROT, sheet_name='20', dtype=str)
rot['ORDEM_ITEM'] = rot.ORDEM_ITEM.astype(int)
fg = [o for o in range(1, 76) if o <= 15 or 46 <= o <= 50 or 61 <= o <= 65]
ce = [o for o in range(1, 76) if o not in fg]
ordem_vet = fg + ce  # posição no vetor -> ORDEM_ITEM

# classificação de cada ORDEM_ITEM (a partir do caderno em que aparece; checa consistência)
cls = {}
for k in range(1, 6):
    col = f'0{k}'
    for o, p in zip(rot.ORDEM_ITEM, rot[col]):
        if p == '-':
            continue
        r = mp[(mp.caderno_seq == k) & (mp.pos == int(p))].iloc[0]
        rec = (r.competencia_cod, r.habilidade_cod, r.oc1_cod, r.oc1_nome, r.oc2_cod, r.oc2_nome)
        if o in cls:
            assert cls[o][:3] == rec[:3], (o, cls[o], rec)
        cls[o] = rec
itens = pd.DataFrame([(o, rot.loc[rot.ORDEM_ITEM == o, 'CODIGO_ITEM'].iloc[0], *cls[o]) for o in range(1, 76)],
                     columns=['ordem_item', 'codigo_item', 'competencia', 'habilidade', 'oc1', 'oc1_nome', 'oc2', 'oc2_nome'])
itens['componente'] = np.where(itens.ordem_item.isin(fg), 'FG', 'CE')

a = pd.read_csv('dados/2025/eco2025_arq3.csv', dtype=str, keep_default_na=False)
a = a[(a.TP_PRES.str.strip() == '555') & (a.DS_VT_ACE_OBJ.str.len() == 75)].copy()
a['CO_CURSO'] = a.CO_CURSO.str.strip()
M = np.array([list(s) for s in a.DS_VT_ACE_OBJ])  # n x 75
val = np.where(M == '1', 1.0, np.where(M == '0', 0.0, np.nan))
ordem_cols = ordem_vet

c = pd.read_csv(f'{R}/painel_cursos.csv', dtype={'CO_CURSO': str})
c25 = c[c.ano == 2025]
BENCH = c25.dropna(subset=['rotulo']).set_index('CO_CURSO').rotulo.to_dict()
grupos = {
    'UFPR': a.CO_CURSO.eq('12571').values,
    'Brasil': np.ones(len(a), bool),
    'Federais': a.CO_CURSO.isin(c25[c25.federal & c25.presencial].CO_CURSO).values,
    'Referência': a.CO_CURSO.isin([k for k in BENCH if k != '12571']).values,
    'Top 20 cursos': a.CO_CURSO.isin(c25.nsmallest(20, 'posicao').CO_CURSO.drop(c25[c25.CO_CURSO=='12571'].index, errors='ignore')).values & ~a.CO_CURSO.eq('12571').values,
}
res = itens.set_index('ordem_item').copy()
for g, m in grupos.items():
    sub = val[m]
    p = np.nanmean(sub, axis=0); n = np.sum(~np.isnan(sub), axis=0)
    res[f'p_{g}'] = pd.Series(p, index=ordem_cols)
    res[f'n_{g}'] = pd.Series(n, index=ordem_cols)
res['dif_UFPR_Brasil_pp'] = 100 * (res.p_UFPR - res.p_Brasil)
res['dif_UFPR_Referencia_pp'] = 100 * (res.p_UFPR - res['p_Referência'])
lg = lambda p: np.log(np.clip(p, .01, .99) / (1 - np.clip(p, .01, .99)))
res['dif_logit_UFPR_Brasil'] = lg(res.p_UFPR) - lg(res.p_Brasil)
# erro-padrão da diferença (aproximação binomial)
se = np.sqrt(res.p_UFPR * (1 - res.p_UFPR) / res.n_UFPR + res.p_Brasil * (1 - res.p_Brasil) / res.n_Brasil)
res['z_dif'] = (res.p_UFPR - res.p_Brasil) / se
res.reset_index().to_csv(f'{R}/itens_2025.csv', index=False)

# ---------- agregação por área: estudante-nível (média de acertos nos itens da área) ----------
def por_area(chave, nome_col):
    linhas = []
    for area, grp in res.groupby(chave):
        idx = [ordem_cols.index(o) for o in grp.index]
        row = {'area': area, 'nome': grp[nome_col].iloc[0] if nome_col else area, 'n_itens': len(idx)}
        for g, m in grupos.items():
            sub = val[m][:, idx]
            row[f'acerto_{g}'] = np.nanmean(sub) * 100
        # dif. média por item e IC por bootstrap de estudantes da UFPR
        uf = val[grupos['UFPR']][:, idx]; br = res.loc[grp.index, 'p_Brasil'].values
        dif = np.nanmean(uf, axis=0) - br
        rng = np.random.default_rng(42); boots = []
        for _ in range(1000):
            s = uf[rng.integers(0, len(uf), len(uf))]
            boots.append(np.nanmean(np.nanmean(s, axis=0) - br))
        row['dif_media_item_pp'] = 100 * np.nanmean(dif)
        row['ic95_inf'], row['ic95_sup'] = 100 * np.percentile(boots, [2.5, 97.5])
        row['dif_vs_referencia_pp'] = row['acerto_UFPR'] - row['acerto_Referência']
        row['dif_vs_top20_pp'] = row['acerto_UFPR'] - row['acerto_Top 20 cursos']
        linhas.append(row)
    return pd.DataFrame(linhas)

ce_ = res[res.componente == 'CE']
# área por objeto de conhecimento principal (OC1); itens com OC2 também contados em OC2 numa variante
oc = por_area(ce_['oc1'], 'oc1_nome').sort_values('dif_media_item_pp', ascending=False)
oc.to_csv(f'{R}/areas_oc1_2025.csv', index=False)
comp = por_area(res['componente'] + '_' + res['competencia'].fillna(''), None)
comp.to_csv(f'{R}/competencias_2025.csv', index=False)
# blocos curriculares
bloco = {'OC01': 'Quantitativos', 'OC02': 'Quantitativos', 'OC03': 'Quantitativos',
         'OC05': 'Teoria econômica', 'OC06': 'Teoria econômica', 'OC04': 'Teoria econômica', 'OC15': 'Teoria econômica', 'OC13': 'Teoria econômica',
         'OC08': 'História e pensamento', 'OC09': 'História e pensamento', 'OC11': 'História e pensamento', 'OC12': 'História e pensamento',
         'OC10': 'Economia aplicada e brasileira', 'OC14': 'Economia aplicada e brasileira', 'OC16': 'Economia aplicada e brasileira', 'OC07': 'Economia aplicada e brasileira'}
ce2 = ce_.copy(); ce2['bloco'] = ce2.oc1.map(bloco)
bl = por_area(ce2['bloco'], None)
bl.to_csv(f'{R}/blocos_2025.csv', index=False)

# quantitativo "amplo": item com OC1 ou OC2 em métodos quantitativos
quant = ce_.oc1.isin(['OC01', 'OC02', 'OC03']) | ce_.oc2.isin(['OC01', 'OC02', 'OC03'])
ce3 = ce_.copy(); ce3['quant_amplo'] = np.where(quant, 'Itens com conteúdo quantitativo (OC1 ou OC2)', 'Demais itens CE')
qa = por_area(ce3['quant_amplo'], None); qa.to_csv(f'{R}/quant_amplo_2025.csv', index=False)

pd.set_option('display.width', 250)
cols = ['area', 'nome', 'n_itens', 'acerto_UFPR', 'acerto_Brasil', 'acerto_Referência', 'acerto_Top 20 cursos', 'dif_media_item_pp', 'ic95_inf', 'ic95_sup', 'dif_vs_referencia_pp']
for t in [oc, comp, bl, qa]:
    print(t[cols].round(1).to_string(index=False)); print()
print('itens anulados?', (np.isnan(res.p_Brasil)).sum())
print(res.sort_values('dif_UFPR_Brasil_pp')[['componente', 'oc1_nome', 'p_UFPR', 'p_Brasil', 'dif_UFPR_Brasil_pp']].head(8).round(2).to_string())
print(res.sort_values('dif_UFPR_Brasil_pp')[['componente', 'oc1_nome', 'p_UFPR', 'p_Brasil', 'dif_UFPR_Brasil_pp']].tail(8).round(2).to_string())
