"""Глава 15. Повторительный код на трёх кубитах.

Кодируем один логический кубит в три физических, случайно переворачиваем каждый
с вероятностью p, измеряем синдром на двух вспомогательных кубитах и исправляем.
Потом проверяем, что этот код бессилен против фазовых ошибок.
"""
from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister
from qiskit.circuit.library import IGate
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, pauli_error

SHOTS = 20_000
NOISE = IGate(label="noise")            # «место, где случается беда»


def simulator(p: float, kind: str = "X") -> AerSimulator:
    model = NoiseModel()
    model.add_quantum_error(pauli_error([(kind, p), ("I", 1 - p)]), "noise", [0])
    model.add_quantum_error(pauli_error([(kind, p), ("I", 1 - p)]), "noise", [1])
    model.add_quantum_error(pauli_error([(kind, p), ("I", 1 - p)]), "noise", [2])
    return AerSimulator(noise_model=model, seed_simulator=15)


def bare() -> QuantumCircuit:
    """Один незащищённый кубит: |1⟩, шум, измерение."""
    qc = QuantumCircuit(1, 1)
    qc.x(0)
    qc.append(NOISE, [0])
    qc.measure(0, 0)
    return qc


def protected(plus: bool = False) -> QuantumCircuit:
    data = QuantumRegister(3, "d")
    anc = QuantumRegister(2, "a")
    syndrome = ClassicalRegister(2, "s")
    out = ClassicalRegister(1, "out")
    qc = QuantumCircuit(data, anc, syndrome, out)

    # 1. Кодирование: |1⟩ → |111⟩ (или |+⟩ → (|000⟩ + |111⟩)/√2)
    qc.h(data[0]) if plus else qc.x(data[0])
    qc.cx(data[0], data[1])
    qc.cx(data[0], data[2])

    # 2. Шум: каждый кубит может испортиться независимо
    for q in data:
        qc.append(NOISE, [q])

    # 3. Синдром: чётности d0⊕d1 и d1⊕d2, сами данные не измеряем
    qc.cx(data[0], anc[0])
    qc.cx(data[1], anc[0])
    qc.cx(data[1], anc[1])
    qc.cx(data[2], anc[1])
    qc.measure(anc, syndrome)

    # 4. Исправление по синдрому (s = a1 a0)
    with qc.if_test((syndrome, 0b01)):
        qc.x(data[0])                   # d0 не совпал с d1, а d1 с d2 совпал
    with qc.if_test((syndrome, 0b11)):
        qc.x(data[1])                   # d1 не совпал ни с кем
    with qc.if_test((syndrome, 0b10)):
        qc.x(data[2])

    # 5. Декодирование обратно в один кубит и измерение
    qc.cx(data[0], data[2])
    qc.cx(data[0], data[1])
    if plus:
        qc.h(data[0])                   # |+⟩ → 0, |−⟩ → 1
    qc.measure(data[0], out)
    return qc


def error_rate(qc: QuantumCircuit, sim: AerSimulator, expected: str) -> float:
    counts = sim.run(qc, shots=SHOTS).result().get_counts()
    wrong = sum(n for key, n in counts.items() if key.split()[0] != expected)
    return wrong / SHOTS


print("   p    без защиты   с кодом   теория 3p²−2p³")
for p in (0.01, 0.05, 0.10, 0.20, 0.30, 0.50):
    sim = simulator(p)
    raw = error_rate(bare(), sim, "1")
    enc = error_rate(protected(), sim, "1")
    print(f"{p:5.2f}   {raw:9.4f}   {enc:7.4f}   {3 * p**2 - 2 * p**3:9.4f}")

# Фазовая ошибка: кодируем |+⟩, переворачиваем фазу с вероятностью 10%
sim = simulator(0.10, kind="Z")
print(f"\nфазовые ошибки, p = 0.10: логическая ошибка {error_rate(protected(plus=True), sim, '0'):.4f}"
      f" (теория для нечётного числа фазовых ошибок 3p(1−p)² + p³ = {3 * 0.1 * 0.9**2 + 0.1**3:.4f})")

# Сколько стоит логический кубит в поверхностном коде?
# Грубая модель: ошибка логического кубита за цикл ε(d) ≈ 0.1 / Λ^((d+1)/2),
# где Λ — во сколько раз падает ошибка при d → d+2 (у Willow в 2024 году Λ ≈ 2.1).
TARGET = 1e-12                          # нужно для алгоритмов с триллионами операций
print(f"\nцель: {TARGET:g} ошибки на логический кубит за цикл")
print("   Λ   дистанция d   физических кубитов на логический (2d²−1)")
for lam in (2, 4, 10):
    d = 3
    while 0.1 / lam ** ((d + 1) / 2) > TARGET:
        d += 2
    print(f"{lam:4}   {d:11}   {format(2 * d * d - 1, ',').replace(',', ' ')}")
