#!/usr/bin/env python3
"""
Mega-Sena: análise estatística com dados reais da Caixa.

Uso:
    python megasena_analise.py            # baixa/atualiza dados e analisa
    python megasena_analise.py --demo     # dados sintéticos (teste offline)

AVISO: sorteios são independentes e aleatórios. Este script NÃO prevê
resultados; ele mede se existe qualquer padrão explorável (spoiler: não).
"""
import json, math, os, random, sys, time, urllib.request
from collections import Counter
from math import comb

API = "https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena"
CACHE = "megasena_cache.json"
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


def get(url, tentativas=4):
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except Exception:
            time.sleep(1.5 * (i + 1))
    return None


ESPELHOS = [
    "https://loteriascaixa-api.herokuapp.com/api/megasena",
    "https://loterias-gutotech.herokuapp.com/api/megasena",
]


def dezenas_de(d):
    """Aceita o formato da Caixa (listaDezenas) e o dos espelhos (dezenas)."""
    lista = d.get("listaDezenas") or d.get("dezenas")
    return sorted(int(x) for x in lista)


def numero_de(d):
    return d.get("numero") or d.get("concurso")


def buscar(sufixo=""):
    """Tenta a API da Caixa e, se ela recusar, os espelhos."""
    for base in [API] + ESPELHOS:
        d = get(base + sufixo, tentativas=2)
        if d and (d.get("listaDezenas") or d.get("dezenas") or numero_de(d)):
            return d
    return None


def carregar_dados():
    cache = {}
    if os.path.exists(CACHE):
        cache = {int(k): v for k, v in json.load(open(CACHE)).items()}
    ultimo = buscar()
    if not ultimo:
        print("AVISO: nenhuma fonte respondeu; mantendo o cache atual.")
        return [cache[k] for k in sorted(cache)]
    total = int(numero_de(ultimo))
    faltam = [n for n in range(1, total + 1) if n not in cache]
    print(f"Último concurso: {total} | a baixar: {len(faltam)}")
    falhas = 0
    for n in faltam:
        d = buscar(f"/{n}")
        if d:
            cache[n] = dezenas_de(d)
        else:
            falhas += 1
            if falhas >= 15:
                print("Muitas falhas seguidas; parando e salvando o que foi baixado.")
                break
        if n % 100 == 0:
            json.dump(cache, open(CACHE, "w"))
    json.dump(cache, open(CACHE, "w"))
    return [cache[k] for k in sorted(cache)]


def dados_demo(n=2900):
    rng = random.Random(7)
    return [sorted(rng.sample(range(1, 61), 6)) for _ in range(n)]


def chi2_pvalor(x, k):
    """Aproximação de Wilson-Hilferty para P(chi2_k >= x)."""
    z = ((x / k) ** (1 / 3) - (1 - 2 / (9 * k))) / math.sqrt(2 / (9 * k))
    return 0.5 * math.erfc(z / math.sqrt(2))


def frequencias(sorteios):
    c = Counter(n for s in sorteios for n in s)
    return {n: c.get(n, 0) for n in range(1, 61)}


def atrasos(sorteios):
    atual = {}
    for n in range(1, 61):
        a = 0
        for s in reversed(sorteios):
            if n in s:
                break
            a += 1
        atual[n] = a
    return atual


def teste_uniformidade(sorteios):
    f = frequencias(sorteios)
    esperado = len(sorteios) * 6 / 60
    chi2 = sum((v - esperado) ** 2 / esperado for v in f.values())
    return chi2, chi2_pvalor(chi2, 59)


def backtest(sorteios, janela=100, testes=1000, seed=1):
    """Compara métodos de 'previsão' com um palpite aleatório."""
    rng = random.Random(seed)
    inicio = max(janela, len(sorteios) - testes)
    res = {"mais_frequentes": 0, "mais_atrasados": 0, "aleatorio": 0}
    cont = 0
    for i in range(inicio, len(sorteios)):
        hist, alvo = sorteios[i - janela:i], set(sorteios[i])
        f = frequencias(hist)
        a = atrasos(sorteios[:i])
        top_f = sorted(f, key=f.get, reverse=True)[:6]
        top_a = sorted(a, key=a.get, reverse=True)[:6]
        res["mais_frequentes"] += len(alvo & set(top_f))
        res["mais_atrasados"] += len(alvo & set(top_a))
        res["aleatorio"] += len(alvo & set(rng.sample(range(1, 61), 6)))
        cont += 1
    return {k: v / cont for k, v in res.items()}, cont


def gerar_jogo(sorteios, seed=None):
    """Jogo aleatório que evita padrões populares (datas, sequências),
    o que NÃO muda a chance de ganhar, mas reduz a chance de dividir o prêmio."""
    rng = random.Random(seed)
    while True:
        j = sorted(rng.sample(range(1, 61), 6))
        if sum(1 for n in j if n <= 31) > 3:
            continue
        if any(j[i + 1] - j[i] == 1 for i in range(5)):
            continue
        return j


def main():
    sorteios = dados_demo() if "--demo" in sys.argv else carregar_dados()
    if not sorteios:
        print("Sem dados.")
        return
    print(f"\nConcursos analisados: {len(sorteios)}")

    chi2, p = teste_uniformidade(sorteios)
    print(f"\n[1] Teste qui-quadrado de uniformidade: chi2={chi2:.1f}, p≈{p:.3f}")
    print("    p > 0.05 => não há evidência de números 'viciados'.")

    f, a = frequencias(sorteios), atrasos(sorteios)
    print("\n[2] Mais frequentes:", sorted(f, key=f.get, reverse=True)[:6])
    print("    Mais atrasados: ", sorted(a, key=a.get, reverse=True)[:6])
    print("    (informativo: o sorteio não 'lembra' do passado)")

    res, n = backtest(sorteios)
    print(f"\n[3] Backtest em {n} concursos (acertos médios por jogo de 6):")
    for k, v in res.items():
        print(f"    {k:16s} {v:.3f}")
    print("    Esperado por acaso: 0.600. Diferenças são ruído.")

    print("\n[4] Probabilidades reais (jogo simples de 6 dezenas):")
    print(f"    Sena : 1 em {comb(60, 6):,}".replace(",", "."))
    print(f"    Quina: 1 em {comb(60, 6) // (comb(6, 5) * comb(54, 1)):,}".replace(",", "."))
    print(f"    Quadra: 1 em {comb(60, 6) // (comb(6, 4) * comb(54, 2)):,}".replace(",", "."))

    print("\n[5] Jogo sugerido (aleatório, evita padrões populares):",
          gerar_jogo(sorteios))
    print("    Isso não aumenta a chance de ganhar, só de não dividir o prêmio.\n")


if __name__ == "__main__":
    main()
