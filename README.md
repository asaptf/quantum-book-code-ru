<p align="center"><img src="images/cover.png" width="280" alt="Обложка книги «Не быстрее, а иначе»"></p>

<h1 align="center">Не быстрее, а иначе</h1>

<p align="center"><b>Код к книге</b> Андрея Сапунова</p>

<p align="center">
<a href="LICENSE"><img src="https://img.shields.io/badge/лицензия-MIT-0A7860" alt="Лицензия MIT"></a>
<img src="https://img.shields.io/badge/python-3.11%2B-3F39B5" alt="Python 3.11+">
<img src="https://img.shields.io/badge/qiskit-2.6-3F39B5" alt="Qiskit 2.6">
<img src="https://img.shields.io/badge/swift-6.0%2B-C9A23A" alt="Swift 6.0+">
</p>

<p align="center"><b>Русский</b> · <a href="https://github.com/asaptf/quantum-book-code-en">English</a> · <a href="https://github.com/asaptf/quantum-book-code-es">Español</a></p>

<p align="center"><b>Книга:</b> <a href="https://play.google.com/store/books/details?id=DDI3EgAAQBAJ">по-русски в Google Play Книгах</a> · <a href="https://www.amazon.com/dp/B0HTKGCNWL">по-английски на Amazon</a></p>

<p align="center"><b>Симулятор в браузере:</b> <a href="https://asaptf.github.io/quantum-visual-sim/?lang=ru">квантовые схемы, амплитуды и интерференция</a> · <a href="https://github.com/asaptf/quantum-visual-sim">исходный код</a></p>

Примеры из книги «Не быстрее, а иначе. Как на самом деле работает квантовый компьютер и
когда он вам (не) нужен». Книга для программистов, которые хотят разобраться сами: как
устроена машина, которая хранит вектор комплексных чисел и умножает его на матрицы, почему
она не «перебирает все варианты сразу» и для каких задач действительно незаменима. Без
физфака и без мистики: код на Python и Qiskit запускается на ноутбуке, а потом на настоящем
квантовом процессоре IBM. В конце — свой квантовый симулятор на Swift, написанный с нуля.

> Квантовый компьютер — не более быстрый компьютер, а другой. Он выигрывает только там, где
> у задачи есть структура, позволяющая путям к неправильным ответам погасить друг друга.
> Таких задач мало, и книга честно показывает, какие именно.

Каждый пример проверен запуском: на симуляторе, а главы 16 и 22 ещё и на настоящем
процессоре IBM. Комментарии и вывод программ на русском. Подробная установка описана в
Приложении C книги.

Если Python ставить пока не хочется, примеры глав 1 и 5–10 можно пройти по шагам в
[симуляторе в браузере](https://asaptf.github.io/quantum-visual-sim/?lang=ru): каждая амплитуда там нарисована стрелкой, и видно,
как пути гасят друг друга. Его код тоже открыт: [quantum-visual-sim](https://github.com/asaptf/quantum-visual-sim).

## Быстрый старт: Python

Нужен Python 3.11 или новее.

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

## Быстрый старт: Swift

Главы 21 и 22: квантовый симулятор с нуля и клиент REST API IBM Quantum. Нужен Swift 6.0
или новее, внешних зависимостей нет.

```bash
cd swift/QSim
swift run -c release Demo            # симулятор из Главы 21
swift run -c release IBM --dry-run   # клиент IBM из Главы 22, без отправки задачи
```

Клиенту IBM нужны переменные окружения `IQP_API_TOKEN` и `IQP_INSTANCE_CRN`. Ключ держите
в окружении, не в коде: по нему тратят ваши минуты на процессоре.

## Карта глав

<p align="center"><img src="images/openers.png" alt="Иллюстрации к главам книги"></p>

| Глава | Файл |
|---|---|
| Введение | [`python/ch00_hello_bell.py`](python/ch00_hello_bell.py) |
| 1. Не быстрее, а иначе | [`python/ch01_coin_vs_qubit.py`](python/ch01_coin_vs_qubit.py) |
| 3. Квантовая физика без боли | [`python/ch03_peek.py`](python/ch03_peek.py) |
| 4. Бит, вероятностный бит, кубит | [`python/ch04_qubit.py`](python/ch04_qubit.py) |
| 5. Вентили как повороты | [`python/ch05_gates.py`](python/ch05_gates.py) |
| 6. Много кубитов и запутанность | [`python/ch06_entanglement.py`](python/ch06_entanglement.py) |
| 7. Главный трюк: интерференция | [`python/ch07_interference.py`](python/ch07_interference.py) |
| 8. Первые алгоритмы и оракулы | [`python/ch08_first_algorithms.py`](python/ch08_first_algorithms.py) |
| 9. Гровер: поиск иголки | [`python/ch09_grover.py`](python/ch09_grover.py) |
| 10. Квантовое преобразование Фурье | [`python/ch10_qft.py`](python/ch10_qft.py) |
| 11. Алгоритм Шора и судьба RSA | [`python/ch11_shor.py`](python/ch11_shor.py) |
| 12. Симуляция природы | [`python/ch12_vqe.py`](python/ch12_vqe.py) |
| 13. Оптимизация: QAOA и квантовый отжиг | [`python/ch13_qaoa.py`](python/ch13_qaoa.py) |
| 14. Из чего делают кубиты | [`python/ch14_backend.py`](python/ch14_backend.py) |
| 15. Шум, декогеренция и исправление ошибок | [`python/ch15_repetition.py`](python/ch15_repetition.py) |
| 16. Запускаем на настоящем квантовом компьютере | [`python/ch16_real_hardware.py`](python/ch16_real_hardware.py) |
| 17. AI на квантовых компьютерах | [`python/ch17_qml.py`](python/ch17_qml.py) |
| 19. Карта применимости | [`python/ch19_crossover.py`](python/ch19_crossover.py) |
| 21. Пишем квантовый симулятор на Swift | [`swift/QSim/Sources/QSim/QSim.swift`](swift/QSim/Sources/QSim/QSim.swift), [`Sources/Demo`](swift/QSim/Sources/Demo) |
| 22. Swift и настоящее железо | [`swift/QSim/Sources/QSim/Circuit.swift`](swift/QSim/Sources/QSim/Circuit.swift), [`Sources/IBM`](swift/QSim/Sources/IBM), [`python/data/ch22_swift_ibm.json`](python/data/ch22_swift_ibm.json) |

## Лицензия

Код распространяется по лицензии [MIT](LICENSE): берите в свои проекты, меняйте и
распространяйте, сохранив строку с авторскими правами. Лицензия относится только к коду;
текст книги и иллюстрации под неё не подпадают.
