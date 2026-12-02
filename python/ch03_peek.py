"""Глава 3. Подглядывание разрушает интерференцию.

Три схемы с двумя вентилями H (две однокубитные и одна двухкубитная):
  1. без подглядывания            -> всегда 0 (интерференция работает);
  2. измеряем между двумя H       -> 50/50 (интерференция исчезла);
  3. «шпион»: второй кубит тайком
     запоминает значение первого  -> тоже 50/50, хотя шпиона никто не измерял.
"""
from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=7)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


# 1. Честная интерференция: H, H.
clean = QuantumCircuit(1, 1)
clean.h(0)
clean.h(0)
clean.measure(0, 0)

# 2. Подглядываем посередине: H, измерение, H.
peek = QuantumCircuit(1, 2)
peek.h(0)
peek.measure(0, 1)      # промежуточное измерение пишем в отдельный бит
peek.h(0)
peek.measure(0, 0)

# 3. Шпион: второй кубит копирует 0/1 первого, но его никто не читает.
q = QuantumRegister(2, "q")
c = ClassicalRegister(1, "c")
spy = QuantumCircuit(q, c)
spy.h(q[0])
spy.cx(q[0], q[1])      # шпион запоминает, по какому пути пошёл кубит
spy.h(q[0])
spy.measure(q[0], c[0])  # измеряем только первый кубит

print("без подглядывания:", run(clean))
# во второй схеме оставляем только итоговый бит (правый символ строки)
final = {}
for bits, n in run(peek).items():
    final[bits[-1]] = final.get(bits[-1], 0) + n
print("с подглядыванием: ", final)
print("со шпионом:       ", run(spy))
