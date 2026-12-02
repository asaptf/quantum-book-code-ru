"""Глава 13. Оптимизация: QAOA для задачи MaxCut.

Граф из 6 вершин. Нужно разбить вершины на две группы так, чтобы как можно больше рёбер
соединяли разные группы. Сравниваем QAOA с перебором и со случайным разрезом.
"""
from itertools import product
from math import pi

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from scipy.optimize import minimize

EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (0, 3), (1, 4), (2, 5), (0, 2)]
N = 6
STARTS = 20                             # случайных стартов оптимизатора


def cut(bits: str) -> int:
    """Сколько рёбер разрезано. bits[-1 - v] — группа вершины v (порядок Qiskit)."""
    return sum(bits[-1 - u] != bits[-1 - v] for u, v in EDGES)


# --- Перебор: 64 варианта ------------------------------------------------
all_cuts = {"".join(b): cut("".join(b)) for b in product("01", repeat=N)}
best = max(all_cuts.values())
print(f"рёбер: {len(EDGES)}, лучший разрез (перебор): {best}, "
      f"оптимальных раскрасок: {sum(v == best for v in all_cuts.values())}")
print(f"случайный разрез в среднем: {np.mean(list(all_cuts.values())):.2f}")


# --- QAOA ----------------------------------------------------------------
def qaoa(params) -> QuantumCircuit:
    p = len(params) // 2
    gammas, betas = params[:p], params[p:]
    qc = QuantumCircuit(N)
    qc.h(range(N))
    for g, b in zip(gammas, betas):
        for u, v in EDGES:              # «стоимость»: фаза зависит от того, разрезано ли ребро
            qc.rzz(-g, u, v)
        qc.rx(2 * b, range(N))          # «перемешивание»
    return qc


def expected_cut(params) -> float:
    probs = Statevector(qaoa(params)).probabilities_dict()
    return sum(p * cut(bits) for bits, p in probs.items())


for p in (1, 2, 3):
    rng = np.random.default_rng(13)
    tries = [minimize(lambda x: -expected_cut(x), rng.uniform(0, pi, 2 * p), method="COBYLA")
             for _ in range(STARTS)]
    res = min(tries, key=lambda r: r.fun)
    probs = Statevector(qaoa(res.x)).probabilities_dict()
    p_best = sum(pr for bits, pr in probs.items() if cut(bits) == best)
    print(f"QAOA p={p}: средний разрез {-res.fun:.2f} из {best} "
          f"(отношение {-res.fun / best:.3f}), P(лучший) = {p_best:.3f}")


# --- Простейшая классическая эвристика: локальный поиск --------------------
def local_search(rng) -> tuple[int, int]:
    bits = list(rng.choice(["0", "1"], N))
    evals = 0
    improved = True
    while improved:
        improved = False
        for v in range(N):
            cand = bits.copy()
            cand[-1 - v] = "1" if cand[-1 - v] == "0" else "0"
            evals += 1
            if cut("".join(cand)) > cut("".join(bits)):
                bits, improved = cand, True
    return cut("".join(bits)), evals


rng = np.random.default_rng(13)
runs = [local_search(rng) for _ in range(20)]
print(f"\nлокальный поиск, 20 случайных стартов: лучший {max(r[0] for r in runs)}, "
      f"нашёл оптимум в {sum(r[0] == best for r in runs)} из 20, "
      f"в среднем {np.mean([r[1] for r in runs]):.0f} проверенных перекрасок")
