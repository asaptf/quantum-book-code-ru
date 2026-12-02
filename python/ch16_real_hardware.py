"""Глава 16. Запускаем на настоящем квантовом компьютере IBM.

Три схемы: пара Белла, GHZ на пяти кубитах в обычном базисе и GHZ с проверкой чётности
в базисе X. Одна задача (job) на настоящем процессоре, плюс те же схемы на идеальном
симуляторе и на симуляторе с шумовой моделью процессора.

Без флагов скрипт ничего не отправляет: результаты железа он берёт из
data/ch16_hardware.json (если файла нет, колонка «железо» пропускается).
Новая задача на процессоре отправляется только явно:

    python ch16_real_hardware.py --hardware

Для отправки нужен сохранённый аккаунт IBM Quantum (см. Приложение C).
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from qiskit import QuantumCircuit
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeMarrakesh

N = 5
SHOTS = 4000
DATA = Path(__file__).parent / "data" / "ch16_hardware.json"


def bell() -> QuantumCircuit:
    qc = QuantumCircuit(2, name="bell")
    qc.h(0)
    qc.cx(0, 1)
    qc.measure_all()
    return qc


def ghz(n: int = N, x_basis: bool = False) -> QuantumCircuit:
    qc = QuantumCircuit(n, name="ghz_x" if x_basis else "ghz_z")
    qc.h(0)
    for i in range(n - 1):
        qc.cx(i, i + 1)
    if x_basis:
        qc.h(range(n))              # меряем в базисе X: у идеального GHZ чётность всегда чётная
    qc.measure_all()
    return qc


CIRCUITS = [bell(), ghz(), ghz(x_basis=True)]
ZEROS, ONES = "0" * N, "1" * N


def run_on_hardware() -> dict:
    from qiskit_ibm_runtime import QiskitRuntimeService, Sampler

    service = QiskitRuntimeService()
    backend = service.least_busy(operational=True, simulator=False)   # сначала машина,
    pm = generate_preset_pass_manager(optimization_level=3, backend=backend)  # потом компиляция под неё
    isa = pm.run(CIRCUITS)
    job = Sampler(mode=backend).run(isa, shots=SHOTS)
    print(f"задача {job.job_id()} отправлена на {backend.name}, ждём очередь...")
    result = job.result()
    usage = job.metrics()["usage"]["qpu_charge_time_seconds"]
    return {
        "backend": backend.name,
        "job_id": job.job_id(),
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "quantum_seconds": usage,
        "circuits": [qc.name for qc in CIRCUITS],
        "shots": SHOTS,
        "layouts": [c.layout.final_index_layout() for c in isa],
        "counts": [r.data.meas.get_counts() for r in result],
    }


def load_hardware() -> dict | None:
    if "--hardware" in sys.argv:
        hw = run_on_hardware()
        DATA.parent.mkdir(exist_ok=True)
        DATA.write_text(json.dumps(hw, indent=1, ensure_ascii=False))
        return hw
    if not DATA.exists():
        print("data/ch16_hardware.json нет: показываю только симуляторы "
              "(для запуска на железе: --hardware)\n")
        return None
    hw = json.loads(DATA.read_text())
    # Поменяли N (упражнение в конце главы): старый опыт с железом не подходит
    if any(len(next(iter(c))) != qc.num_qubits for c, qc in zip(hw["counts"], CIRCUITS)):
        print("data/ch16_hardware.json снят для другого N: показываю только симуляторы\n")
        return None
    # Сохранённый опыт должен соответствовать текущим схемам, иначе сравнение бессмысленно
    assert len(hw["counts"]) == len(CIRCUITS), "в файле другой набор схем"
    assert all(sum(c.values()) == SHOTS for c in hw["counts"]), "в файле другое число шотов"
    return hw


def share(counts, keys):
    return sum(counts.get(k, 0) for k in keys) / sum(counts.values())


def parity(counts):
    """⟨X⊗n⟩ = P(чётное число единиц) − P(нечётное)."""
    total = sum(counts.values())
    return sum((-1) ** k.count("1") * v for k, v in counts.items()) / total


def main() -> None:
    hw = load_hardware()

    # --- Что делает транспилятор (локально, под шумовую копию Marrakesh) ---
    fake = FakeMarrakesh()
    pm = generate_preset_pass_manager(optimization_level=3, backend=fake, seed_transpiler=16)
    for qc in CIRCUITS[:2]:
        isa = pm.run(qc)
        ops = dict(isa.count_ops())
        ops.pop("barrier", None)
        print(f"{qc.name}: до транспиляции {dict(qc.remove_final_measurements(inplace=False).count_ops())}, "
              f"после {ops}, глубина {isa.depth()}")

    # --- Три источника: идеал, шумовая модель, железо ----------------------
    ideal = AerSimulator(seed_simulator=16)
    noisy = AerSimulator.from_backend(fake, seed_simulator=16)
    names = ["идеал", "модель"] + (["железо"] if hw else [])

    if hw:
        print(f"\nжелезо: {hw['backend']}, {hw['date']}, {SHOTS} шотов на схему, "
              f"квантового времени {hw['quantum_seconds']} с")
    print(f"\n{'':28}" + "".join(f"{n:>9}" for n in names))
    rows = []
    for i, qc in enumerate(CIRCUITS):
        sources = [sim.run(pm.run(qc), shots=SHOTS).result().get_counts() for sim in (ideal, noisy)]
        if hw:
            sources.append(hw["counts"][i])
        rows.append(sources)
        if qc.name == "bell":
            vals = [share(c, ["00", "11"]) for c in sources]
            label = "Белл: доля 00 и 11"
        elif qc.name == "ghz_z":
            vals = [share(c, [ZEROS, ONES]) for c in sources]
            label = f"GHZ-{N}: доля {ZEROS} и {ONES}"
        else:
            vals = [parity(c) for c in sources]
            label = f"GHZ-{N} в базисе X: ⟨X⊗{N}⟩"
        print(f"{label:28}" + "".join(f"{v:9.3f}" for v in vals))

    # Две проверки GHZ: в базисе Z доля «все нули или все единицы», в базисе X доля чётных строк.
    # Если бы обе схемы готовили одно и то же состояние, точность F была бы зажата между
    # P_Z + P_X − 1 и min(P_Z, P_X). Это границы, а не измеренное значение.
    print()
    for j, name in enumerate(names):
        pz = share(rows[1][j], [ZEROS, ONES])
        px = (1 + parity(rows[2][j])) / 2
        print(f"GHZ-{N} ({name}): P_Z = {pz:.4f}, P_X = {px:.4f}, "
              f"точность между {pz + px - 1:.3f} и {min(pz, px):.3f}")

    if not hw:
        return
    counts = hw["counts"][1]
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:6]
    print(f"\nGHZ-{N} на железе, самые частые строки:", top)
    dist = {}
    for k, v in counts.items():
        if k not in (ZEROS, ONES):
            d = min(k.count("1"), k.count("0"))      # расстояние до ближайшей правильной строки
            dist[d] = dist.get(d, 0) + v
    wrong = sum(dist.values())
    print(f"ошибочных шотов {wrong}: " +
          ", ".join(f"{v} ({v / wrong:.1%}) на расстоянии {d}" for d, v in sorted(dist.items())))
    print("физические кубиты на железе: Z-схема", hw["layouts"][1], ", X-схема", hw["layouts"][2])


if __name__ == "__main__":
    main()
