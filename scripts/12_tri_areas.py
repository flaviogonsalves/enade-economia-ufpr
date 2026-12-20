"""TRI logística de 2 parâmetros e desempenho por área ajustado pela proficiência.

Para cada edição (2015, 2018, 2022, 2025), itens objetivos do componente específico válidos:
- calibração nacional por máxima verossimilhança marginal (EM), theta ~ N(0,1), 41 pontos de Gauss-Hermite;
  P(acerto) = logística(a*theta + d); itens ausentes (anulados ou não aplicados no caderno) são ignorados;
- proficiência de cada estudante = média posterior (EAP);
- resíduo por área: para cada estudante, a posterior é recalculada SEM os itens da área; a partir dela
  prevê-se a probabilidade de acerto nos itens da área que o estudante recebeu; resíduo = acerto observado
  menos previsto (p.p.). Valor positivo = melhor na área do que o desempenho nas demais áreas indicaria.
Comparação: média dos resíduos da UFPR menos a dos estudantes das demais federais (e dos cursos de
referência), IC 95% por bootstrap de estudantes da UFPR. Áreas: blocos e econometria (classificação deste estudo
para 2015-2022; Mapa da Prova para 2025). Associação descritiva; não identifica efeito do curso.
"""
import numpy as np, pandas as pd
R = 'resultados'
UFPR = ['12571', '49468']
BLOCO = {'OC01': 'Quantitativos', 'OC02': 'Quantitativos', 'OC03': 'Quantitativos',
         'OC04': 'Teoria econômica', 'OC05': 'Teoria econômica', 'OC06': 'Teoria econômica', 'OC13': 'Teoria econômica', 'OC15': 'Teoria econômica',
         'OC08': 'História e pensamento', 'OC09': 'História e pensamento', 'OC11': 'História e pensamento', 'OC12': 'História e pensamento',
         'OC07': 'Economia aplicada e brasileira', 'OC10': 'Economia aplicada e brasileira', 'OC14': 'Economia aplicada e brasileira', 'OC16': 'Economia aplicada e brasileira'}
nodes, weights = np.polynomial.hermite_e.hermegauss(41)
weights = weights / weights.sum()
c = pd.read_csv(f'{R}/painel_cursos.csv', dtype={'CO_CURSO': str})
cls = pd.read_csv(f'{R}/classificacao_itens_historico.csv')

def dados(ano):
    a = pd.read_csv(f'dados/{ano}/eco{ano}_arq3.csv', dtype=str, keep_default_na=False)
    a['CO_CURSO'] = a.CO_CURSO.str.strip()
    if ano < 2025:
        a = a[a.TP_PR_OB_CE.str.strip() == '555']; col = 'DS_VT_ACE_OCE'
    else:
        a = a[a.TP_PRES.str.strip() == '555']; col = 'DS_VT_ACE_OBJ'
    v = a[col].str.strip(); L = v.str.len().mode()[0]; a = a[v.str.len() == L]
    M = np.array([list(s) for s in a[col].str.strip()])
    X = np.where(M == '1', 1.0, np.where(M == '0', 0.0, np.nan))
    if ano < 2025:
        meta = cls[cls.ano == ano].sort_values('questao').reset_index(drop=True)
        oc = meta.oc1.values
    else:
        X = X[:, 25:]
        it = pd.read_csv(f'{R}/itens_2025.csv'); it = it[it.componente == 'CE']
        fg = [o for o in range(1, 76) if o <= 15 or 46 <= o <= 50 or 61 <= o <= 65]
        ce = [o for o in range(1, 76) if o not in fg]
        oc = it.set_index('ordem_item').loc[ce, 'oc1'].values
    keep = ~np.all(np.isnan(X), axis=0)
    return a.reset_index(drop=True), X[:, keep], oc[keep]

def loglik_nodes(X, a_, d_):
    # log P(respostas | theta_q) para cada estudante e nó, ignorando ausentes
    P = 1 / (1 + np.exp(-(np.outer(nodes, a_) + d_)))  # Q x J
    obs = ~np.isnan(X); Xz = np.nan_to_num(X)
    return Xz @ np.log(P).T + ((1 - Xz) * obs) @ np.log(1 - P).T  # N x Q

def calibrar(X, iters=150):
    J = X.shape[1]; a_ = np.ones(J); p0 = np.nanmean(X, axis=0); d_ = np.log(p0 / (1 - p0))
    obs = ~np.isnan(X); Xz = np.nan_to_num(X)
    for _ in range(iters):
        LL = loglik_nodes(X, a_, d_) + np.log(weights)
        LL -= LL.max(axis=1, keepdims=True); W = np.exp(LL); W /= W.sum(axis=1, keepdims=True)  # N x Q
        nq = W.T @ obs            # Q x J  esperança de expostos por nó
        rq = W.T @ Xz             # Q x J  esperança de acertos por nó
        for j in range(J):        # Newton para (a_j, d_j)
            for _ in range(3):
                p = 1 / (1 + np.exp(-(a_[j] * nodes + d_[j])))
                g = rq[:, j] - nq[:, j] * p; w = nq[:, j] * p * (1 - p)
                G = np.array([(g * nodes).sum(), g.sum()])
                H = np.array([[(w * nodes ** 2).sum(), (w * nodes).sum()], [(w * nodes).sum(), w.sum()]]) + 1e-6 * np.eye(2)
                step = np.linalg.solve(H, G); a_[j] += step[0]; d_[j] += step[1]
        a_ = np.clip(a_, 0.05, 4)
    return a_, d_

def posterior(X, a_, d_):
    LL = loglik_nodes(X, a_, d_) + np.log(weights)
    LL -= LL.max(axis=1, keepdims=True); W = np.exp(LL); return W / W.sum(axis=1, keepdims=True)

rows, prof, itp = [], [], []
rng = np.random.default_rng(7)
for ano in [2015, 2018, 2022, 2025]:
    a, X, oc = dados(ano)
    a_, d_ = calibrar(X)
    itp.append(pd.DataFrame({'ano': ano, 'item': range(len(oc)), 'oc1': oc, 'a': a_, 'dificuldade': -d_ / a_}))
    W = posterior(X, a_, d_); eap = W @ nodes
    fed = set(c[(c.ano == ano) & c.federal].CO_CURSO) - set(UFPR)
    ref = set(c[(c.ano == ano) & c.rotulo.notna()].CO_CURSO) - set(UFPR)
    g = {'UFPR': a.CO_CURSO.isin(UFPR).values, 'Demais federais': a.CO_CURSO.isin(fed).values, 'Referência': a.CO_CURSO.isin(ref).values}
    for k, m in g.items():
        prof.append({'ano': ano, 'grupo': k, 'n': int(m.sum()), 'eap_media': eap[m].mean()})
    # confiabilidade marginal aproximada
    var_post = W @ nodes ** 2 - eap ** 2
    prof.append({'ano': ano, 'grupo': 'confiabilidade marginal', 'n': len(a), 'eap_media': 1 - var_post.mean()})
    areas = {b: np.array([BLOCO[o] == b for o in oc]) for b in set(BLOCO.values())}
    areas['Econometria'] = oc == 'OC03'
    for area, mask in areas.items():
        if mask.sum() == 0: continue
        Xo = X.copy(); Xo[:, mask] = np.nan
        Wo = posterior(Xo, a_, d_)
        P = 1 / (1 + np.exp(-(np.outer(nodes, a_[mask]) + d_[mask])))  # Q x Ja
        pred = Wo @ P                                                    # N x Ja
        obs = X[:, mask]
        res = np.nanmean(obs - np.where(np.isnan(obs), np.nan, pred), axis=1) * 100
        ok = ~np.isnan(res)
        u = res[g['UFPR'] & ok]; f = res[g['Demais federais'] & ok]; r = res[g['Referência'] & ok]
        bt = [rng.choice(u, len(u)).mean() - f.mean() for _ in range(2000)]
        rows.append({'ano': ano, 'area': area, 'n_itens': int(mask.sum()), 'n_ufpr': len(u),
                     'residuo_ufpr': u.mean(), 'residuo_federais': f.mean(), 'residuo_ref': r.mean(),
                     'dif_federais_pp': u.mean() - f.mean(), 'ic95_inf': np.percentile(bt, 2.5), 'ic95_sup': np.percentile(bt, 97.5),
                     'dif_ref_pp': u.mean() - r.mean()})
    print(ano, 'calibrado', X.shape)
pr = pd.DataFrame(prof); ar = pd.DataFrame(rows)
pr.to_csv(f'{R}/tri_proficiencia.csv', index=False); ar.to_csv(f'{R}/tri_areas.csv', index=False)
pd.concat(itp).to_csv(f'{R}/tri_parametros_itens.csv', index=False)
pd.set_option('display.width', 250)
print(pr.pivot_table(index='grupo', columns='ano', values='eap_media').round(3))
print(ar.round(2).to_string(index=False))
