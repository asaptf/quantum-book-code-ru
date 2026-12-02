# Не быстрее, а иначе — код к книге

Примеры из книги Андрея Сапунова «Не быстрее, а иначе. Как на самом деле работает
квантовый компьютер и когда он вам (не) нужен». Комментарии и вывод программ на русском.

Каждый пример проверен запуском: на симуляторе, а главы 16 и 22 ещё и на настоящем
процессоре IBM. Подробная установка описана в Приложении C книги.

## Python и Qiskit

Нужен Python 3.10 или новее.

```bash
cd python
python3 -m venv .venv
source .venv/bin/activate          # на Windows: .venv\Scripts\activate
pip install -r requirements.txt
python ch00_hello_bell.py
```

Один скрипт — одна глава: `ch09_grover.py` относится к Главе 9 и так далее. Версии в
`requirements.txt` те, на которых проверен весь код (декабрь 2026).

Все скрипты работают локально и ничего не отправляют в облако. Исключение —
`ch16_real_hardware.py --hardware`: с этим флагом задача уходит на процессор IBM, и нужен
аккаунт IBM Quantum. Без флага скрипт показывает мои результаты из `data/ch16_hardware.json`.

## Swift

Главы 21 и 22: квантовый симулятор с нуля и клиент REST API IBM Quantum. Нужен Swift 6.0
или новее, внешних зависимостей нет.

```bash
cd swift/QSim
swift run -c release Demo            # симулятор из Главы 21
swift run -c release IBM --dry-run   # клиент IBM из Главы 22, без отправки задачи
```

Клиенту IBM нужны переменные окружения `IQP_API_TOKEN` и `IQP_INSTANCE_CRN`. Ключ держите
в окружении, не в коде: по нему тратят ваши минуты на процессоре.

## Что где

| Глава | Файл |
|---|---|
| Введение | `python/ch00_hello_bell.py` |
| 1. Не быстрее, а иначе | `python/ch01_coin_vs_qubit.py` |
| 3. Квантовая физика без боли | `python/ch03_peek.py` |
| 4. Бит, вероятностный бит, кубит | `python/ch04_qubit.py` |
| 5. Вентили как повороты | `python/ch05_gates.py` |
| 6. Много кубитов и запутанность | `python/ch06_entanglement.py` |
| 7. Главный трюк: интерференция | `python/ch07_interference.py` |
| 8. Первые алгоритмы и оракулы | `python/ch08_first_algorithms.py` |
| 9. Гровер: поиск иголки | `python/ch09_grover.py` |
| 10. Квантовое преобразование Фурье | `python/ch10_qft.py` |
| 11. Алгоритм Шора и судьба RSA | `python/ch11_shor.py` |
| 12. Симуляция природы | `python/ch12_vqe.py` |
| 13. Оптимизация: QAOA и квантовый отжиг | `python/ch13_qaoa.py` |
| 14. Из чего делают кубиты | `python/ch14_backend.py` |
| 15. Шум, декогеренция и исправление ошибок | `python/ch15_repetition.py` |
| 16. Запускаем на настоящем квантовом компьютере | `python/ch16_real_hardware.py` |
| 17. AI на квантовых компьютерах | `python/ch17_qml.py` |
| 19. Карта применимости | `python/ch19_crossover.py` |
| 21. Пишем квантовый симулятор на Swift | `swift/QSim/Sources/QSim/QSim.swift`, `Sources/Demo` |
| 22. Swift и настоящее железо | `swift/QSim/Sources/QSim/Circuit.swift`, `Sources/IBM`, `python/data/ch22_swift_ibm.json` |

## Лицензия

Код распространяется по лицензии [MIT](LICENSE): берите в свои проекты, меняйте и
распространяйте, сохранив строку с авторскими правами. Лицензия относится только к коду;
текст книги и иллюстрации под неё не подпадают.
