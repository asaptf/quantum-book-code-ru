"""Глава 1. Монетка против кубита.

Подбросить честную монетку два раза подряд — получится случайный результат.
«Подбросить» кубит, начавший в |0⟩, два раза подряд (вентиль H дважды) —
в идеальной схеме получится 0. Всегда. (Если измерить его между двумя H,
снова будет 50/50 — см. главу 3.)
Разница в том, что у кубита вместо вероятностей амплитуды, а амплитуды
умеют гасить друг друга.
"""
import random

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

SHOTS = 1000

# --- Классическая монетка: два броска подряд ----------------------------
random.seed(42)
coin = {"0": 0, "1": 0}
for _ in range(SHOTS):
    side = random.choice("01")    # первый бросок
    side = random.choice("01")    # второй бросок: результат первого забыт
    coin[side] += 1
print("монетка, два броска:", coin)

# --- Кубит: один «бросок» ----------------------------------------------
one = QuantumCircuit(1)
one.h(0)
one.measure_all()

# --- Кубит: два «броска» подряд ----------------------------------------
two = QuantumCircuit(1)
two.h(0)
two.h(0)
two.measure_all()

sim = AerSimulator(seed_simulator=42)
print("кубит, один H:     ", sim.run(one, shots=SHOTS).result().get_counts())
print("кубит, два H:      ", sim.run(two, shots=SHOTS).result().get_counts())
