"""Pure-Python character n-gram Multinomial Naive Bayes classifier.
No third-party machine-learning library is required.
"""
import math
import os
import pickle
import re
from collections import Counter, defaultdict

DATA={
"SyntaxError":["if x > 5 print(x)","for i in range(5) print(i)","def add(a,b) return a+b","print('hello'","x=(2+3","if True\n print('yes')","while x<5\n x+=1","class Person\n pass"],
"IndentationError":["if True:\nprint('yes')","def hello():\nprint('hi')","for i in range(3):\nprint(i)","class A:\npass","while True:\nbreak","if x:\n    print(x)\n  print('bad')","def f():\n  if True:\n return 1","for x in xs:\nprint(x)"],
"NameError":["print(total_marks)","print(student_name)","result=unknown_value+2","print(user_age)","message=greeting","print(calculate_total())","value=not_defined","answer=score+bonus"],
"TypeError":["age='20'+5","result=10+'ten'","len(10)","for x in 5:\n print(x)","'age'-2","3+None","sorted(10)","name='A'*'B'"],
"IndexError":["items=[1,2]\nprint(items[5])","values=[]\nprint(values[0])","name='Bob'\nprint(name[8])","a=[4]\nx=a[2]","letters=['a','b']\nprint(letters[3])","word='hi'\nprint(word[4])","nums=[1,2,3]\nprint(nums[9])","arr=[]\nprint(arr[0])"],
"ZeroDivisionError":["x=10/0","result=5//0","value=9%0","average=total/0","x=1\nprint(x/0)","rate=100//0","n=4%0","score=20/(10-10)"],
"No error":["print('Hello')","x=5\nprint(x)","for i in range(3):\n print(i)","def add(a,b):\n return a+b","items=[1,2]\nprint(items[0])","name='Ada'\nprint(name)","x=10\ny=2\nprint(x/y)","print(len('python'))"]}


BASE_DIR = os.path.dirname(__file__)
MODEL = os.path.join(BASE_DIR, "model", "classifier.pkl")


def _features(text):
    """Create character n-gram features (2 to 5 characters)."""
    text = re.sub(r"\s+", " ", text.lower())
    padded = f"^{text}$"
    features = Counter()
    for n in range(2, 6):
        for i in range(max(0, len(padded) - n + 1)):
            features[padded[i:i+n]] += 1
    return features


def train():
    """Train and save a Multinomial Naive Bayes model."""
    os.makedirs(os.path.dirname(MODEL), exist_ok=True)
    class_docs = Counter()
    class_features = defaultdict(Counter)
    class_feature_totals = Counter()
    vocabulary = set()

    for label, samples in DATA.items():
        for sample in samples:
            feats = _features(sample)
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
    with open(MODEL, "wb") as f:
        pickle.dump(model, f)
    return model


def predict_with_model(code, model):
    """Predict one error category using Laplace-smoothed Naive Bayes."""
    feats = _features(code)
    vocab_size = max(1, len(model["vocabulary"]))
    scores = {}
    for label in model["classes"]:
        prior = model["class_docs"][label] / model["total_docs"]
        score = math.log(prior)
        counts = model["class_features"][label]
        denominator = model["class_feature_totals"][label] + vocab_size
        for feature, count in feats.items():
            probability = (counts.get(feature, 0) + 1) / denominator
            score += count * math.log(probability)
        scores[label] = score
    return max(scores, key=scores.get)


def predict_error(code):
    if not os.path.exists(MODEL):
        model = train()
    else:
        with open(MODEL, "rb") as f:
            model = pickle.load(f)
    return predict_with_model(code, model)


if __name__ == "__main__":
    train()
    print("Pure-Python Naive Bayes model trained and saved.")
