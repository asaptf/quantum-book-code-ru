"""Глава 11. Алгоритм Шора.

1. Классический скелет: разложение на множители сводится к поиску периода.
2. Квантовая часть для N = 15, a = 7: оценка фазы находит период.
   Схема умножения на 7 по модулю 15 собрана вручную для этого случая — это
   то самое «читерство» маленьких демонстраций, о котором говорится в тексте.
3. Классическое завершение: цепные дроби и НОД.
"""
from fractions import Fraction
from math import gcd

from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate
from qiskit_aer import AerSimulator


# --- 1. Классический скелет ----------------------------------------------
def order_classically(a: int, n: int) -> int:
    """Наименьшее r > 0, такое что a^r ≡ 1 (mod n). Перебор — экспоненциально долго."""
    assert gcd(a, n) == 1, "общий делитель a и n уже найден, период не нужен"
    r, x = 1, a % n
    while x != 1:
        x = x * a % n
        r += 1
    return r


def factor_from_order(a: int, r: int, n: int):
    if r % 2:
        return None                     # нечётный период — берём другое a
    y = pow(a, r // 2, n)
    if y in (1, n - 1):
        return None                     # a^(r/2) ≡ ±1 — тоже неудача
    p = gcd(y - 1, n)                   # теперь делитель гарантированно нетривиальный
    return p, n // p


for n, a in [(15, 7), (21, 2), (1007, 3)]:
    r = order_classically(a, n)
    print(f"N = {n:<5} a = {a}: период {r:<3} → множители {factor_from_order(a, r, n)}")


# --- 2. Квантовая часть: N = 15, a = 7 -----------------------------------
N, A = 15, 7
T = 8                                   # считающих кубитов


def mult_7_mod_15() -> QuantumCircuit:
    """Умножение на 7 по модулю 15 на 4 кубитах (верно для чисел 1..14)."""
    u = QuantumCircuit(4, name="×7 mod 15")
    u.swap(0, 1)
    u.swap(1, 2)
    u.swap(2, 3)
    u.x(range(4))
    return u


qc = QuantumCircuit(T + 4, T)
qc.x(T)                                 # рабочий регистр = 1
qc.h(range(T))
step = mult_7_mod_15().to_gate()
for j in range(T):
    power = QuantumCircuit(4, name=f"×7^{2 ** j}")
    for _ in range(2 ** j % 4 or 4):    # 7^4 ≡ 1, поэтому степени повторяются
        power.append(step, range(4))
    qc.append(power.to_gate().control(), [j] + list(range(T, T + 4)))
qc.append(QFTGate(T).inverse(), range(T))
qc.measure(range(T), range(T))

sim = AerSimulator(seed_simulator=11)
counts = sim.run(transpile(qc, sim), shots=1000).result().get_counts()
print(f"\nоценка фазы, {T} кубитов: {dict(sorted(counts.items()))}")

# --- 3. Классическое завершение ------------------------------------------
print()
for bits, hits in sorted(counts.items()):
    k = int(bits, 2)
    frac = Fraction(k, 2 ** T).limit_denominator(N)
    r = frac.denominator
    ok = pow(A, r, N) == 1
    result = factor_from_order(A, r, N) if ok else None
    print(f"k = {k:>3}: {k}/{2 ** T} ≈ {str(frac):<4} → r = {r}  "
          f"{'7^r ≡ 1, множители ' + str(result) if result else 'не подходит, запускаем ещё раз'}")
