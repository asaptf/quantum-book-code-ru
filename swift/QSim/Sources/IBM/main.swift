// Глава 22. Отправляем пару Белла на процессор IBM через REST API — без Python и без Qiskit.
//
// Нужны две переменные окружения:
//   IQP_API_TOKEN     — API-ключ IBM Cloud
//   IQP_INSTANCE_CRN  — CRN вашего экземпляра IBM Quantum
// Запуск: swift run -c release IBM [--dry-run | --job ID]
//   --dry-run  авторизуется, выбирает пару, симулирует схему и печатает QASM, но не отправляет
//   --job ID   ничего не отправляет, а забирает результат уже выполненной задачи

import Foundation
import QSim

// Аргументы разбираем до любых запросов к сети
let args = CommandLine.arguments
let dryRun = args.contains("--dry-run")
var existingJob: String?
if let i = args.firstIndex(of: "--job") {
    guard i + 1 < args.count, !args[i + 1].hasPrefix("--") else {
        print("после --job нужен идентификатор задачи"); exit(1)
    }
    existingJob = args[i + 1]
}
// Опечатка вроде --dryrun не должна молча отправить задачу на железо
var rest = Array(args.dropFirst())
if let i = rest.firstIndex(of: "--job") { rest.removeSubrange(i...i + 1) }
if let unknown = rest.first(where: { $0 != "--dry-run" }) {
    print("неизвестный аргумент: \(unknown)\nЗапуск: swift run -c release IBM [--dry-run | --job ID]"); exit(1)
}

let env = ProcessInfo.processInfo.environment
guard let apiKey = env["IQP_API_TOKEN"], let crn = env["IQP_INSTANCE_CRN"] else {
    print("Задайте IQP_API_TOKEN и IQP_INSTANCE_CRN (см. Приложение C)")
    exit(1)
}

let base = URL(string: "https://quantum.cloud.ibm.com/api/v1")!   // регион по умолчанию
let apiVersion = "2026-04-15"

// MARK: - HTTP

struct HTTPError: Error, CustomStringConvertible {
    let status: Int, body: String
    var description: String { "HTTP \(status): \(body.prefix(300))" }
}

func send(_ request: URLRequest) async throws -> (Data, Int) {
    let (data, response) = try await URLSession.shared.data(for: request)
    let status = (response as! HTTPURLResponse).statusCode
    guard (200..<300).contains(status) else {
        throw HTTPError(status: status, body: String(decoding: data, as: UTF8.self))
    }
    return (data, status)
}

/// Шаг 1. Обмениваем API-ключ на временный токен (живёт около часа)
func bearerToken(apiKey: String) async throws -> String {
    var r = URLRequest(url: URL(string: "https://iam.cloud.ibm.com/identity/token")!)
    r.httpMethod = "POST"
    r.setValue("application/x-www-form-urlencoded", forHTTPHeaderField: "Content-Type")
    var form = URLComponents()
    form.queryItems = [
        URLQueryItem(name: "grant_type", value: "urn:ibm:params:oauth:grant-type:apikey"),
        URLQueryItem(name: "apikey", value: apiKey),
    ]
    r.httpBody = form.percentEncodedQuery!.data(using: .utf8)
    struct Token: Decodable { let access_token: String }
    return try JSONDecoder().decode(Token.self, from: try await send(r).0).access_token
}

/// Токен живёт около часа: если ждать очередь дольше, его надо обновить
actor TokenStore {
    private let apiKey: String
    private var token = "", issued = Date.distantPast
    init(apiKey: String) { self.apiKey = apiKey }
    func current() async throws -> String {
        if Date().timeIntervalSince(issued) > 50 * 60 {
            token = try await bearerToken(apiKey: apiKey)
            issued = Date()
        }
        return token
    }
}
let tokens = TokenStore(apiKey: apiKey)

/// Запрос к API квантовой платформы со всеми обязательными заголовками
func api(_ path: String, method: String = "GET", json: Any? = nil) async throws -> (Data, Int) {
    var r = URLRequest(url: base.appending(path: path))
    r.httpMethod = method
    r.setValue("Bearer \(try await tokens.current())", forHTTPHeaderField: "Authorization")
    r.setValue(crn, forHTTPHeaderField: "Service-CRN")
    r.setValue(apiVersion, forHTTPHeaderField: "IBM-API-Version")
    r.setValue("application/json", forHTTPHeaderField: "Accept")
    if let json {
        r.setValue("application/json", forHTTPHeaderField: "Content-Type")
        r.httpBody = try JSONSerialization.data(withJSONObject: json)
    }
    return try await send(r)
}

func object(_ data: Data) throws -> [String: Any] {
    try JSONSerialization.jsonObject(with: data) as! [String: Any]
}

/// Шаги 2–4: выбрать процессор и пару, собрать схему, отправить. Возвращает id задачи.
func submitBell() async throws -> String {
    // MARK: - Шаг 2. Выбираем процессор и пару связанных кубитов

    let devices = try object(try await api("backends").0)["devices"] as! [[String: Any]]
    let online = devices.filter { ($0["status"] as? [String: Any])?["name"] as? String == "online" }
    guard let backend = online.min(by: { ($0["queue_length"] as? Int ?? .max) < ($1["queue_length"] as? Int ?? .max) }) else {
        print("сейчас нет ни одного процессора в статусе online"); exit(1)
    }
    let name = backend["name"] as! String
    print("процессор: \(name), задач в очереди: \(backend["queue_length"] ?? "?")")

    // Из свойств процессора берём пару, на которой меньше всего шансов ошибиться:
    // учитываем и сам CZ, и измерение обоих кубитов
    let props = try object(try await api("backends/\(name)/properties").0)

    func value(_ params: [[String: Any]], _ key: String) -> Double? {
        params.first { $0["name"] as? String == key }?["value"] as? Double
    }
    let readout = (props["qubits"] as! [[[String: Any]]]).map { value($0, "readout_error") ?? 1 }

    var best: (pair: [Int], cz: Double, total: Double) = ([], 1, 1)
    for gate in props["gates"] as! [[String: Any]] where gate["gate"] as? String == "cz" {
        let pair = gate["qubits"] as! [Int]
        guard let cz = value(gate["parameters"] as? [[String: Any]] ?? [], "gate_error") else { continue }
        let total = 1 - (1 - cz) * (1 - readout[pair[0]]) * (1 - readout[pair[1]])
        if total < best.total { best = (pair, cz, total) }
    }
    guard best.pair.count == 2 else { print("в калибровке не нашлось ни одной пары CZ"); exit(1) }
    func pct(_ x: Double) -> String { String(format: "%.2f%%", x * 100) }
    print("физические кубиты: \(best.pair), ошибка CZ \(pct(best.cz)),",
          "ошибки измерения \(pct(readout[best.pair[0]])) и \(pct(readout[best.pair[1]]))")

    // MARK: - Шаг 3. Схема: пара Белла из родных вентилей

    var bell = Circuit(qubits: 2)
    bell.h(0)
    bell.cx(0, 1)
    bell.measure(0, 0)
    bell.measure(1, 1)

    var rng = SplitMix64(seed: 22)
    print("наш симулятор:", bell.simulate().sample(shots: 1000, using: &rng).sorted { $0.key < $1.key })

    let qasm = bell.qasm(layout: best.pair)
    print("\n\(qasm)\n")

    if dryRun {
        print("--dry-run: задачу не отправляем")
        exit(0)
    }

    // MARK: - Шаг 4. Отправляем задачу

    let shots = 1000
    let body: [String: Any] = [
        "program_id": "sampler",
        "backend": name,
        "params": ["pubs": [[qasm]], "shots": shots, "version": 2],
    ]
    let id = try object(try await api("jobs", method: "POST", json: body).0)["id"] as! String
    print("задача \(id) отправлена")
    return id
}

// С флагом --job ID берём уже выполненную задачу и ничего не отправляем повторно
let jobID: String
if let existingJob {
    jobID = existingJob
    let info = try object(try await api("jobs/\(jobID)").0)
    print("берём готовую задачу \(jobID) на \(info["backend"] ?? "?")")
} else {
    jobID = try await submitBell()
}

// MARK: - Шаг 5. Ждём

var status = ""
repeat {
    try await Task.sleep(for: .seconds(3))
    status = try object(try await api("jobs/\(jobID)").0)["status"] as? String ?? "?"
    print("  статус: \(status)")
} while ["Queued", "Running"].contains(status)
guard status == "Completed" else { print("задача не выполнилась"); exit(1) }

// MARK: - Шаг 6. Забираем и разбираем результат

/// Распаковать массив булевых значений: base64 → (zlib) → биты (младший бит байта первым)
func unpackBools(_ b64: String, count: Int) throws -> [Bool] {
    guard var packed = Data(base64Encoded: b64) else { throw HTTPError(status: 0, body: "не base64") }
    // Заголовок zlib: первый байт 0x78 и два первых байта вместе делятся на 31
    if packed.count > 6, packed[0] == 0x78, (Int(packed[0]) << 8 | Int(packed[1])) % 31 == 0 {
        packed = packed.subdata(in: 2..<(packed.count - 4))      // убираем заголовок и контрольную сумму,
        packed = try (packed as NSData).decompressed(using: .zlib) as Data   // остаётся чистый deflate
    }
    guard packed.count * 8 >= count else { throw HTTPError(status: 0, body: "мало данных в тензоре") }
    return (0..<count).map { i in packed[i / 8] >> (i % 8) & 1 == 1 }
}

/// Формат программы sampler: каждый шот — число в шестнадцатеричной записи, бит k = c[k]
func countHex(_ reg: [String: Any], bits: Int) -> [String: Int] {
    var counts: [String: Int] = [:]
    for hex in reg["samples"] as? [String] ?? [] {
        let s = String(Int(hex.dropFirst(2), radix: 16) ?? 0, radix: 2)
        counts[String(repeating: "0", count: max(0, bits - s.count)) + s, default: 0] += 1
    }
    return counts
}

/// Формат executor (так отвечают задачи из Python): упакованный массив [шоты × биты]
func countTensor(_ tensor: [String: Any]) throws -> [String: Int] {
    guard let shape = tensor["shape"] as? [Int], shape.count == 2, let data = tensor["data"] as? String
    else { throw HTTPError(status: 0, body: "неожиданная форма тензора") }
    let flat = try unpackBools(data, count: shape[0] * shape[1])
    var counts: [String: Int] = [:]
    for shot in 0..<shape[0] {
        let row = flat[(shot * shape[1])..<((shot + 1) * shape[1])]
        counts[row.reversed().map { $0 ? "1" : "0" }.joined(), default: 0] += 1  // бит 0 справа
    }
    return counts
}

func show(_ counts: [String: Int]) -> String {
    counts.sorted { $0.key < $1.key }.map { "\($0.key): \($0.value)" }.joined(separator: "   ")
}

let results = try object(try await api("jobs/\(jobID)/results").0)
print()
// В задаче может быть несколько схем и регистров с любыми именами: печатаем все
if let pubs = results["results"] as? [[String: Any]] {
    for (i, pub) in pubs.enumerated() {
        for (regName, value) in pub["data"] as? [String: Any] ?? [:] {
            guard let reg = value as? [String: Any] else { continue }
            let bits = reg["num_bits"] as? Int ?? 2
            print("настоящий процессор, схема \(i), регистр \(regName):", show(countHex(reg, bits: bits)))
        }
    }
} else if let items = results["data"] as? [[String: Any]] {
    for (i, item) in items.enumerated() {
        for (regName, value) in item["results"] as? [String: Any] ?? [:] {
            guard let tensor = value as? [String: Any] else { continue }
            print("настоящий процессор, схема \(i), регистр \(regName):", show(try countTensor(tensor)))
        }
    }
} else {
    print("незнакомый формат ответа:", String(describing: results).prefix(300))
}

let metrics = try object(try await api("jobs/\(jobID)/metrics").0)
if let usage = metrics["usage"] as? [String: Any] {
    print("списано процессорного времени: \(usage["qpu_charge_time_seconds"] ?? "?") с")
}
