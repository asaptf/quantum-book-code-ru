"""Глава 8. Первые алгоритмы и оракулы.

1. Фазовый откат: CNOT меняет не целевой кубит, а фазу управляющего.
2. Дойч: константная или сбалансированная функция одного бита за один вызов.
3. Дойч–Йожа на 4 битах.
4. Бернштейн–Вазирани: секретная строка за один вызов вместо n.
5. Саймон: скрытый период функции.
"""
from itertools import product

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=8)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


# --- 1. Фазовый откат ----------------------------------------------------
qc = QuantumCircuit(2, 1)
qc.h(0)                 # управляющий кубит в |+⟩
qc.x(1)
qc.h(1)                 # целевой кубит в |−⟩
qc.cx(0, 1)             # «переверни цель, если управляющий = 1»
qc.h(0)
qc.measure(0, 0)        # смотрим на УПРАВЛЯЮЩИЙ кубит
print("фазовый откат, управляющий кубит:", run(qc))


# --- 2. Дойч -------------------------------------------------------------
# Оракул U_f: |x⟩|y⟩ → |x⟩|y ⊕ f(x)⟩. Кубит 0 — вход x, кубит 1 — ответ y.
def deutsch_oracle(kind: str) -> QuantumCircuit:
    o = QuantumCircuit(2, name=kind)
    if kind == "f(x) = 1":
        o.x(1)
    elif kind == "f(x) = x":
        o.cx(0, 1)
    elif kind == "f(x) = НЕ x":
        o.cx(0, 1)
        o.x(1)
    return o                                    # "f(x) = 0": ничего не делаем


print()
for kind in ["f(x) = 0", "f(x) = 1", "f(x) = x", "f(x) = НЕ x"]:
    qc = QuantumCircuit(2, 1)
    qc.x(1)
    qc.h([0, 1])
    qc.compose(deutsch_oracle(kind), inplace=True)   # ОДИН вызов функции
    qc.h(0)
    qc.measure(0, 0)
    verdict = "константная" if run(qc) == {"0": 1000} else "сбалансированная"
    print(f"Дойч, {kind:<12} → {verdict}")


# --- 3. Дойч–Йожа --------------------------------------------------------
N = 4


def dj_oracle(kind: str) -> QuantumCircuit:
    o = QuantumCircuit(N + 1)
    if kind == "константная":
        o.x(N)                                  # f(x) = 1 для всех x
    else:
        for i in (0, 2, 3):                     # f(x) = x0 ⊕ x2 ⊕ x3: ровно половина единиц
            o.cx(i, N)
    return o


print()
for kind in ["константная", "сбалансированная"]:
    qc = QuantumCircuit(N + 1, N)
    qc.x(N)
    qc.h(range(N + 1))
    qc.compose(dj_oracle(kind), inplace=True)
    qc.h(range(N))
    qc.measure(range(N), range(N))
    print(f"Дойч–Йожа, {kind}: {run(qc)}")


# --- 4. Бернштейн–Вазирани -----------------------------------------------
SECRET = "101101"
n = len(SECRET)


def bv_oracle(secret: str) -> QuantumCircuit:
    """f(x) = s·x mod 2. Снаружи это чёрный ящик."""
    o = QuantumCircuit(len(secret) + 1, name="оракул")
    for i, bit in enumerate(reversed(secret)):
        if bit == "1":
            o.cx(i, len(secret))
    return o


qc = QuantumCircuit(n + 1, n)
qc.x(n)
qc.h(range(n + 1))
qc.compose(bv_oracle(SECRET), inplace=True)          # один вызов
qc.h(range(n))
qc.measure(range(n), range(n))
print(f"\nБернштейн–Вазирани, один вызов: {run(qc)}")


# --- 5. Саймон -----------------------------------------------------------
# f(x) = f(x ⊕ s) для скрытой строки s. Классически нужно ~2^(n/2) вызовов,
# квантово — около n.
S = "110"
m = len(S)


def simon_oracle(s: str) -> QuantumCircuit:
    """Оракул Саймона для ненулевой строки s."""
    m = len(s)
    o = QuantumCircuit(2 * m, name="оракул")
    for i in range(m):
        o.cx(i, m + i)                          # копируем x во второй регистр
    k = s[::-1].index("1")                      # первый кубит, где в s единица
    for i, bit in enumerate(reversed(s)):
        if bit == "1":
            o.cx(k, m + i)                      # склеиваем x и x ⊕ s
    return o


qc = QuantumCircuit(2 * m, m)
qc.h(range(m))
qc.compose(simon_oracle(S), inplace=True)
qc.h(range(m))
qc.measure(range(m), range(m))
counts = run(qc, shots=20)
ys = sorted(counts)
print(f"\nСаймон, 20 запусков, выпавшие y: {ys}")


def dot(a: str, b: str) -> int:
    return sum(int(p) * int(q) for p, q in zip(a, b)) % 2


candidates = ["".join(bits) for bits in product("01", repeat=m) if "1" in bits]
found = [s for s in candidates if all(dot(s, y) == 0 for y in ys)]
print(f"строки s, для которых y·s = 0 при всех y: {found}")
