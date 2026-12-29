
import ast
import builtins
import symtable

from ml_model import predict_error


# ---------------------------------------
# ERROR HINTS
# ---------------------------------------

HINTS = {
    "SyntaxError": "Check colons, brackets, quotation marks and Python syntax.",
    "IndentationError": "Use consistent indentation. Python convention is four spaces per block.",
    "NameError": "Check spelling and define variables before using them.",
    "TypeError": "Check whether the operation is valid for the data types. Convert values when necessary.",
    "IndexError": "Check list or string indexes. Valid positive indexes end at len(sequence) - 1.",
    "ZeroDivisionError": "Check that the denominator is not zero before performing division.",
    "ValueError": "Check whether the supplied value is valid for the requested conversion.",
    "KeyError": "Check whether the dictionary contains the requested key. You can also use dict.get().",
    "AttributeError": "Check whether the object supports the attribute or method you are calling.",
    "FileNotFoundError": "Check whether the file exists and whether the file path is correct.",
    "No error": "No confirmed syntax or static error was found. This does not guarantee logical correctness."
}


# ---------------------------------------
# CODE LEVEL CLASSIFICATION
# ---------------------------------------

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


# ---------------------------------------
# CHECK UNDEFINED VARIABLES
# ---------------------------------------

def find_undefined_variable(code, tree):

    try:

        table = symtable.symtable(
            code,
            "<submitted code>",
            "exec"
        )

        builtin_names = set(dir(builtins))

        all_tables = []

        def collect_tables(current_table):

            all_tables.append(current_table)

            for child in current_table.get_children():
                collect_tables(child)

        collect_tables(table)

        defined_names = set()

        for current_table in all_tables:

            for symbol in current_table.get_symbols():

                if symbol.is_global() and (
                    symbol.is_assigned() or symbol.is_imported()
                ):
                    defined_names.add(symbol.get_name())

        undefined_names = set()

        for current_table in all_tables:

            for symbol in current_table.get_symbols():

                name = symbol.get_name()

                if (
                    symbol.is_global()
                    and symbol.is_referenced()
                    and name not in defined_names
                    and name not in builtin_names
                ):
                    undefined_names.add(name)

        if not undefined_names:
            return None

        for node in ast.walk(tree):

            if (
                isinstance(node, ast.Name)
                and isinstance(node.ctx, ast.Load)
                and node.id in undefined_names
            ):

                return {
                    "name": node.id,
                    "line": node.lineno
                }

        return None

    except Exception:
        return None


# ---------------------------------------
# GET SIMPLE CONSTANT VALUES
# ---------------------------------------

def get_constant_value(node, variables=None):

    if variables is None:
        variables = {}

    if isinstance(node, ast.Constant):
        return node.value

    if isinstance(node, ast.Name):
        return variables.get(node.id)

    if isinstance(node, (ast.List, ast.Tuple)):

        values = []

        for item in node.elts:

            value = get_constant_value(item, variables)

            if value is None:
                return None

            values.append(value)

        return values if isinstance(node, ast.List) else tuple(values)

    if isinstance(node, ast.Dict):

        result = {}

        for key_node, value_node in zip(node.keys, node.values):

            if key_node is None:
                return None

            key = get_constant_value(key_node, variables)
            value = get_constant_value(value_node, variables)

            if key is None:
                return None

            try:
                result[key] = value
            except TypeError:
                return None

        return result

    if isinstance(node, ast.UnaryOp):

        value = get_constant_value(node.operand, variables)

        if isinstance(value, (int, float)) and not isinstance(value, bool):

            if isinstance(node.op, ast.USub):
                return -value

            if isinstance(node.op, ast.UAdd):
                return value

    return None


def get_variables_before(tree, line):

    variables = {}

    assignments = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and node.lineno < line
    ]

    assignments.sort(key=lambda node: node.lineno)

    for assignment in assignments:

        value = get_constant_value(
            assignment.value,
            variables
        )

        if value is None:
            continue

        for target in assignment.targets:

            if isinstance(target, ast.Name):
                variables[target.id] = value

    return variables


# ---------------------------------------
# CHECK COMMON STATIC ERROR PATTERNS
# ---------------------------------------

def find_static_error(tree):

    candidates = []

    nodes = sorted(
        ast.walk(tree),
        key=lambda node: getattr(node, "lineno", 0)
    )

    for node in nodes:

        line = getattr(node, "lineno", 1)

        variables = get_variables_before(tree, line)

        # ZERO DIVISION ERROR

        if isinstance(node, ast.BinOp) and isinstance(
            node.op,
            (ast.Div, ast.FloorDiv, ast.Mod)
        ):

            denominator = get_constant_value(
                node.right,
                variables
            )

            if (
                isinstance(denominator, (int, float))
                and not isinstance(denominator, bool)
                and denominator == 0
            ):

                candidates.append((
                    line,
                    "ZeroDivisionError",
                    "A division operation uses zero as its denominator."
                ))

        # TYPE ERROR: STRING + NUMBER

        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):

            left = get_constant_value(node.left, variables)
            right = get_constant_value(node.right, variables)

            if (
                isinstance(left, str)
                and isinstance(right, (int, float))
                and not isinstance(right, bool)
            ) or (
                isinstance(right, str)
                and isinstance(left, (int, float))
                and not isinstance(left, bool)
            ):

                candidates.append((
                    line,
                    "TypeError",
                    "A string and a number are being added without type conversion."
                ))

        # INDEX ERROR

        if isinstance(node, ast.Subscript):

            sequence = get_constant_value(
                node.value,
                variables
            )

            index = get_constant_value(
                node.slice,
                variables
            )

            if (
                isinstance(sequence, (list, tuple, str))
                and isinstance(index, int)
                and not isinstance(index, bool)
                and (index >= len(sequence) or index < -len(sequence))
            ):

                candidates.append((
                    line,
                    "IndexError",
                    "The requested index is outside the available sequence range."
                ))

        # KEY ERROR

        if isinstance(node, ast.Subscript):

            dictionary = get_constant_value(
                node.value,
                variables
            )

            key = get_constant_value(
                node.slice,
                variables
            )

            if (
                isinstance(dictionary, dict)
                and key is not None
                and key not in dictionary
            ):

                candidates.append((
                    line,
                    "KeyError",
                    f"The dictionary does not contain the key {key!r}."
                ))

        # VALUE ERROR

        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):

            if node.func.id in ("int", "float") and node.args:

                value = get_constant_value(
                    node.args[0],
                    variables
                )

                if isinstance(value, str):

                    try:

                        if node.func.id == "int":
                            int(value)
                        else:
                            float(value)

                    except ValueError:

                        candidates.append((
                            line,
                            "ValueError",
                            f"The value {value!r} cannot be converted to {node.func.id}."
                        ))

        # ATTRIBUTE ERROR: INTEGER .append()

        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
        ):

            object_value = get_constant_value(
                node.func.value,
                variables
            )

            if (
                isinstance(object_value, (int, float, bool))
                and node.func.attr in (
                    "append",
                    "extend",
                    "insert",
                    "remove",
                    "pop"
                )
            ):

                candidates.append((
                    line,
                    "AttributeError",
                    f"An object of type {type(object_value).__name__} does not support the method '{node.func.attr}'."
                ))

        # POSSIBLE FILE NOT FOUND ERROR

        if isinstance(node, ast.Call):

            is_open = (
                isinstance(node.func, ast.Name)
                and node.func.id == "open"
            )

            if is_open and node.args:

                filename = get_constant_value(
                    node.args[0],
                    variables
                )

                mode = "r"

                if len(node.args) > 1:
                    mode = get_constant_value(
                        node.args[1],
                        variables
                    )

                if isinstance(filename, str) and mode in ("r", "rb"):

                    candidates.append((
                        line,
                        "FileNotFoundError",
                        (
                            f"Possible FileNotFoundError: "
                            f"the file '{filename}' may not exist. "
                            "The file's actual existence cannot be confirmed "
                            "by static analysis."
                        )
                    ))

    if not candidates:
        return None

    # Return the earliest detected issue
    candidates.sort(key=lambda item: item[0])

    line, category, message = candidates[0]

    return {
        "category": category,
        "line": line,
        "message": message
    }


# ---------------------------------------
# MAIN CODE ANALYSIS
# ---------------------------------------

def analyze_code(code):

    # 1. CHECK SYNTAX

    try:

        tree = ast.parse(code)

    except (IndentationError, TabError) as error:

        return {
            "category": "IndentationError",
            "severity": "High",
            "message": (
                f"IndentationError: {error.msg} "
                f"(line {error.lineno})"
            ),
            "hint": HINTS["IndentationError"],
            "level": "Unable to classify"
        }

    except SyntaxError as error:

        return {
            "category": "SyntaxError",
            "severity": "High",
            "message": (
                f"SyntaxError: {error.msg} "
                f"(line {error.lineno})"
            ),
            "hint": HINTS["SyntaxError"],
            "level": "Unable to classify"
        }

    level = classify_level(tree)

    # 2. CHECK COMMON STATIC ERRORS

    static_error = find_static_error(tree)

    if static_error:

        category = static_error["category"]

        severity = (
            "Medium"
            if category == "FileNotFoundError"
            else "High"
        )

        return {
            "category": category,
            "severity": severity,
            "message": (
                f"{category}: {static_error['message']} "
                f"(line {static_error['line']})"
            ),
            "hint": HINTS[category],
            "level": level
        }

    # 3. CHECK UNDEFINED VARIABLES

    undefined = find_undefined_variable(code, tree)

    if undefined:

        return {
            "category": "NameError",
            "severity": "High",
            "message": (
                f"NameError: name '{undefined['name']}' "
                f"is not defined (line {undefined['line']})."
            ),
            "hint": HINTS["NameError"],
            "level": level
        }

    # 4. GET ML PREDICTION

    try:

        prediction = predict_error(code)

    except Exception:

        prediction = "No error"

    # 5. ML PREDICTION IS ONLY A POSSIBLE ISSUE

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

    # 6. NO DETECTED ERROR

    return {
        "category": "No error",
        "severity": "Low",
        "message": (
            "No confirmed syntax or static pattern error was detected."
        ),
        "hint": HINTS["No error"],
        "level": level
    }
