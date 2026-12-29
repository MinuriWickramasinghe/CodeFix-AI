# CodeFix AI
**Intelligent Programming Error Pattern Analysis and Personalized Learning Recommendation System**

A beginner-focused Flask web system for analysing Python source code, recording submission history, identifying recurring error patterns and guiding learners to relevant topics.

## Included features
- Account registration, login and logout (passwords are hashed).
- Personal dashboard with submission statistics, recurring error patterns and recent work.
- Python code editor and `.py` file upload (maximum 1 MB).
- Syntax-tree parsing and selected static checks; submitted programs are never executed.
- Pure-Python character n-gram Multinomial Naive Bayes classifier (no scikit-learn).
- Normal / Advanced code-structure estimate using a transparent AST heuristic. This is not a trained ML model.
- SQLite submission history with search, category filtering, result viewing and deletion.
- Learning Center with topic guides and practice entry points.
- Unified responsive dark navy / black / blue / yellow / gray / white UI across all pages. The brand is plain text only; no logo image or icon.

## Run on Windows (PowerShell)
Open the `CodeFix_AI` folder in VS Code and run:
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python ml_model.py
python evaluate_model.py
python app.py
```
Open `http://127.0.0.1:5000` in your browser and create an account.

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```
Then activate the environment again.

Only Flask is required. The ML classifier uses Python's standard library; scikit-learn is not needed.

## ML dataset and evaluation
`ml_model.py` contains a small handcrafted synthetic labelled dataset for SyntaxError, IndentationError, NameError, TypeError, IndexError, ZeroDivisionError and No error. The classifier is implemented with character n-gram features and Multinomial Naive Bayes using Python's standard library. Run `python ml_model.py` to train/save the model and `python evaluate_model.py` to print accuracy, per-class precision/recall/F1 and a confusion matrix on a stratified hold-out split.

The dataset is small and synthetic. Do not claim its evaluation results represent real student submissions. The model's output is a suggestion, not a guaranteed diagnosis. The Normal / Advanced estimate is a separate rule-based code-structure heuristic, not ML classification.

## Important limitations
- Submitted Python code is not executed.
- Only selected syntax and static patterns are checked; no detected issue does not guarantee logical correctness or runtime safety.
- The ML training dataset is small and synthetic. Expand it and evaluate with real beginner learners before making strong performance claims.
- The Learning Center currently provides concise topic guidance rather than a full interactive course.

## Before deployment
Set a strong random `SECRET_KEY` environment variable, turn off debug mode, add CSRF protection, HTTPS, secure production session settings and a production WSGI server. This project is intended for local demonstration / academic prototyping.
