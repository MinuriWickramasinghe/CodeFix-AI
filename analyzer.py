
import ast
from ml_model import predict_error

HINTS = {
    "SyntaxError": "Check colons, brackets, quotation marks and Python syntax.",
    "IndentationError": "Use consistent indentation. Python convention is four spaces per block.",
    "ZeroDivisionError": "Check that the denominator is not zero.",
    "NameError": "Check spelling and define variables before using them.",
    "TypeError": "Check whether the operation is valid for the data types.",
    "IndexError": "Check list/string indexes. Valid positive indexes end at len(sequence)-1.",
    "No error": "No confirmed syntax or static error was found. This does not guarantee logical correctness."
}


def classify_level(tree):
    nodes = list(ast.walk(tree))

    functions = sum(
        isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        for n in nodes
    )

    classes = sum(
        isinstance(n, ast.ClassDef)
        for n in nodes
    )

    branches = sum(
        isinstance(n, (ast.If, ast.For, ast.While, ast.Try))
        for n in nodes
    )

    nested = any(
        isinstance(n, (ast.For, ast.While, ast.If))
        and any(
            isinstance(child, (ast.For, ast.While))
            for child in ast.iter_child_nodes(n)
        )
        for n in nodes
    )

    score = functions + classes * 2 + branches + (2 if nested else 0)

    return "Advanced" if score >= 5 else "Normal"


def analyze_code(code):

    # 1. Check Python syntax
    try:
        tree = ast.parse(code)

    except (IndentationError, TabError) as e:
        return {
            "category": "IndentationError",
            "severity": "High",
            "message": f"IndentationError: {e.msg} (line {e.lineno})",
            "hint": HINTS["IndentationError"],
            "level": "Unable to classify"
        }

    except SyntaxError as e:
        return {
            "category": "SyntaxError",
            "severity": "High",
            "message": f"SyntaxError: {e.msg} (line {e.lineno})",
            "hint": HINTS["SyntaxError"],
            "level": "Unable to classify"
        }

    level = classify_level(tree)

    # 2. Check obvious division by zero
    for node in ast.walk(tree):

        if (
            isinstance(node, ast.BinOp)
            and isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod))
            and isinstance(node.right, ast.Constant)
            and isinstance(node.right.value, (int, float))
            and not isinstance(node.right.value, bool)
            and node.right.value == 0
        ):
            return {
                "category": "ZeroDivisionError",
                "severity": "High",
                "message": "A division operation uses zero as its denominator.",
                "hint": HINTS["ZeroDivisionError"],
                "level": level
            }

    # 3. Get ML prediction
    try:
        prediction = predict_error(code)

    except Exception:
        prediction = "No error"

    # 4. Do not treat an ML prediction as a confirmed error
    if prediction in HINTS and prediction != "No error":

        return {
            "category": "No error",
            "severity": "Low",
            "message": (
                "No confirmed syntax or static error was detected. "
                f"The ML model suggests a possible {prediction}, "
                "but this has not been confirmed."
            ),
            "hint": (
                "Possible issue: "
                + HINTS[prediction]
                + " Please review your code."
            ),
            "level": level
        }

    # 5. No detected errors
    return {
        "category": "No error",
        "severity": "Low",
        "message": "No confirmed syntax or static pattern error was detected.",
        "hint": HINTS["No error"],
        "level": level
    }
