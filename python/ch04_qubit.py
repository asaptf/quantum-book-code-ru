"""Глава 4. Кубит изнутри: амплитуды, вероятности и шоты.

Симулятор умеет то, чего не умеет настоящий квантовый компьютер:
показать амплитуды напрямую. Пользуемся этим, пока можно.
"""
from math import degrees, pi, sin

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator


def show(name: str, qc: QuantumCircuit) -> None:
    sv = Statevector.from_instruction(qc)
    a0, a1 = sv.data           # в наших примерах амплитуды вещественные,
                               # поэтому печатаем только .real
    p0, p1 = sv.probabilities()
    print(f"{name:10} амплитуды: {a0.real:+.3f}, {a1.real:+.3f}   "
          f"вероятности: {p0:.3f}, {p1:.3f}")


zero = QuantumCircuit(1)                 # |0⟩ — так кубит начинает

plus = QuantumCircuit(1)
plus.h(0)                                # H|0⟩ — «плюс»

minus = QuantumCircuit(1)
minus.x(0)
minus.h(0)                               # H|1⟩ — «минус»

THETA = 2 * pi / 3                       # 120° — «нечестная монетка»; попробуйте другие углы
EXPECTED = sin(THETA / 2) ** 2           # теоретическая вероятность единицы
tilted = QuantumCircuit(1)
tilted.ry(THETA, 0)

for name, qc in [("|0⟩", zero), ("H|0⟩", plus), ("H|1⟩", minus), (f"Ry({degrees(THETA):.0f}°)", tilted)]:
    show(name, qc)

# --- Сколько шотов нужно, чтобы узнать вероятность? ---------------------
print()
measured = tilted.copy()
measured.measure_all()
sim = AerSimulator(seed_simulator=1)
for shots in [10, 100, 1_000, 10_000, 100_000]:
    counts = sim.run(measured, shots=shots).result().get_counts()
    estimate = counts.get("1", 0) / shots
    print(f"шотов: {shots:>7}   оценка P(1) = {estimate:.4f}   ошибка = {abs(estimate - EXPECTED):.4f}")
