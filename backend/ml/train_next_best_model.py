import argparse
import json
import os
from collections import defaultdict
from datetime import datetime

import joblib
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

LIKES_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "liked_configs.json")
MODEL_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "next_best_model.joblib")


def _load_likes(path):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def _parse_timestamp(value):
    # ISO format with optional trailing Z.
    if isinstance(value, str) and value.endswith("Z"):
        value = value[:-1]
    return datetime.fromisoformat(value)


def _build_transition_dataset(likes):
    by_user = defaultdict(list)
    for row in likes:
        user_id = row.get("user_id")
        if not user_id:
            continue
        if not row.get("primary_color_rgb"):
            continue
        by_user[user_id].append(row)

    x_rows = []
    y_rows = []

    for _user_id, rows in by_user.items():
        rows.sort(key=lambda r: _parse_timestamp(r["timestamp"]))
        for i in range(len(rows) - 1):
            current = rows[i]
            nxt = rows[i + 1]

            cur_rgb = current["primary_color_rgb"]
            next_rgb = nxt["primary_color_rgb"]

            x_rows.append(
                [
                    float(current.get("num_cubes", 16)),
                    float(cur_rgb.get("r", 0)),
                    float(cur_rgb.get("g", 0)),
                    float(cur_rgb.get("b", 0)),
                    float(current.get("rotation_speed", 0.02)),
                ]
            )
            y_rows.append(
                [
                    float(nxt.get("num_cubes", 16)),
                    float(next_rgb.get("r", 0)),
                    float(next_rgb.get("g", 0)),
                    float(next_rgb.get("b", 0)),
                ]
            )

    if not x_rows:
        return np.empty((0, 5), dtype=np.float32), np.empty((0, 4), dtype=np.float32)

    return np.array(x_rows, dtype=np.float32), np.array(y_rows, dtype=np.float32)


def train_model(likes_path, model_path, random_state=42):
    likes = _load_likes(likes_path)
    x, y = _build_transition_dataset(likes)

    if len(x) < 50:
        raise ValueError(
            "Not enough transition data to train. Add more liked events with user_id first."
        )

    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, random_state=random_state
    )

    model = RandomForestRegressor(
        n_estimators=220,
        max_depth=14,
        min_samples_leaf=2,
        random_state=random_state,
        n_jobs=-1,
    )
    model.fit(x_train, y_train)

    pred = model.predict(x_test)

    cubes_mae = mean_absolute_error(y_test[:, 0], pred[:, 0])
    rgb_mae = mean_absolute_error(y_test[:, 1:], pred[:, 1:])

    artifact = {
        "model": model,
        "metadata": {
            "feature_names": [
                "current_num_cubes",
                "current_r",
                "current_g",
                "current_b",
                "current_rotation_speed",
            ],
            "target_names": [
                "next_num_cubes",
                "next_r",
                "next_g",
                "next_b",
            ],
            "rows": int(len(x)),
            "cubes_mae": float(cubes_mae),
            "rgb_mae": float(rgb_mae),
            "random_state": random_state,
        },
    }

    joblib.dump(artifact, model_path)
    return artifact["metadata"]


def main():
    parser = argparse.ArgumentParser(description="Train next-best preference model")
    parser.add_argument("--likes-path", default=LIKES_FILE, help="Path to liked_configs.json")
    parser.add_argument("--model-path", default=MODEL_FILE, help="Output joblib model path")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    metadata = train_model(args.likes_path, args.model_path, random_state=args.seed)
    print("Model trained successfully")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()

