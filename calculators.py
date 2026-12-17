import cmath
from abc import ABC, abstractmethod
from collections.abc import Callable
from fractions import Fraction

import calculus
import logic as lg
from logic import ONE, divide
from models import EML, FOUR, InvTrig, InvTrigH, Keys, Operand, Tokens, Trig, TrigH

# =============================================================================
# Calculator
# =============================================================================


class _Calculator(ABC):
    # state
    def __init__(self, display_max: int = 100):
        self._tokens: Tokens = []
        self.display_max = display_max

    @property
    def expression(self):
        self._activate()
        return self._tokens or lg.zero()

    @property
    @abstractmethod
    def keys(self) -> Keys: ...
    # main operations
    def one(self):
        self._press("1")

    # derived operations: arithmetic
    def neg(self, x: Operand = None):
        self._unary_operation(lg.neg, x)

    def subtract(self, x: Operand = None, y: Operand = None):
        self._binary_operation(lg.minus, x, y)

    def add(self, x: Operand = None, y: Operand = None):
        self._binary_operation(lg.add, x, y)

    def times(self, x: Operand = None, y: Operand = None):
        self._binary_operation(lg.multiply, x, y)

    def divide(self, x: Operand = None, y: Operand = None):
        self._binary_operation(lg.divide, x, y)

    def half(self, x: Operand = None):
        self._binary_operation(lg.divide, x, 2)

    def pow(self, x: Operand = None, y: Operand = None):
        self._binary_operation(lg.power, x, y)

    def sqr(self, x: Operand = None):
        self._unary_operation(lg.sqr, x)

    def sqrt(self, x: Operand = None):
        self._unary_operation(lg.sqrt, x)

    def inv(self, x: Operand = None):
        self.divide(1, x)

    def log_n(self, x: Operand = None, y: Operand = None):
        self._binary_operation(lg.log_n, x, y)

    # derived operations: arithmetic extra

    def abs(self, x: Operand = None):
        self._unary_operation(lg.abs_val, x)

    def max(self, x: Operand = None, y: Operand = None):
        self._binary_operation(lg.max_val, x, y)

    def min(self, x: Operand = None, y: Operand = None):
        self._binary_operation(lg.min_val, x, y)

    def avg(self, x: Operand = None, y: Operand = None):
        self._binary_operation(lg.avg, x, y)

    def hypot(self, x: Operand = None, y: Operand = None):
        self._binary_operation(lg.hypot, x, y)

    def sigmoid(self, x: Operand = None):
        self._unary_operation(lg.sigmoid, x)

    # derived operations: trigonometric

    def trig(self, op: Trig, theta: Operand = None):
        match op:
            case "cos":
                self._unary_operation(lg.cosine, theta)
            case "sin":
                self._unary_operation(lg.sine, theta)
            case "tan":
                self._unary_operation(lg.tangent, theta)
            case "sec":
                self._unary_operation(lambda t: divide(ONE, lg.cosine(t)), theta)
            case "csc":
                self._unary_operation(lambda t: divide(ONE, lg.sine(t)), theta)
            case "cot":
                self._unary_operation(lg.cotangent, theta)
            case _:
                raise ValueError("not a valid trig function")

    # derived operations: hyperbolic

    def trig_h(self, op: TrigH, theta: Operand = None):
        match op:
            case "cosh":
                self._unary_operation(lg.cosine_h, theta)
            case "sinh":
                self._unary_operation(lg.sine_h, theta)
            case "tanh":
                self._unary_operation(lg.tangent_h, theta)
            case "sech":
                self._unary_operation(lambda t: divide(ONE, lg.cosine_h(t)), theta)
            case "csch":
                self._unary_operation(lambda t: divide(ONE, lg.sine_h(t)), theta)
            case "coth":
                self._unary_operation(lg.cotangent_h, theta)
            case _:
                raise ValueError("not a valid hyperbolic trig function")

    # derived operations: inverse trigonometric

    def a_trig(self, op: InvTrig, theta: Operand = None):
        match op:
            case "acos":
                self._unary_operation(lg.arc_cosine, theta)
            case "asin":
                self._unary_operation(lg.arc_sine, theta)
            case "atan":
                self._unary_operation(lg.arc_tan, theta)
            case "asec":
                self._unary_operation(lambda t: lg.arc_cosine(divide(ONE, t)), theta)
            case "acsc":
                self._unary_operation(lambda t: lg.arc_sine(divide(ONE, t)), theta)
            case "acot":
                self._unary_operation(lambda t: lg.arc_tan(divide(ONE, t)), theta)
            case _:
                raise ValueError("not a valid inverse trig function")

    # derived operations: inverse hyperbolic

    def a_trig_h(self, op: InvTrigH, theta: Operand = None):
        match op:
            case "acosh":
                self._unary_operation(lg.arc_cosine_h, theta)
            case "asinh":
                self._unary_operation(lg.arc_sine_h, theta)
            case "atanh":
                self._unary_operation(lg.arc_tan_h, theta)
            case "asech":
                self._unary_operation(lambda t: lg.arc_cosine_h(divide(ONE, t)), theta)
            case "acsch":
                self._unary_operation(lambda t: lg.arc_sine_h(divide(ONE, t)), theta)
            case "acoth":
                self._unary_operation(lambda t: lg.arc_tan_h(divide(ONE, t)), theta)
            case _:
                raise ValueError("not a valid inverse hyperbolic trig function")

    # compute and display
    def compute(self, x: float | None = None):
        return lg.evaluate(self.expression, x)

    def clear(self):
        self._tokens = []

    def display(self, human_readable: bool = False):
        try:
            val = (
                " ".join(self.expression)
                if not human_readable
                else lg.rpn_to_conventional(self.expression)
            )
            print(val)
        except ValueError as e:
            print(e)

    # calculus
    def diff(self, x: float | None = None):
        if x is None:
            self._assign(calculus.differentiate(self.expression))
        else:
            return lg.evaluate(calculus.differentiate(self.expression), x)

    def integrate(self, start: float | None = None, end: float | None = None):
        if start is None and end is None:
            self._assign(calculus.integrate(self.expression))
        elif start is None or end is None:
            raise ValueError("Both start and end need to be defined")
        else:
            result = calculus.integrate(self.expression)
            return lg.evaluate(result, end) - lg.evaluate(result, start)

    def solve(self, guess: float, target: Operand = 0):
        target_tokens = self._operand(target)
        solution = calculus.newtons_formula(self.expression, guess, target_tokens)

        if not cmath.isclose(
            lg.evaluate(target_tokens, solution),
            lg.evaluate(self.expression, solution),
            abs_tol=1e-12,
        ):
            raise ValueError("Unable to solve")
        return solution

    # helpers
    def _activate(self):
        lg.set_keys(self.keys)

    def _press(self, token: str):
        self._tokens.append(token)
        self._auto_display()

    def _assign(self, expression: Tokens):
        self._tokens = expression
        self._auto_display()

    def _auto_display(self):
        if len(self.expression) <= self.display_max:
            self.display()
        else:
            print(len(self.expression), "tokens")

    def _operand(self, value: Operand) -> Tokens:
        match value:
            case None:
                return self.expression
            case Fraction():
                return (
                    lg.fraction(value.numerator, value.denominator)
                    if value.denominator != 1
                    else lg.number(value.numerator)
                )
            case "x":
                return ["x"]
            case str():
                return lg.constant(value)
            case _:
                return lg.number(value)

    def _binary_operation(
        self, op: Callable[[Tokens, Tokens], Tokens], x: Operand, y: Operand
    ):
        self._activate()
        self._assign(op(self._operand(x), self._operand(y)))

    def _unary_operation(self, op: Callable[[Tokens], Tokens], x: Operand):
        self._activate()
        self._assign(op(self._operand(x)))


# =============================================================================
# Implementations
# =============================================================================


class FourKeyCalculator(_Calculator):
    @property
    def keys(self):
        return FOUR

    def minus(self):
        self._press("-")

    def exp(self):
        self._press("exp")

    def ln(self):
        self._press("ln")


class EMLCalculator(_Calculator):
    @property
    def keys(self):
        return EML

    def eml(self):
        self._press("eml")
