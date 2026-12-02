// Глава 22. Схема как список операций: её можно выполнить на нашем симуляторе
// или выгрузить в OpenQASM 3 для настоящего процессора IBM.
// Набор операций — родной для процессоров IBM Heron: rz, sx, x, cz и измерение.
// Упрощение: измерения только в конце схемы, и кубит k всегда измеряется в бит k.

import Foundation

public extension Gate {
    /// √X — «половина» вентиля X
    static let sx = Gate("sx", Complex(0.5, 0.5), Complex(0.5, -0.5), Complex(0.5, -0.5), Complex(0.5, 0.5))

    /// Поворот вокруг оси Z: diag(e^{−iθ/2}, e^{iθ/2})
    static func rz(_ theta: Double) -> Gate {
        Gate("rz(\(theta))", .phase(-theta / 2), .zero, .zero, .phase(theta / 2))
    }
}

public enum Op: Sendable {
    case rz(Double, Int)
    case sx(Int)
    case x(Int)
    case cz(Int, Int)
    case measure(qubit: Int, bit: Int)
}

public struct Circuit: Sendable {
    public let qubits: Int
    public private(set) var ops: [Op] = []

    public init(qubits: Int) { self.qubits = qubits }

    private func check(_ qs: Int...) {
        precondition(qs.allSatisfy { (0..<qubits).contains($0) }, "нет такого кубита")
        precondition(measurements.isEmpty, "вентили после измерения не поддерживаются")
    }
    public mutating func rz(_ theta: Double, _ q: Int) { check(q); ops.append(.rz(theta, q)) }
    public mutating func sx(_ q: Int) { check(q); ops.append(.sx(q)) }
    public mutating func x(_ q: Int) { check(q); ops.append(.x(q)) }
    public mutating func cz(_ a: Int, _ b: Int) {
        check(a, b); precondition(a != b, "CZ нужен двум разным кубитам"); ops.append(.cz(a, b))
    }
    public mutating func measure(_ q: Int, _ bit: Int) {
        precondition(q == bit && (0..<qubits).contains(q), "в этой схеме кубит k измеряется в бит k")
        precondition(!measurements.contains { $0.qubit == q }, "кубит \(q) уже измерен")
        ops.append(.measure(qubit: q, bit: bit))
    }

    /// H из родных вентилей: rz(π/2) · sx · rz(π/2) (с точностью до глобальной фазы)
    public mutating func h(_ q: Int) {
        rz(.pi / 2, q); sx(q); rz(.pi / 2, q)
    }

    /// CNOT = H на цели, CZ, H на цели
    public mutating func cx(_ control: Int, _ target: Int) {
        h(target); cz(control, target); h(target)
    }

    public var measurements: [(qubit: Int, bit: Int)] {
        ops.compactMap { if case let .measure(q, b) = $0 { (q, b) } else { nil } }
    }

    /// Выполнить схему на симуляторе. Измерения стоят в конце и бит k = кубит k,
    /// поэтому их можно не выполнять: sample() прочитает все кубиты сам
    public func simulate() -> QuantumState {
        var s = QuantumState(qubits: qubits)
        for op in ops {
            switch op {
            case let .rz(theta, q): s.apply(.rz(theta), to: q)
            case let .sx(q): s.apply(.sx, to: q)
            case let .x(q): s.apply(.x, to: q)
            case let .cz(a, b): s.cz(a, b)
            case .measure: break
            }
        }
        return s
    }

    /// OpenQASM 3 для процессора: логический кубит k ложится на физический layout[k]
    public func qasm(layout: [Int]) -> String {
        precondition(layout.count == qubits && Set(layout).count == qubits, "плохое размещение")
        let bits = (measurements.map(\.bit).max() ?? -1) + 1
        var lines = ["OPENQASM 3.0;", "include \"stdgates.inc\";", "bit[\(bits)] c;"]
        for op in ops {
            switch op {
            case let .rz(theta, q): lines.append("rz(\(theta)) $\(layout[q]);")
            case let .sx(q): lines.append("sx $\(layout[q]);")
            case let .x(q): lines.append("x $\(layout[q]);")
            case let .cz(a, b): lines.append("cz $\(layout[a]), $\(layout[b]);")
            case let .measure(q, b): lines.append("c[\(b)] = measure $\(layout[q]);")
            }
        }
        return lines.joined(separator: "\n")
    }
}
