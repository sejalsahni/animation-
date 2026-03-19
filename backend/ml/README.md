# Preference ML Pipeline

This folder provides a minimal pipeline to:

1. Generate synthetic user preference data.
2. Train a "next best" recommendation model from preference transitions.

## Files

- `generate_preferences.py`: Appends synthetic preference events into `backend/liked_configs.json`.
- `train_next_best_model.py`: Trains a RandomForest model and writes `backend/next_best_model.joblib`.

## Quick Start

From project root:

```bash
cd backend
python3 -m pip install -r requirements.txt
python3 ml/generate_preferences.py --num-users 1000 --events-per-user 8
python3 ml/train_next_best_model.py
```

## Model Input / Output

Input features:
- current number of cubes
- current color RGB
- current rotation speed

Model predicts next preference:
- next number of cubes
- next color RGB

The Flask API endpoint `/api/preferences/next-best` uses this model if the joblib artifact exists.

