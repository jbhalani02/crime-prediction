"""Crime-type classification with Random Forest and XGBoost."""
from __future__ import annotations

from typing import Any, Optional

import pandas as pd
from app.ml.preprocessing import is_daily
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, precision_score, recall_score,
)
from sklearn.model_selection import train_test_split

try:
    from xgboost import XGBClassifier
    _HAS_XGB = True
except Exception:  # pragma: no cover - optional dependency
    _HAS_XGB = False

FEATURES = ["hour", "dow", "month", "is_weekend", "is_night"]
GEO_FEATURES = ["latitude", "longitude"]
MAX_CLASSES = 25  # most-frequent crime types to keep the model learnable


def _build_xy(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, pd.Series, list[str]]:
    feats = list(FEATURES)
    if "latitude" in df.columns and df["latitude"].notna().sum() > len(df) * 0.5:
        feats += GEO_FEATURES
    # For aggregated/year-based data the time-of-day features are constant, so
    # add the year as a feature when it actually varies — it carries signal.
    if "year" in df.columns and df["year"].nunique() > 1:
        feats.append("year")
    work = df.copy()
    for f in feats:
        if f not in work.columns:
            work[f] = 0
    work = work.dropna(subset=["crime_type"])
    work["crime_type"] = work["crime_type"].astype(str).str.strip()
    work = work[work["crime_type"] != ""]
    if "weight" not in work.columns:
        work["weight"] = 1.0

    # Prefer classes that appear at least twice (so the model can learn them),
    # but if that would leave fewer than two classes, fall back to whatever is
    # available. value_counts() is sorted by frequency (most common first).
    counts = work["crime_type"].value_counts()
    eligible = counts[counts >= 2].index
    if len(eligible) < 2:
        eligible = counts.index
    # Cap to the most frequent classes. Predicting one of hundreds of categories
    # is neither useful nor learnable, so we focus on the dominant crime types.
    keep = list(eligible[:MAX_CLASSES])
    work = work[work["crime_type"].isin(keep)]

    X = work[feats].fillna(0)
    y = work["crime_type"]
    w = work["weight"].astype(float)
    return X, y, w, feats


def train_classifier(df: pd.DataFrame, algorithm: str = "random_forest") -> dict[str, Any]:
    X, y, w, feats = _build_xy(df)
    if len(X) < 10 or y.nunique() < 2:
        return {
            "available": False,
            "message": "Not enough labelled data to train (need at least 10 rows "
                       "with 2 or more crime types).",
        }

    # For very large datasets, train on a representative sample to keep training
    # fast and the UI responsive (accuracy is virtually unchanged).
    MAX_TRAIN_ROWS = 50_000
    if len(X) > MAX_TRAIN_ROWS:
        X = X.sample(MAX_TRAIN_ROWS, random_state=42)
        y = y.loc[X.index]
        w = w.loc[X.index]

    classes = sorted(y.unique().tolist())
    # Stratify only when every class has at least 2 samples; otherwise a plain
    # split avoids a crash on small/sparse datasets.
    can_stratify = int(y.value_counts().min()) >= 2 and len(X) >= 2 * y.nunique()
    test_size = 0.25 if len(X) >= 40 else 0.2
    try:
        X_train, X_test, y_train, y_test, w_train, w_test = train_test_split(
            X, y, w, test_size=test_size, random_state=42,
            stratify=y if can_stratify else None,
        )
    except ValueError:
        X_train, X_test, y_train, y_test, w_train, w_test = train_test_split(
            X, y, w, test_size=test_size, random_state=42,
        )

    if algorithm == "xgboost" and _HAS_XGB:
        # XGBoost requires contiguous integer labels (0..k-1). Encode from the
        # classes actually present in the training split so the labels are
        # always contiguous, even if a rare class lands only in the test split.
        train_classes = sorted(y_train.unique().tolist())
        class_to_idx = {c: i for i, c in enumerate(train_classes)}
        idx_to_class = {i: c for c, i in class_to_idx.items()}
        model = XGBClassifier(
            n_estimators=150, max_depth=6, learning_rate=0.1,
            subsample=0.9, colsample_bytree=0.9, eval_metric="mlogloss",
            tree_method="hist", random_state=42,
        )
        model.fit(X_train, y_train.map(class_to_idx), sample_weight=w_train)
        # Evaluate only on test rows whose class was seen during training.
        seen = y_test.isin(class_to_idx)
        X_eval, y_test, w_test = X_test[seen], y_test[seen], w_test[seen]
        y_pred = pd.Series(model.predict(X_eval)).map(idx_to_class).values
        used_algo = "xgboost"
        importances = model.feature_importances_
        wrapper = {"model": model, "class_to_idx": class_to_idx,
                   "idx_to_class": idx_to_class, "features": feats}
        tuned_params = {"n_estimators": 150, "max_depth": 6, "learning_rate": 0.1}
    else:
        # For aggregated data the row weights already encode crime frequency, so
        # "balanced" class weighting would double-correct and wreck accuracy.
        # Use it only for incident-level (unweighted) data.
        weighted = float(w_train.max()) > 1
        class_weight = None if weighted else "balanced"

        # Hyperparameter selection: try a few forest configs and keep whichever
        # is most accurate on a validation slice carved out of the TRAINING data.
        # The test split is never touched here, so the reported accuracy stays
        # an honest out-of-sample estimate.
        best_params = {"n_estimators": 150, "max_depth": 14, "min_samples_leaf": 2}
        if len(X_train) >= 200 and int(y_train.value_counts().min()) >= 1:
            grid = [
                {"n_estimators": 150, "max_depth": 10, "min_samples_leaf": 2},
                {"n_estimators": 150, "max_depth": 14, "min_samples_leaf": 2},
                {"n_estimators": 250, "max_depth": 20, "min_samples_leaf": 1},
            ]
            v_strat = y_train if int(y_train.value_counts().min()) >= 2 else None
            try:
                Xt, Xv, yt, yv, wt, wv = train_test_split(
                    X_train, y_train, w_train, test_size=0.2,
                    random_state=42, stratify=v_strat,
                )
            except ValueError:
                Xt, Xv, yt, yv, wt, wv = train_test_split(
                    X_train, y_train, w_train, test_size=0.2, random_state=42,
                )
            best_score = -1.0
            for params in grid:
                cand = RandomForestClassifier(
                    **params, class_weight=class_weight, n_jobs=-1, random_state=42,
                )
                cand.fit(Xt, yt, sample_weight=wt)
                score = accuracy_score(
                    yv, cand.predict(Xv), sample_weight=wv.to_numpy(),
                )
                if score > best_score:
                    best_score, best_params = score, params

        model = RandomForestClassifier(
            **best_params, class_weight=class_weight, n_jobs=-1, random_state=42,
        )
        model.fit(X_train, y_train, sample_weight=w_train)
        y_pred = model.predict(X_test)
        used_algo = "random_forest"
        importances = model.feature_importances_
        wrapper = {"model": model, "features": feats}
        tuned_params = best_params

    # Weight the metrics by how many real crimes each test row represents. For
    # incident data every weight is 1 (ordinary accuracy); for aggregated data
    # this measures "of all actual crimes, what share did we predict correctly",
    # which is the meaningful score when one row stands for thousands of crimes.
    sw = w_test.to_numpy()
    acc = accuracy_score(y_test, y_pred, sample_weight=sw)
    prec = precision_score(y_test, y_pred, average="weighted", zero_division=0, sample_weight=sw)
    rec = recall_score(y_test, y_pred, average="weighted", zero_division=0, sample_weight=sw)
    f1 = f1_score(y_test, y_pred, average="weighted", zero_division=0, sample_weight=sw)
    cm = confusion_matrix(y_test, y_pred, labels=classes, sample_weight=sw)
    cm = cm.round().astype(int).tolist()

    feature_importance = sorted(
        [{"feature": f, "importance": round(float(i), 4)}
         for f, i in zip(feats, importances)],
        key=lambda d: -d["importance"],
    )

    return {
        "available": True,
        "algorithm": used_algo,
        "granularity": "day" if is_daily(df) else "year",
        "classes": classes,
        "features": feats,
        "metrics": {
            "accuracy": round(float(acc), 4),
            "precision": round(float(prec), 4),
            "recall": round(float(rec), 4),
            "f1": round(float(f1), 4),
            "n_train": int(len(X_train)),
            "n_test": int(len(X_test)),
        },
        "hyperparameters": tuned_params,
        "confusion_matrix": {"labels": classes, "matrix": cm},
        "feature_importance": feature_importance,
        "_wrapper": wrapper,  # kept in-memory only; stripped before JSON response
        "explanation": (
            f"The {used_algo.replace('_', ' ').title()} model was trained on "
            f"{len(X_train)} incidents to predict crime type from time and place. "
            f"It achieves {acc:.0%} accuracy. The most influential factor is "
            f"'{feature_importance[0]['feature']}', meaning *when* and *where* a "
            f"crime occurs strongly determines *what* type it is likely to be."
        ),
    }


def predict_crime(
    wrapper: dict[str, Any], hour: int, dow: int, month: int = 6,
    latitude: Optional[float] = None, longitude: Optional[float] = None,
) -> dict[str, Any]:
    feats = wrapper["features"]
    row = {
        "hour": hour, "dow": dow, "month": month,
        "is_weekend": 1 if dow in (5, 6) else 0,
        "is_night": 1 if (hour >= 20 or hour <= 5) else 0,
        "latitude": latitude or 0.0, "longitude": longitude or 0.0,
    }
    X = pd.DataFrame([[row.get(f, 0) for f in feats]], columns=feats)

    model = wrapper["model"]
    if "idx_to_class" in wrapper:  # xgboost
        proba = model.predict_proba(X)[0]
        idx_to_class = wrapper["idx_to_class"]
        ranked = sorted(
            [{"crime_type": idx_to_class[i], "probability": round(float(p), 4)}
             for i, p in enumerate(proba)],
            key=lambda d: -d["probability"],
        )
    else:  # random forest
        proba = model.predict_proba(X)[0]
        classes = model.classes_
        ranked = sorted(
            [{"crime_type": str(c), "probability": round(float(p), 4)}
             for c, p in zip(classes, proba)],
            key=lambda d: -d["probability"],
        )

    top = ranked[0]
    dow_names = ["Monday", "Tuesday", "Wednesday", "Thursday",
                 "Friday", "Saturday", "Sunday"]
    return {
        "predicted_crime": top["crime_type"],
        "confidence": top["probability"],
        "ranked": ranked[:5],
        "context": {"hour": hour, "day": dow_names[dow % 7], "month": month},
        "explanation": (
            f"At {hour:02d}:00 on a {dow_names[dow % 7]}, the model predicts "
            f"'{top['crime_type']}' is the most likely offense "
            f"({top['probability']:.0%} confidence)."
        ),
    }
