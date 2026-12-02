// Глава 21. Квантовый симулятор на Swift: вектор состояния, вентили, измерение.
// Порядок кубитов как в Qiskit: кубит 0 — младший бит индекса (правый символ строки).

import Foundation

// MARK: - Комплексные числа

public struct Complex: Equatable, CustomStringConvertible, Sendable {
    public var re: Double
    public var im: Double

    public init(_ re: Double, _ im: Double = 0) {
        self.re = re
        self.im = im
    }

    public static let zero = Complex(0)
    public static let one = Complex(1)
    public static let i = Complex(0, 1)

    /// e^{iφ}
    public static func phase(_ phi: Double) -> Complex { Complex(cos(phi), sin(phi)) }

    public static func + (a: Complex, b: Complex) -> Complex { Complex(a.re + b.re, a.im + b.im) }
    public static func - (a: Complex, b: Complex) -> Complex { Complex(a.re - b.re, a.im - b.im) }
    public static func * (a: Complex, b: Complex) -> Complex {
        Complex(a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re)
    }
    public static func * (s: Double, a: Complex) -> Complex { Complex(s * a.re, s * a.im) }
    public static prefix func - (a: Complex) -> Complex { Complex(-a.re, -a.im) }

    /// |z|² — вероятность, если z — амплитуда
    public var norm2: Double { re * re + im * im }

    public var description: String {
        let r = (re * 1000).rounded() / 1000, m = (im * 1000).rounded() / 1000
        if m == 0 { return "\(r)" }
        return m > 0 ? "\(r)+\(m)i" : "\(r)\(m)i"
    }
}

// MARK: - Вентили

/// Однокубитный вентиль — матрица 2×2: [[a, b], [c, d]]
public struct Gate: Sendable {
    public let a, b, c, d: Complex
    public let name: String

    public init(_ name: String, _ a: Complex, _ b: Complex, _ c: Complex, _ d: Complex) {
        // Вентиль обязан быть унитарным (G†G = I): столбцы единичной длины и ортогональны
        let dot = Complex(a.re, -a.im) * b + Complex(c.re, -c.im) * d
        precondition(abs(a.norm2 + c.norm2 - 1) < 1e-9 && abs(b.norm2 + d.norm2 - 1) < 1e-9
                     && dot.norm2 < 1e-18, "матрица вентиля \(name) не унитарна")
        self.name = name
        (self.a, self.b, self.c, self.d) = (a, b, c, d)
    }

    static let s2 = 1 / 2.0.squareRoot()
    public static let x = Gate("x", .zero, .one, .one, .zero)
    public static let y = Gate("y", .zero, -Complex.i, .i, .zero)
    public static let z = Gate("z", .one, .zero, .zero, -Complex.one)
    public static let h = Gate("h", Complex(s2), Complex(s2), Complex(s2), Complex(-s2))
    public static let s = Gate("s", .one, .zero, .zero, .i)
    public static let t = Gate("t", .one, .zero, .zero, .phase(.pi / 4))

    public static func ry(_ theta: Double) -> Gate {
        let c = cos(theta / 2), s = sin(theta / 2)
        return Gate("ry(\(theta))", Complex(c), Complex(-s), Complex(s), Complex(c))
    }

    public static func p(_ phi: Double) -> Gate {
        Gate("p(\(phi))", .one, .zero, .zero, .phase(phi))
    }
}

// MARK: - Генератор случайных чисел с зерном (чтобы вывод был воспроизводимым)

public struct SplitMix64: RandomNumberGenerator, Sendable {
    private var state: UInt64
    public init(seed: UInt64) { state = seed }
    public mutating func next() -> UInt64 {
        state &+= 0x9E37_79B9_7F4A_7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
        z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
        return z ^ (z >> 31)
    }
}

// MARK: - Квантовое состояние

public struct QuantumState: Sendable {
    public let qubits: Int
    public private(set) var amplitudes: [Complex]

    /// n кубитов в состоянии |00…0⟩
    public init(qubits: Int) {
        precondition(qubits > 0 && qubits <= 30, "больше 30 кубитов не влезет в память")
        self.qubits = qubits
        amplitudes = Array(repeating: .zero, count: 1 << qubits)
        amplitudes[0] = .one
    }

    /// Применить однокубитный вентиль к кубиту `target`.
    /// Перебираем пары индексов, отличающихся только битом target, и умножаем пару на матрицу.
    public mutating func apply(_ g: Gate, to target: Int) {
        precondition((0..<qubits).contains(target), "нет кубита \(target)")
        let bit = 1 << target
        for i in 0..<amplitudes.count where i & bit == 0 {
            let (a0, a1) = (amplitudes[i], amplitudes[i | bit])
            amplitudes[i] = g.a * a0 + g.b * a1
            amplitudes[i | bit] = g.c * a0 + g.d * a1
        }
    }

    /// Управляемый вентиль: применить g к target только там, где все controls равны 1.
    public mutating func apply(_ g: Gate, to target: Int, controls: [Int]) {
        precondition(([target] + controls).allSatisfy { (0..<qubits).contains($0) }, "нет такого кубита")
        precondition(!controls.contains(target), "кубит не может управлять сам собой")
        let bit = 1 << target
        let mask = controls.reduce(0) { $0 | (1 << $1) }
        for i in 0..<amplitudes.count where i & bit == 0 && i & mask == mask {
            let (a0, a1) = (amplitudes[i], amplitudes[i | bit])
            amplitudes[i] = g.a * a0 + g.b * a1
            amplitudes[i | bit] = g.c * a0 + g.d * a1
        }
    }

    // Удобные короткие имена, как в Qiskit
    public mutating func h(_ q: Int) { apply(.h, to: q) }
    public mutating func x(_ q: Int) { apply(.x, to: q) }
    public mutating func z(_ q: Int) { apply(.z, to: q) }
    public mutating func cx(_ control: Int, _ target: Int) { apply(.x, to: target, controls: [control]) }
    public mutating func cz(_ control: Int, _ target: Int) { apply(.z, to: target, controls: [control]) }
    public mutating func ccz(_ c1: Int, _ c2: Int, _ target: Int) { apply(.z, to: target, controls: [c1, c2]) }

    /// Вероятности всех 2ⁿ исходов: |амплитуда|²
    public var probabilities: [Double] { amplitudes.map(\.norm2) }

    /// Строка битов для индекса: кубит 0 справа, как в Qiskit
    public func bitstring(_ index: Int) -> String {
        let s = String(index, radix: 2)
        return String(repeating: "0", count: qubits - s.count) + s
    }

    /// Запустить схему `shots` раз и посчитать исходы. Состояние не разрушается:
    /// симулятор может «подсматривать», настоящий компьютер — нет.
    public func sample(shots: Int, using rng: inout some RandomNumberGenerator) -> [String: Int] {
        precondition(shots >= 0)
        let probs = probabilities
        var counts: [String: Int] = [:]
        for _ in 0..<shots {
            var r = Double.random(in: 0..<1, using: &rng)
            var outcome = probs.count - 1      // остаток от округления — последнему исходу
            for (i, p) in probs.enumerated() {
                if r < p { outcome = i; break }
                r -= p
            }
            counts[bitstring(outcome), default: 0] += 1
        }
        return counts
    }

    /// Измерить один кубит: выбрать 0 или 1 по вероятностям и схлопнуть состояние.
    public mutating func measure(_ q: Int, using rng: inout some RandomNumberGenerator) -> Int {
        let bit = 1 << q
        precondition((0..<qubits).contains(q), "нет кубита \(q)")
        var p1 = 0.0
        for i in amplitudes.indices where i & bit != 0 { p1 += amplitudes[i].norm2 }
        let result = Double.random(in: 0..<1, using: &rng) < p1 ? 1 : 0
        let scale = 1 / (result == 1 ? p1 : 1 - p1).squareRoot()
        for i in amplitudes.indices {
            amplitudes[i] = ((i & bit != 0) == (result == 1)) ? scale * amplitudes[i] : .zero
        }
        return result
    }
}
