"""Painel curso-ano (2015, 2018, 2022, 2025) para Ciências Econômicas.

Para cada curso e ano: inscritos, participantes válidos (TP_PRES = 555), média
da nota geral, afastamento padronizado e Conceito Enade contínuo reproduzido
segundo a metodologia do Inep de cada edição:
  - 2015-2022: NP_FG e NP_CE padronizadas separadamente; NC = 0,25 FG + 0,75 CE
  - 2025 (NT 11/2026): padronização da Nota Geral (80% objetiva + 20% discursiva)
Também gera a base de estudantes (notas) e indicadores de perfil por curso-ano.
"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from util import num

ANOS = [2015, 2018, 2022, 2025]
D = 'dados'
OUT = 'resultados'
os.makedirs(OUT, exist_ok=True)

UFPR = {'12571': 'UFPR (12571)', '49468': 'UFPR (49468)'}
BENCH = {  # códigos e-MEC dos cursos de referência (verificados na planilha 2025)
    '2899': 'USP', '2697': 'Unicamp', '12948': 'UFMG', '14366': 'UFRJ',
    '13714': 'UFRGS', '14220': 'UFSC', '122': 'UnB', '63414': 'FGV EESP',
    '49315': 'FGV EPGE', '18722': 'Insper', '10870': 'PUC-Rio', '13574': 'UFPE',
}


def ler(ano, arq):
    return pd.read_csv(f'{D}/{ano}/eco{ano}_arq{arq}.csv', dtype=str, keep_default_na=False)


def nota_pad(x):
    z = (x - x.mean()) / x.std(ddof=1)
    inr = z[(z >= -3) & (z <= 3)]
    return z, np.clip(5 * (z - inr.min()) / (inr.max() - inr.min()), 0, 5)


def faixa(nc):
    return pd.cut(nc, [-0.01, 0.945, 1.945, 2.945, 3.945, 5.01], labels=[1, 2, 3, 4, 5], right=False).astype(float)


cursos, estud = [], []
for ano in ANOS:
    a3 = ler(ano, 3)
    a3['CO_CURSO'] = a3.CO_CURSO.str.strip()
    insc = a3.groupby('CO_CURSO').size().rename('inscritos')
    v = a3[a3.TP_PRES.str.strip() == '555'].copy()
    cols = ['NT_GER', 'NT_FG', 'NT_CE'] if ano < 2025 else ['NT_GER', 'NT_OBJ', 'NT_DIS']
    for c in cols:
        v[c] = num(v[c])
    v = v.dropna(subset=['NT_GER'])
    e = v[['CO_CURSO'] + cols].copy(); e['ano'] = ano
    estud.append(e)
    g = v.groupby('CO_CURSO')[cols].mean().add_prefix('media_')
    g['participantes'] = v.groupby('CO_CURSO').size()
    g['dp_nt_ger'] = v.groupby('CO_CURSO').NT_GER.std()
    g = g.join(insc, how='outer').reset_index()
    g['participantes'] = g.participantes.fillna(0).astype(int)
    ok = g.participantes >= 2
    if ano < 2025:
        _, npfg = nota_pad(g.loc[ok, 'media_NT_FG'])
        _, npce = nota_pad(g.loc[ok, 'media_NT_CE'])
        g.loc[ok, 'cc'] = 0.25 * npfg + 0.75 * npce
    else:
        _, npg = nota_pad(g.loc[ok, 'media_NT_GER'])
        g.loc[ok, 'cc'] = npg
    g.loc[ok, 'z_nt_ger'] = (g.loc[ok, 'media_NT_GER'] - g.loc[ok, 'media_NT_GER'].mean()) / g.loc[ok, 'media_NT_GER'].std(ddof=1)
    g['faixa'] = faixa(g.cc)
    g['posicao'] = g.cc.rank(ascending=False, method='min')
    g['n_cursos_conceito'] = ok.sum()
    g['percentil'] = 100 * (1 - (g.posicao - 1) / g.n_cursos_conceito)
    g['taxa_participacao'] = g.participantes / g.inscritos
    a1 = ler(ano, 1)
    a1['CO_CURSO'] = a1.CO_CURSO.str.strip()
    car = a1.drop_duplicates('CO_CURSO').set_index('CO_CURSO')[['CO_IES', 'CO_CATEGAD', 'CO_MODALIDADE', 'CO_UF_CURSO', 'CO_REGIAO_CURSO']]
    g = g.join(car, on='CO_CURSO')
    g['ano'] = ano
    cursos.append(g)

cursos = pd.concat(cursos, ignore_index=True)
cursos['publica'] = cursos.CO_CATEGAD.str.strip().isin(['1', '2', '3'])
cursos['federal'] = cursos.CO_CATEGAD.str.strip() == '1'
cursos['presencial'] = cursos.CO_MODALIDADE.str.strip() == '1'
cursos['rotulo'] = cursos.CO_CURSO.map({**UFPR, **BENCH})
of = pd.read_csv('econ2025_oficial.csv')
of = of[of.co_curso.notna()]
of['CO_CURSO'] = of.co_curso.astype(int).astype(str)
nomes = of[['CO_CURSO', 'sigla', 'ies', 'mun', 'uf']].rename(columns={'mun': 'municipio'})
cursos = cursos.merge(nomes, on='CO_CURSO', how='left')
cursos.to_csv(f'{OUT}/painel_cursos.csv', index=False)

estud = pd.concat(estud, ignore_index=True)
# z da nota do estudante em relação à distribuição nacional de estudantes da área no ano
estud['z_est'] = estud.groupby('ano').NT_GER.transform(lambda s: (s - s.mean()) / s.std(ddof=1))
estud['pct_nacional'] = estud.groupby('ano').NT_GER.rank(pct=True) * 100
estud.to_csv(f'{OUT}/estudantes_notas.csv', index=False)

# ---------- perfil discente agregado por curso-ano (questionário) ----------
def share(s, cats, valid=None):
    s = s.str.strip()
    s = s[s.isin(valid)] if valid is not None else s[s.str.match(r'^[A-Z]$')]
    return s.isin(cats).mean() if len(s) else np.nan

perfil = []
for ano in ANOS:
    q = {}
    get = lambda item: ler(ano, int(item) + 6).assign(CO_CURSO=lambda d: d.CO_CURSO.str.strip())
    if ano < 2025:
        spec = {
            'branca': ('02', ['A'], list('ABCDE')),
            'mae_superior': ('05', ['E', 'F'], list('ABCDEF')),
            'pai_superior': ('04', ['E', 'F'], list('ABCDEF')),
            'renda_ate3sm': ('08', ['A', 'B'], list('ABCDEFG')),
            'renda_mais10sm': ('08', ['F', 'G'], list('ABCDEFG')),
            'nao_trabalha': ('10', ['A'], list('ABCDE')),
            'trabalha_40h': ('10', ['E'], list('ABCDE')),
            'acao_afirmativa': ('15', list('BCDEF'), list('ABCDEF')),
            'estudo_8h_mais': ('23', ['D', 'E'], list('ABCDE')),
            'em_publica': ('17', ['A'], list('ABCDEF')),
        }
    else:
        spec = {
            'branca': ('03', ['A'], list('ABCDE')),
            'mae_superior': ('06', ['E', 'F', 'G'], list('ABCDEFG')),
            'pai_superior': ('07', ['E', 'F', 'G'], list('ABCDEFG')),
            'renda_ate3sm': ('09', ['A', 'B'], list('ABCDEFG')),
            'renda_mais10sm': ('09', ['F', 'G'], list('ABCDEFG')),
            'nao_trabalha': ('10', ['A'], list('ABCDE')),
            'trabalha_40h': ('10', ['D'], list('ABCDE')),
            'acao_afirmativa': ('11', list('BCDEF'), list('ABCDEF')),
            'estudo_8h_mais': ('17', ['D', 'E'], list('ABCDE')),
        }
    cache = {}
    res = None
    for nome, (item, cats, valid) in spec.items():
        if item not in cache:
            cache[item] = get(item)
        df = cache[item]
        col = f'QE_I{item}'
        s = df.groupby('CO_CURSO')[col].apply(lambda x: share(x, cats, valid)).rename(nome)
        res = s.to_frame() if res is None else res.join(s, how='outer')
    nat = {k: share(cache[i][f'QE_I{i}'], c, v) for k, (i, c, v) in spec.items()}
    res = res.reset_index(); res['ano'] = ano
    perfil.append(res)
    pd.Series(nat, name=ano).to_frame().T.to_csv(f'{OUT}/perfil_nacional_{ano}.csv')
perfil = pd.concat(perfil, ignore_index=True)
perfil.to_csv(f'{OUT}/perfil_cursos.csv', index=False)
print('ok', cursos.shape, estud.shape, perfil.shape)
