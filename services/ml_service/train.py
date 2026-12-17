import argparse
from pathlib import Path

import pandas as pd
from catboost import CatBoostRegressor
from sklearn.metrics import mean_absolute_percentage_error, root_mean_squared_error

from services.ml_service.feature_utils import generate_features


def read_data(path):
    data = pd.read_csv(path)
    price = data.pop("price")
    data["building_type_int"] = data["building_type_int"].astype(str)
    return generate_features(data), price


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("data_dir", type=Path)
    args = parser.parse_args()
    train, train_price = read_data(args.data_dir / "train_processed.csv")
    test, test_price = read_data(args.data_dir / "test_processed.csv")

    model = CatBoostRegressor(
        iterations=500,
        depth=6,
        learning_rate=0.1,
        loss_function="RMSE",
        random_seed=42,
        thread_count=2,
        cat_features=["building_type_int"],
        allow_writing_files=False,
        verbose=False,
    )
    model.fit(train, train_price)
    predictions = model.predict(test)
    print(f"Features: {train.shape[1]}")
    print(f"RMSE: {root_mean_squared_error(test_price, predictions):.2f}")
    print(f"MAPE: {mean_absolute_percentage_error(test_price, predictions):.4%}")
    model_path = Path(__file__).resolve().parents[1] / "models/apartment_price.cbm"
    model.save_model(str(model_path))


if __name__ == "__main__":
    main()
