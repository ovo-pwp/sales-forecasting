# -*- coding: utf-8 -*-
"""
线性回归预测模块
=================
基于历史月销量数据构建线性回归模型，评估精度并预测未来销量。

用法:
    from forecast import build_forecast_model
    result = build_forecast_model(monthly_df, target_col="order_count")
"""

import numpy as np
from sklearn.linear_model import LinearRegression


def build_forecast_model(history_df, target_col="order_count"):
    """
    基于历史月销量构建线性回归预测模型。

    Parameters
    ----------
    history_df : DataFrame
        包含 'period'（月份序号）和目标列的历史数据。
    target_col : str
        预测目标列名，默认为 'order_count'。

    Returns
    -------
    dict
        {"model": 训练好的模型, "mae": MAE, "rmse": RMSE, "mape": MAPE(%)}
    """
    X = history_df[["period"]].values
    y = history_df[target_col].values

    model = LinearRegression()
    model.fit(X, y)

    predictions = model.predict(X)
    residuals = y - predictions

    mae = float(np.mean(np.abs(residuals)))
    rmse = float(np.sqrt(np.mean(residuals ** 2)))
    mape = float(np.mean(np.abs(residuals / (y + 1e-9))) * 100)

    return {
        "model": model,
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": round(mape, 2),
    }


def predict_future(model, last_period, n_months=3):
    """
    基于训练好的模型预测未来 N 个月的销量。

    Parameters
    ----------
    model : LinearRegression
        训练好的模型。
    last_period : int
        最后一个历史月份的序号。
    n_months : int
        预测未来几个月，默认 3。

    Returns
    -------
    list[int]
        未来各月预测销量。
    """
    future_X = np.array([[last_period + i + 1] for i in range(n_months)])
    predictions = model.predict(future_X)
    return [max(0, int(round(p))) for p in predictions]


def evaluate_split(model, X_train, y_train, X_test, y_test):
    """
    评估训练集和测试集的性能指标。

    Returns
    -------
    dict
        {"train_mae", "test_mae", "train_rmse", "test_rmse", "train_mape", "test_mape"}
    """
    train_pred = model.predict(X_train)
    test_pred = model.predict(X_test)

    train_mae = float(np.mean(np.abs(y_train - train_pred)))
    test_mae = float(np.mean(np.abs(y_test - test_pred)))
    train_rmse = float(np.sqrt(np.mean((y_train - train_pred) ** 2)))
    test_rmse = float(np.sqrt(np.mean((y_test - test_pred) ** 2)))
    train_mape = float(np.mean(np.abs((y_train - train_pred) / (y_train + 1e-9))) * 100)
    test_mape = float(np.mean(np.abs((y_test - test_pred) / (y_test + 1e-9))) * 100)

    return {
        "train_mae": round(train_mae, 2),
        "test_mae": round(test_mae, 2),
        "train_rmse": round(train_rmse, 2),
        "test_rmse": round(test_rmse, 2),
        "train_mape": round(train_mape, 2),
        "test_mape": round(test_mape, 2),
    }
