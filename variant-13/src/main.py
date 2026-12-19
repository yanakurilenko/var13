"""Command-line translator for configuration language variant 13."""

import argparse
import sys
from pathlib import Path

from lark import Lark, Transformer, UnexpectedInput, v_args


GRAMMAR = r"""
    start: declaration*
    declaration: "(def" NAME value ")"
    ?value: INTEGER                 -> number
          | array
          | expression_value
    array: "'(" value* ")"
    expression_value: "$[" expr "]"

    ?expr: expr "+" term            -> add
         | expr "-" term            -> subtract
         | term
    ?term: term "*" atom            -> multiply
         | term "/" atom            -> divide
         | atom
    ?atom: INTEGER                  -> number
         | NAME                     -> variable
         | "concat" "(" expr "," expr ")" -> concat
         | "(" expr ")"

    INTEGER: /[1-9][0-9]*/
    NAME: /[a-zA-Z][_a-zA-Z0-9]*/
    COMMENT: /%[^\n]*/
    %import common.WS
    %ignore WS
    %ignore COMMENT
"""

PARSER = Lark(GRAMMAR, parser="lalr")


class EvaluationError(ValueError):
    """Raised when parsing or evaluating a configuration fails."""


@v_args(inline=True)
class BuildTree(Transformer):
    """Build a compact representation of expressions and values."""

    def number(self, token):
        return int(token)

    def variable(self, name):
        return ("variable", str(name))

    def array(self, *values):
        return list(values)

    def expression_value(self, expression):
        return ("expression", expression)

    def add(self, left, right):
        return ("+", left, right)

    def subtract(self, left, right):
        return ("-", left, right)

    def multiply(self, left, right):
        return ("*", left, right)

    def divide(self, left, right):
        return ("/", left, right)

    def concat(self, left, right):
        return ("concat", left, right)

    def declaration(self, name, value):
        return (str(name), value)

    def start(self, *declarations):
        return list(declarations)


def _eval_variable(name, constants):
    """Evaluate a variable reference from declared constants."""
    if name not in constants:
        raise EvaluationError(f"Неизвестная константа: {name}")
    value = constants[name]
    if isinstance(value, (int, list)):
        return value
    raise EvaluationError(f"Константа {name} не вычислена")


def _eval_concat(left, right):
    """Concatenate two arrays."""
    if not isinstance(left, list) or not isinstance(right, list):
        raise EvaluationError("concat() принимает два массива")
    return left + right


def _eval_arithmetic(op, left, right):
    """Perform basic arithmetic operations on numbers."""
    if not isinstance(left, (int, float)) or not isinstance(
        right, (int, float)
    ):
        raise EvaluationError("Арифметические операции требуют числа")
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    if op == "*":
        return left * right
    if op == "/":
        if right == 0:
            raise EvaluationError("Деление на ноль")
        return left / right
    return None


def evaluate(expression, constants):
    """Evaluate an arithmetic or concat expression without using eval()."""
    if isinstance(expression, int):
        return expression
    if isinstance(expression, tuple):
        operation = expression[0]
        if operation == "variable":
            return _eval_variable(expression[1], constants)

        left = evaluate(expression[1], constants)
        right = evaluate(expression[2], constants)

        if operation == "concat":
            return _eval_concat(left, right)
        
        return _eval_arithmetic(operation, left, right)
    return expression


def resolve(value, constants, stack=()):
    """Resolve expressions and nested arrays using declared constants."""
    if isinstance(value, tuple) and value[0] == "expression":
        return evaluate(value[1], constants)
    if isinstance(value, list):
        return [resolve(item, constants, stack) for item in value]
    return value


def translate(source):
    """Parse source and return evaluated top-level constants."""
    try:
        tree = BuildTree().transform(PARSER.parse(source))
    except UnexpectedInput as exc:
        context = exc.get_context(source, span=35)
        raise EvaluationError(
            f"Синтаксическая ошибка, строка {exc.line}, "
            f"столбец {exc.column}:\n{context}"
        ) from exc

    raw = {}
    for name, value in tree:
        if name in raw:
            raise EvaluationError(f"Константа объявлена повторно: {name}")
        raw[name] = value

    result = {}
    for name, value in raw.items():
        result[name] = resolve(value, result)
    return result


def toml_value(value):
    """Serialize supported TOML scalar and array values."""
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(item) for item in value) + "]"
    raise EvaluationError(f"Неподдерживаемое значение TOML: {value!r}")


def to_toml(constants):
    """Serialize top-level constants as TOML key-value pairs."""
    return "".join(
        f"{name} = {toml_value(value)}\n"
        for name, value in constants.items()
    )


def main():
    """Read DSL from stdin and write TOML to the requested file."""
    parser = argparse.ArgumentParser(
        description="Транслятор учебного конфигурационного языка, вариант 13"
    )
    parser.add_argument("output", help="путь к выходному TOML-файлу")
    args = parser.parse_args()

    source = sys.stdin.read()
    try:
        result = translate(source)
        Path(args.output).write_text(to_toml(result), encoding="utf-8")
    except (EvaluationError, OSError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())