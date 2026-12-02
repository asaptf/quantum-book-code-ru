"""Глава 7. Интерференция.

1. Интерферометр на одном кубите: H, фаза, H. Вероятность нуля = cos²(φ/2).
2. Проверка бомбы Элицура–Вайдмана: узнать, что бомба рабочая, не взорвав её.
3. Пять кубитов, 32 пути: правильно расставленные фазы оставляют один ответ.
4. Те же 32 пути со случайными фазами: шум.
5. Утечка «какой путь»: интерференция пропадает, даже если никто ничего не измерял.
"""
import cmath
import random
from math import cos, pi

from qiskit import QuantumCircuit
from qiskit.circuit.library import DiagonalGate
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=7)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


# --- 1. Интерферометр на кубите ------------------------------------------
print("фаза φ   P(0) на симуляторе   теория cos²(φ/2)")
for k in range(5):
    phi = k * pi / 4
    qc = QuantumCircuit(1)
    qc.h(0)               # разделили «луч» на два пути
    qc.p(phi, 0)          # задержали один из путей на фазу φ
    qc.h(0)               # свели пути обратно
    qc.measure_all()
    p0 = run(qc, shots=4000).get("0", 0) / 4000
    print(f"{45 * k:>4}°   {p0:.3f}                {cos(phi / 2) ** 2:.3f}")

# --- 2. Бомба Элицура–Вайдмана -------------------------------------------
# Путь 1 перекрыт бомбой: если фотон пошёл туда, бомба «измеряет» его и взрывается.
# Бит c0 — сработала ли бомба, бит c1 — какой детектор щёлкнул на выходе.
def bomb_test(live: bool) -> dict:
    qc = QuantumCircuit(1, 2)
    qc.h(0)
    if live:
        qc.measure(0, 0)  # рабочая бомба = измерение посреди схемы
    qc.h(0)
    qc.measure(0, 1)
    return run(qc, shots=4000)

print("\nбомба-пустышка:", bomb_test(live=False))
print("рабочая бомба: ", bomb_test(live=True))

# --- 3. Пять кубитов, правильные фазы ------------------------------------
SECRET = "10110"
n = len(SECRET)
qc = QuantumCircuit(n)
qc.h(range(n))                         # 32 пути одинаковой амплитуды
for i, bit in enumerate(reversed(SECRET)):
    if bit == "1":
        qc.z(i)                        # минус у тех путей, где этот кубит равен 1
qc.h(range(n))                         # свели пути
qc.measure_all()
print("\nправильные фазы:", run(qc))

# --- 4. Те же 32 пути со случайными фазами -------------------------------
random.seed(2026)
phases = [random.uniform(0, 2 * pi) for _ in range(2 ** n)]
qc = QuantumCircuit(n)
qc.h(range(n))
qc.append(DiagonalGate([cmath.exp(1j * t) for t in phases]), range(n))
qc.h(range(n))
qc.measure_all()
counts = run(qc)
top = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
print(f"случайные фазы: {len(counts)} разных ответов, самые частые {top}")

# --- 5. Утечка информации о пути -----------------------------------------
# Кубит 1 — «окружение». Если фотон идёт по пути 1, окружение чуть поворачивается
# на угол θ. Окружение мы НЕ измеряем.
print("\nутечка θ   P(0)    теория (1 + cos(θ/2)) / 2")
for k in (0, 1, 2, 4):
    theta = k * pi / 4
    qc = QuantumCircuit(2, 1)
    qc.h(0)
    qc.cry(theta, 0, 1)                # путь 1 оставляет след в окружении
    qc.h(0)
    qc.measure(0, 0)
    p0 = run(qc, shots=4000).get("0", 0) / 4000
    print(f"{45 * k:>6}°   {p0:.3f}   {(1 + cos(theta / 2)) / 2:.3f}")
