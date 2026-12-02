"""Первая квантовая программа: пара Белла.

Два кубита запутываются, и при измерении всегда совпадают:
либо оба 0, либо оба 1 — примерно поровну.
"""
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

qc = QuantumCircuit(2)
qc.h(0)          # кубит 0 — в суперпозицию
qc.cx(0, 1)      # запутываем кубит 1 с кубитом 0
qc.measure_all()

print(qc.draw())

counts = AerSimulator().run(qc, shots=1000, seed_simulator=42).result().get_counts()
print(counts)
