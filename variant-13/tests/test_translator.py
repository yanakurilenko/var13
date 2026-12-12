import unittest

from src.main import EvaluationError, to_toml, translate


class Variant13Tests(unittest.TestCase):
    def test_integer(self):
        self.assertEqual(translate("(def COUNT 12)"), {"COUNT": 12})

    def test_array(self):
        self.assertEqual(
            translate("(def VALUES '(1 2 3))"),
            {"VALUES": [1, 2, 3]},
        )

    def test_nested_array(self):
        self.assertEqual(
            translate("(def MATRIX '(1 '(2 3)))"),
            {"MATRIX": [1, [2, 3]]},
        )

    def test_comment(self):
        self.assertEqual(
            translate("% comment\n(def A 7)"),
            {"A": 7},
        )

    def test_addition_and_precedence(self):
        self.assertEqual(
            translate("(def A 2)(def B 3)(def C $[A + B * 4])"),
            {"A": 2, "B": 3, "C": 14},
        )

    def test_subtraction_and_division(self):
        self.assertEqual(
            translate("(def A 20)(def B $[A - 8 / 2])"),
            {"A": 20, "B": 16},
        )

    def test_fractional_division(self):
        self.assertEqual(
            translate("(def RESULT $[5 / 2])"),
            {"RESULT": 2.5},
        )

    def test_concat(self):
        self.assertEqual(
            translate(
                "(def LEFT '(1 2))(def RIGHT '(3 4))"
                "(def ALL $[concat(LEFT, RIGHT)])"
            ),
            {"LEFT": [1, 2], "RIGHT": [3, 4], "ALL": [1, 2, 3, 4]},
        )

    def test_expression_inside_array(self):
        self.assertEqual(
            translate("(def A 2)(def ITEMS '(1 $[A + 3]))"),
            {"A": 2, "ITEMS": [1, 5]},
        )

    def test_toml_output(self):
        self.assertEqual(
            to_toml({"COUNT": 3, "VALUES": [1, [2, 3]]}),
            "COUNT = 3\nVALUES = [1, [2, 3]]\n",
        )

    def test_unknown_name(self):
        with self.assertRaises(EvaluationError):
            translate("(def A $[MISSING + 1])")

    def test_division_by_zero(self):
        with self.assertRaises(EvaluationError):
            translate("(def A $[4 / 0])")

    def test_invalid_zero_literal(self):
        with self.assertRaises(EvaluationError):
            translate("(def A 0)")

    def test_syntax_error(self):
        with self.assertRaises(EvaluationError):
            translate("(def A '(1 2)")

    def test_duplicate(self):
        with self.assertRaises(EvaluationError):
            translate("(def A 1)(def A 2)")


if __name__ == "__main__":
    unittest.main()
