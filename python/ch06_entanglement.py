"""Глава 6. Запутанность.

1. Пара Белла: кубиты всегда совпадают.
2. Порядок битов в Qiskit: кубит 0 — справа.
3. Запутанность — не телепатия: Боб не видит, что сделала Алиса.
4. Игра CHSH: квантовая команда выигрывает чаще, чем позволяет любая классическая.
"""
from math import pi

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=11)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


def bell() -> QuantumCircuit:
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    return qc


# --- 1. Пара Белла --------------------------------------------------------
qc = bell()
qc.measure_all()
print("пара Белла:", run(qc))

# --- 2. Порядок битов ----------------------------------------------------
order = QuantumCircuit(2)
order.x(0)                       # единица только на кубите 0
order.measure_all()
print("X на кубите 0:", run(order))

# --- 3. Без сигнала ------------------------------------------------------
# Алиса (кубит 0) измеряет либо как есть, либо «в другом базисе» (H перед
# измерением). Боб (кубит 1) всегда измеряет как есть и смотрит только на свой бит.
for alice_basis in ["Z", "X"]:
    qc = bell()
    if alice_basis == "X":
        qc.h(0)
    qc.measure_all()
    bob = {"0": 0, "1": 0}
    for bits, n in run(qc, shots=20_000).items():
        bob[bits[0]] += n            # бит Боба — левый символ (кубит 1)
    print(f"Алиса меряет в базисе {alice_basis}: Боб видит {bob}")

# --- 4. Игра CHSH --------------------------------------------------------
# Судья даёт Алисе бит x, Бобу бит y. Не общаясь, они отвечают битами a и b.
# Победа, если a XOR b == x AND y.
ALICE = {0: 0.0, 1: pi / 4}          # угол «поляризатора» Алисы для x = 0, 1
BOB = {0: pi / 8, 1: -pi / 8}        # угол Боба для y = 0, 1
SHOTS = 5_000

wins = total = 0
for x in (0, 1):
    for y in (0, 1):
        qc = bell()
        qc.ry(-2 * ALICE[x], 0)       # повернуть, чтобы измерить под нужным углом
        qc.ry(-2 * BOB[y], 1)
        qc.measure_all()
        for bits, n in run(qc, shots=SHOTS).items():
            b, a = int(bits[0]), int(bits[1])
            if (a ^ b) == (x & y):
                wins += n
        total += SHOTS
print(f"\nCHSH, квантовая стратегия:   {wins / total:.3f}")

# Лучшая классическая стратегия: оба всегда отвечают 0. Проигрыш только при x = y = 1.
classical = sum(1 for x in (0, 1) for y in (0, 1) if (0 ^ 0) == (x & y)) / 4
print(f"CHSH, лучшая классическая:   {classical:.3f}")
