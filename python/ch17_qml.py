"""Глава 17. Крошечный квантовый классификатор и честное сравнение.

Задача: точки на плоскости, класс 1 — внутри круга, класс 0 — в кольце вокруг.
Сравниваем три модели:
  1. логистическая регрессия на (x, y) — линейная граница, круг ей не по силам;
  2. та же регрессия на (x, y, x², y²) — одна строчка «инженерии признаков»;
  3. вариационный квантовый классификатор на двух кубитах с повторной загрузкой данных.
"""
from math import pi

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from qiskit.primitives import StatevectorEstimator
from qiskit.quantum_info import SparsePauliOp
from scipy.optimize import minimize

rng = np.random.default_rng(17)


def make_data(n):
    """Половина точек в круге r < 0.5, половина в кольце 0.7 < r < 1."""
    inner, outer = n // 2, n - n // 2
    r = np.concatenate([rng.uniform(0, 0.5, inner), rng.uniform(0.7, 1.0, outer)])
    phi = rng.uniform(0, 2 * pi, n)
    X = np.column_stack([r * np.cos(phi), r * np.sin(phi)])
    y = np.concatenate([np.ones(inner), np.zeros(outer)])
    return X, y


X_train, y_train = make_data(80)
X_test, y_test = make_data(200)


# --- 1–2. Логистическая регрессия: двадцать строк numpy ------------------
def train_logistic(F, y, steps=3000, lr=0.5):
    F = np.column_stack([F, np.ones(len(F))])         # + свободный член
    w = np.zeros(F.shape[1])
    for _ in range(steps):
        p = 1 / (1 + np.exp(-F @ w))
        w -= lr * F.T @ (p - y) / len(y)              # градиентный спуск
    return w


def predict_logistic(w, F):
    F = np.column_stack([F, np.ones(len(F))])
    return (F @ w > 0).astype(float)


def squares(X):
    return np.column_stack([X, X ** 2])


w_lin = train_logistic(X_train, y_train)
w_sq = train_logistic(squares(X_train), y_train)
acc_lin = np.mean(predict_logistic(w_lin, X_test) == y_test)
acc_sq = np.mean(predict_logistic(w_sq, squares(X_test)) == y_test)


# --- 3. Квантовый классификатор ------------------------------------------
LAYERS = 3
x = ParameterVector("x", 2)                           # входные данные
theta = ParameterVector("θ", 4 * LAYERS)              # обучаемые веса

qc = QuantumCircuit(2)
for layer in range(LAYERS):
    qc.ry(pi * x[0], 0)                               # загружаем данные...
    qc.ry(pi * x[1], 1)
    t = theta[4 * layer: 4 * layer + 4]
    qc.ry(t[0], 0)                                    # ...и крутим обучаемыми углами
    qc.ry(t[1], 1)
    qc.cz(0, 1)
    qc.rx(t[2], 0)
    qc.rx(t[3], 1)
# Порядок параметров в схеме: сначала x, потом θ (Qiskit сортирует по имени).
# Последний rx на кубите 1 стоит после последнего CZ и на ⟨Z₀⟩ не влияет:
# формально углов 12, работают 11.
EFFECTIVE = len(theta) - 1
order = list(qc.parameters)

estimator = StatevectorEstimator()
Z0 = SparsePauliOp("IZ")                              # ⟨Z⟩ на кубите 0
calls = 0          # сколько раз оценили схему (по точке на оценку)
batches = 0        # сколько раз вызвали Estimator


def scores(weights, X):
    """⟨Z₀⟩ для каждой точки: +1 — уверенно класс 1, −1 — уверенно класс 0."""
    global calls, batches
    calls += len(X)
    batches += 1
    values = {p: None for p in order}
    rows = []
    for point in X:
        for i, p in enumerate(theta):
            values[p] = weights[i]
        values[x[0]], values[x[1]] = point
        rows.append([values[p] for p in order])
    return estimator.run([(qc, Z0, np.array(rows))]).result()[0].data.evs


def loss(weights):
    s = scores(weights, X_train)
    return np.mean((s - (2 * y_train - 1)) ** 2)      # метка 1 → +1, метка 0 → −1


best = min((minimize(loss, rng.uniform(0, 2 * pi, len(theta)), method="COBYLA",
                     options={"maxiter": 400}) for _ in range(3)), key=lambda r: r.fun)
train_calls, train_batches = calls, batches
acc_q = np.mean((scores(best.x, X_test) > 0) == y_test)

print(f"обучение: {len(X_train)} точек, проверка: {len(X_test)} точек")
print(f"логистическая регрессия на (x, y):          точность {acc_lin:.0%}, параметров {len(w_lin)}")
print(f"логистическая регрессия на (x, y, x², y²):  точность {acc_sq:.0%}, параметров {len(w_sq)}")
print(f"квантовый классификатор, 2 кубита, {LAYERS} слоя: точность {acc_q:.0%}, "
      f"параметров {len(theta)} (влияют на ответ {EFFECTIVE})")
print(f"оценок схемы за обучение: {format(train_calls, ',').replace(',', ' ')} ({format(train_batches, ',').replace(',', ' ')} вызовов Estimator, "
      f"точно, без шотов);\n  на железе при ~1000 шотов на оценку это было бы {format(train_calls * 1000, ',').replace(',', ' ')} шотов")
