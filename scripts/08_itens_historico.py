"""Acerto por item do componente específico (objetivas) em 2015, 2018 e 2022.

Vetores DS_VT_ACE_OCE / DS_VT_GAB_OCE_FIN: um caractere por questão objetiva do
componente específico, na ordem da prova (questões 9 a 35 do caderno único).
Acerto = '1', erro = '0'; demais códigos (anulada, branco/rasura, etc.) ficam fora.
Saída: resultados/itens_historico.csv  (ano, posição, questão, acerto UFPR/Brasil/referência)
A classificação por objeto de conhecimento é feita à parte, lendo as provas
(resultados/classificacao_itens_historico.csv), e unida no script 09.
"""
import numpy as np, pandas as pd
R = 'resultados'
c = pd.read_csv(f'{R}/painel_cursos.csv', dtype={'CO_CURSO': str})
BENCH = [k for k in c.dropna(subset=['rotulo']).CO_CURSO.unique() if k not in ('12571', '49468')]
out = []
for ano in [2015, 2018, 2022]:
    a = pd.read_csv(f'dados/{ano}/eco{ano}_arq3.csv', dtype=str, keep_default_na=False)
    a = a[a.TP_PRES.str.strip() == '555'].copy()
    a['CO_CURSO'] = a.CO_CURSO.str.strip()
    v = a.DS_VT_ACE_OCE.str.strip()
    L = v.str.len().mode()[0]
    a = a[v.str.len() == L]
    M = np.array([list(s) for s in a.DS_VT_ACE_OCE.str.strip()])
    val = np.where(M == '1', 1.0, np.where(M == '0', 0.0, np.nan))
    gab = a.DS_VT_GAB_OCE_FIN.str.strip().mode()[0]
    grupos = {'UFPR': a.CO_CURSO.isin(['12571', '49468']).values,
              'Brasil': np.ones(len(a), bool),
              'Referencia': a.CO_CURSO.isin(BENCH).values}
    for j in range(L):
        row = {'ano': ano, 'pos': j + 1, 'questao': j + 9, 'gabarito': gab[j] if j < len(gab) else ''}
        for g, m in grupos.items():
            col = val[m][:, j]
            row[f'p_{g}'] = np.nanmean(col) if np.isfinite(col).any() else np.nan
            row[f'n_{g}'] = int(np.isfinite(col).sum())
        out.append(row)
    print(ano, 'itens', L, 'gabarito', gab, 'códigos', dict(zip(*np.unique(M, return_counts=True))))
d = pd.DataFrame(out)
d['dif_UFPR_Brasil_pp'] = 100 * (d.p_UFPR - d.p_Brasil)
d['dif_UFPR_Ref_pp'] = 100 * (d.p_UFPR - d.p_Referencia)
d.to_csv(f'{R}/itens_historico.csv', index=False)
print(d.round(3).to_string())
