// Глава 21. Проверяем симулятор на знакомых схемах.
import Foundation
import QSim

var rng = SplitMix64(seed: 21)

func show(_ title: String, _ counts: [String: Int]) {
    let sorted = counts.sorted { ($0.value, $1.key) > ($1.value, $0.key) }.map { "\($0.key): \($0.value)" }
    print(title, sorted.joined(separator: ", "))
}

// 1. Две H подряд: пути к единице гасят друг друга
var twoH = QuantumState(qubits: 1)
twoH.h(0)
print("после одной H: ", twoH.amplitudes)
twoH.h(0)
print("после двух H:  ", twoH.amplitudes)

// 2. Пара Белла
var bell = QuantumState(qubits: 2)
bell.h(0)
bell.cx(0, 1)
print("\nпара Белла, амплитуды:", bell.amplitudes)
show("пара Белла, 1000 шотов:", bell.sample(shots: 1000, using: &rng))

// 3. Измерение посреди схемы: узнаём один кубит — знаем и второй
var agree = 0
for _ in 0..<1000 {
    var pair = QuantumState(qubits: 2)
    pair.h(0)
    pair.cx(0, 1)
    let a = pair.measure(0, using: &rng)
    let b = pair.measure(1, using: &rng)
    if a == b { agree += 1 }
}
print("кубиты пары совпали в \(agree) случаях из 1000")

// 4. GHZ на пяти кубитах
var ghz = QuantumState(qubits: 5)
ghz.h(0)
for q in 0..<4 { ghz.cx(q, q + 1) }
show("\nGHZ-5:", ghz.sample(shots: 1000, using: &rng))

// 5. Гровер на трёх кубитах: ищем 101
func grover(iterations: Int) -> QuantumState {
    var s = QuantumState(qubits: 3)
    for q in 0..<3 { s.h(q) }
    for _ in 0..<iterations {
        s.x(1); s.ccz(0, 1, 2); s.x(1)                       // оракул: минус перед 101
        for q in 0..<3 { s.h(q); s.x(q) }                    // диффузор:
        s.ccz(0, 1, 2)                                       // отражение
        for q in 0..<3 { s.x(q); s.h(q) }                    // относительно среднего
    }
    return s
}
for k in 0...3 {
    let p = grover(iterations: k).probabilities[0b101]
    print("Гровер, итераций: \(k), P(101) = \(String(format: "%.3f", p))")
}
show("Гровер, 2 итерации, 1000 шотов:", grover(iterations: 2).sample(shots: 1000, using: &rng))

// 6. Сколько тянет ноутбук: слой H на n кубитах
print("")
for n in [10, 16, 20, 24] {
    var big = QuantumState(qubits: n)
    let start = Date()
    for q in 0..<n { big.h(q) }
    let ms = Date().timeIntervalSince(start) * 1000
    let kb = Double(16 << n) / 1024
    let size = kb < 1024 ? "\(Int(kb)) КиБ" : "\(Int(kb / 1024)) МиБ"
    print("n = \(n): \(1 << n) амплитуд, \(size), слой H за \(String(format: "%.1f", ms)) мс")
}
