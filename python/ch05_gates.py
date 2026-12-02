"""Глава 5. Вентили как повороты.

1. Фаза невидима при измерении, но H делает её видимой.
2. H·Z·H — это то же самое, что X.
3. Попытка «скопировать» кубит через CNOT.
4. Во что транспилятор превращает наши вентили на настоящем железе.
"""
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Operator, Statevector
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=5)


def counts(qc: QuantumCircuit) -> dict:
    m = qc.copy()
    m.measure_all()
    return sim.run(m, shots=1000).result().get_counts()


# --- 1. Невидимая фаза ---------------------------------------------------
plus = QuantumCircuit(1)
plus.h(0)                       # |+⟩

minus = QuantumCircuit(1)
minus.h(0)
minus.z(0)                      # Z переворачивает знак у |1⟩: |+⟩ → |−⟩

print("|+⟩ измеряем сразу:      ", counts(plus))
print("|−⟩ измеряем сразу:      ", counts(minus))

plus_x = plus.copy()
plus_x.h(0)                     # смотрим «в другом базисе»
minus_x = minus.copy()
minus_x.h(0)
print("|+⟩ после H:             ", counts(plus_x))
print("|−⟩ после H:             ", counts(minus_x))

# --- 2. H Z H == X -----------------------------------------------------
hzh = QuantumCircuit(1)
hzh.h(0)
hzh.z(0)
hzh.h(0)
x = QuantumCircuit(1)
x.x(0)
print("\nH·Z·H совпадает с X:", Operator(hzh).equiv(Operator(x)))

# --- 3. Попытка клонирования ------------------------------------------
clone = QuantumCircuit(2)
clone.h(0)                      # оригинал: |+⟩ на кубите 0
clone.cx(0, 1)                  # «копируем» на кубит 1

wanted = QuantumCircuit(2)
wanted.h(0)
wanted.h(1)                     # то, что хотели бы получить: |+⟩|+⟩

def amps(qc: QuantumCircuit) -> dict:
    """Ненулевые амплитуды в виде {'00': 0.707, ...} (здесь они вещественные)."""
    return {str(k): float(round(v.real, 3)) for k, v in Statevector.from_instruction(qc).to_dict().items()}


print("\nполучилось:", amps(clone))
print("хотели:    ", amps(wanted))

# --- 4. Что видит железо -----------------------------------------------
native = transpile(hzh, basis_gates=["rz", "sx", "x", "cz"], optimization_level=0)
print("\nH·Z·H на «родных» вентилях IBM:")
print(native.draw())
print("после оптимизации:")
print(transpile(hzh, basis_gates=["rz", "sx", "x", "cz"], optimization_level=3).draw())
