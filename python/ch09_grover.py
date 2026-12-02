"""Глава 9. Алгоритм Гровера.

1. Гровер на трёх кубитах: найти помеченную строку среди восьми.
2. Сколько итераций нужно: если перестараться, ответ «переваривается».
3. Сколько это даёт на больших N: квадратный корень, и только.
"""
from math import asin, floor, pi, sin, sqrt

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=9)
MARKED = "101"
n = len(MARKED)
assert n == 3, "оракул и диффузор ниже собраны на CCX и рассчитаны ровно на три кубита"


def oracle() -> QuantumCircuit:
    """Ставит минус перед строкой MARKED и больше ничего не трогает."""
    o = QuantumCircuit(n, name="оракул")
    zeros = [i for i, b in enumerate(reversed(MARKED)) if b == "0"]
    if zeros:
        o.x(zeros)                  # превращаем MARKED в 111
    o.h(n - 1)
    o.ccx(0, 1, n - 1)              # CCZ = минус у 111
    o.h(n - 1)
    if zeros:
        o.x(zeros)                  # возвращаем как было
    return o


def diffuser() -> QuantumCircuit:
    """Отражение относительно среднего: 2|s⟩⟨s| − I.

    Эта схема на самом деле даёт I − 2|s⟩⟨s|, то есть то же самое с общим множителем −1.
    Глобальная фаза на вероятности не влияет, поэтому мы её не исправляем.
    """
    d = QuantumCircuit(n, name="диффузор")
    d.h(range(n))
    d.x(range(n))
    d.h(n - 1)
    d.ccx(0, 1, n - 1)
    d.h(n - 1)
    d.x(range(n))
    d.h(range(n))
    return d


def grover(iterations: int) -> QuantumCircuit:
    qc = QuantumCircuit(n)
    qc.h(range(n))
    for _ in range(iterations):
        qc.compose(oracle(), inplace=True)
        qc.compose(diffuser(), inplace=True)
    return qc


# --- 1. Один запуск с оптимальным числом итераций -------------------------
qc = grover(2)
qc.measure_all()
print("Гровер, 2 итерации:", sim.run(qc, shots=1000).result().get_counts())

# --- 2. Вероятность найти ответ в зависимости от числа итераций ----------
print("\nитераций   P(найти 101)")
for k in range(7):
    p = Statevector(grover(k)).probabilities_dict().get(MARKED, 0)
    print(f"{k:>5}      {p:.3f}  {'█' * round(p * 40)}")

# --- 3. Большие N ---------------------------------------------------------
print("\n      N            классика ~N/2      Гровер ~(π/4)√N")
for bits in (10, 20, 40, 64, 128):
    N = 2 ** bits
    k = floor(pi / 4 * sqrt(N))
    print(f"2^{bits:<4}   {N / 2:>18.3g}   {k:>18.3g}")

theta = asin(1 / sqrt(2 ** n))
print(f"\nтеория для N = 8: sin²(5θ) = {sin(5 * theta) ** 2:.3f} при 2 итерациях")
