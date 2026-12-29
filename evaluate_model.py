"""Evaluate the pure-Python Naive Bayes classifier on a stratified hold-out set."""
import random
from collections import defaultdict, Counter
from ml_model import DATA, train, predict_with_model

random.seed(42)
train_x, train_y, test_x, test_y = [], [], [], []
for label, samples in DATA.items():
    items = list(samples)
    random.shuffle(items)
    split = max(1, int(len(items) * 0.70))
    train_x.extend(items[:split])
    train_y.extend([label] * split)
    test_x.extend(items[split:])
    test_y.extend([label] * (len(items) - split))

# Train on the training partition only (avoid evaluation data leakage).
from ml_model import _features
import math
from collections import Counter as C, defaultdict as DD

class_docs = C()
class_features = DD(C)
class_feature_totals = C()
vocabulary = set()
for code, label in zip(train_x, train_y):
    feats = _features(code)
    class_docs[label] += 1
    class_features[label].update(feats)
    class_feature_totals[label] += sum(feats.values())
    vocabulary.update(feats)
model = {
    "classes": sorted(class_docs),
    "class_docs": dict(class_docs),
    "class_features": {k: dict(v) for k, v in class_features.items()},
    "class_feature_totals": dict(class_feature_totals),
    "vocabulary": sorted(vocabulary),
    "total_docs": sum(class_docs.values()),
}
predictions = [predict_with_model(code, model) for code in test_x]
labels = sorted(DATA)
correct = sum(a == b for a, b in zip(test_y, predictions))
print(f"Accuracy: {correct / len(test_y):.4f}")
print("\nClass                 Precision  Recall  F1-score  Support")
for label in labels:
    tp = sum(t == label and p == label for t, p in zip(test_y, predictions))
    fp = sum(t != label and p == label for t, p in zip(test_y, predictions))
    fn = sum(t == label and p != label for t, p in zip(test_y, predictions))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    support = sum(t == label for t in test_y)
    print(f"{label:21} {precision:9.2f} {recall:7.2f} {f1:9.2f} {support:8d}")
print("\nConfusion matrix (rows=actual, columns=predicted):")
print("Labels:", labels)
for actual in labels:
    row = [sum(t == actual and p == predicted for t, p in zip(test_y, predictions)) for predicted in labels]
    print(actual, row)
print("\nWARNING: Results use a small synthetic dataset; they do not represent real learner submissions.")
