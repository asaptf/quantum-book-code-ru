"""Глава 14. Паспорт настоящего процессора.

Читаем характеристики IBM Heron (ibm_marrakesh, 156 кубитов) из снимка калибровки,
который поставляется вместе с qiskit-ibm-runtime. Аккаунт не нужен: это «фейковый»
бэкенд с реальными цифрами на дату снимка.
"""
from statistics import median

from qiskit_ibm_runtime.fake_provider import FakeMarrakesh

backend = FakeMarrakesh()
props = backend.properties()
target = backend.target
qubits = range(backend.num_qubits)

print(f"{backend.name}: {backend.num_qubits} кубитов, снимок от {props.last_update_date:%d.%m.%Y}")
print("базовые операции:", ", ".join(sorted(target.operation_names)))

t1 = median(props.t1(q) for q in qubits) * 1e6
t2 = median(props.t2(q) for q in qubits) * 1e6
print(f"T1 (медиана): {t1:.0f} мкс,  T2 (медиана): {t2:.0f} мкс")


def stats(name):
    inst = target[name].values()
    return median(i.error for i in inst), median(i.duration for i in inst) * 1e9


for name, label in [("sx", "однокубитный √X"), ("cz", "двухкубитный CZ"), ("measure", "измерение")]:
    err, ns = stats(name)
    print(f"{label:>16}: ошибка {err:.2%}, длительность {format(ns, ',.0f').replace(',', ' ')} нс")

# Пары кубитов, между которыми есть CZ: связи только с соседями
pairs = {tuple(sorted(q)) for q in target["cz"]}
print(f"пар с прямой связью: {len(pairs)} из {backend.num_qubits * (backend.num_qubits - 1) // 2} возможных")

# Что ограничивает глубину схемы: время жизни или ошибки?
cz_err, cz_ns = stats("cz")
print(f"CZ, которые успели бы уложиться в T2: ~{format(t2 * 1000 / cz_ns, ',.0f').replace(',', ' ')}")
for n in (10, 100, 300, 1000):
    print(f"  {n:>4} CZ подряд без единой ошибки: {(1 - cz_err) ** n:.1%}")
