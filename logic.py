import cmath

from models import *
from tree import *
from tree import Eml, Minus
from util import safe_pop

# =============================================================================
# State
# =============================================================================

keys: Keys = FOUR


def set_keys(new_keys: Keys):
    global keys
    keys = new_keys


# =============================================================================
# Primitives (go through the active key set)
# =============================================================================

ONE = ["1"]


def minus(a: Tokens, b: Tokens):
    return keys.minus(a, b)


def _exp(a: Tokens):
    return keys.exp(a)


def _ln(a: Tokens):
    return keys.ln(a)


def zero():
    return _ln(ONE)


# =============================================================================
# Primitive Nodes (go through the active key set)
# =============================================================================


def _minus_node(a: Node, b: Node) -> Node:
    if keys == FOUR:
        return Minus(a, b)

    return Eml(_ln_node(a), _exp_node(b))


def _exp_node(a: Node) -> Node:
    if keys == FOUR:
        return Exp(a)

    return Eml(a, One())


def _ln_node(a: Node) -> Node:
    if keys == FOUR:
        return Ln(a)

    return Eml(One(), Eml(Eml(One(), a), One()))


def _as_minus(node: Node):
    match node:
        case Minus(a, b):
            return a, b

        case Eml(a, b):
            if (x := _as_ln(a)) and (y := _as_exp(b)):
                return x, y

        case _:
            return None


def _as_ln(node: Node):
    match node:
        case Ln(a) | Eml(One(), Eml(Eml(One(), a), One())):
            return a

        case _:
            return None


def _as_exp(node: Node):
    match node:
        case Exp(a) | Eml(a, One()):
            return a

        case _:
            return None


# =============================================================================
# Evaluation
# =============================================================================


def evaluate(tokens: Tokens, var: float | None = None):
    stack: list[complex] = []
    for token in tokens:
        match token:
            case "x":
                if var is None:
                    raise ValueError(
                        "a variable was used, you need to substitute it in"
                    )
                stack.append(var)

            case "1":
                stack.append(1.0)
            case "exp":
                stack.append(_safe_exp(safe_pop(stack)))
            case "ln":
                stack.append(_safe_ln(safe_pop(stack)))
            case "-":
                right = safe_pop(stack)
                left = safe_pop(stack)
                stack.append(left - right)
            case "eml":
                y = safe_pop(stack)
                x = safe_pop(stack)
                stack.append(_safe_exp(x) - _safe_ln(y))
            case _:
                raise ValueError(f"unknown token: {token}")

    if len(stack) != 1:
        raise ValueError("incomplete expression")

    z = stack[0]
    if not cmath.isfinite(z) or cmath.isclose(z, z.real, abs_tol=1e-9):
        return z.real
    else:
        raise ValueError("result is complex!!!!!")


def _safe_ln(z: complex) -> complex:
    if z == 0:
        return complex(-cmath.inf, cmath.phase(z))
    return cmath.log(z)


def _safe_exp(z: complex) -> complex:
    result = cmath.exp(z)
    if cmath.isclose(result.imag, 0, abs_tol=1e-12):
        result = complex(result.real, 0)
    return result


# =============================================================================
# Parsing
# =============================================================================


def rpn_to_conventional(tokens: Tokens) -> str:
    stack: list[WrapStr | str] = []

    for token in tokens:
        match token:
            case "x":
                stack.append("x")

            case "1":
                stack.append("1")

            case "exp":
                stack.append(f"e^({safe_pop(stack)})")

            case "ln":
                stack.append(f"ln({safe_pop(stack)})")

            case "-":
                right = safe_pop(stack)
                left: str = safe_pop(stack)
                right_str: str = f"({right})" if isinstance(right, WrapStr) else right
                stack.append(WrapStr(f"{left} - {right_str}"))

            case "eml":
                y: str = safe_pop(stack)
                x: str = safe_pop(stack)
                stack.append(f"eml({x}, {y})")

            case _:
                raise ValueError(f"unknown token: {token}")

    if len(stack) != 1:
        raise ValueError("Incomplete expression")

    return stack[0]


# =============================================================================
# Arithmetic Helpers
# =============================================================================


def neg(a: Tokens):
    return minus(zero(), a)


def add(a: Tokens, b: Tokens):
    return minus(a, neg(b))


def _plus_one(tokens: Tokens):
    return add(tokens, ONE)


def _plus_n(n: int, tokens: Tokens):
    for _ in range(n):
        tokens = _plus_one(tokens)

    return tokens


# =============================================================================
# Arithmetic
# =============================================================================


def multiply(a: Tokens, b: Tokens):
    return _exp(add(_ln(a), _ln(b)))


def divide(a: Tokens, b: Tokens):
    return _exp(minus(_ln(a), _ln(b)))


def power(a: Tokens, b: Tokens):
    return _exp(multiply(b, _ln(a)))


def sqr(a: Tokens):
    return power(a, number(2))


def sqrt(a: Tokens):
    return power(a, fraction(1, 2))


def log_n(a: Tokens, b: Tokens):
    return divide(_ln(a), _ln(b))


def abs_val(a: Tokens):
    return power(power(a, number(2)), fraction(1, 2))


# =============================================================================
# Arithmetic : Extra
# =============================================================================


def avg(a: Tokens, b: Tokens):
    return divide(add(a, b), number(2))


def _midpoint_pair(a: Tokens, b: Tokens):
    m = avg(a, b)
    d = abs_val(minus(a, m))
    return m, d


def max_val(a: Tokens, b: Tokens):
    return add(*_midpoint_pair(a, b))


def min_val(a: Tokens, b: Tokens):
    return minus(*_midpoint_pair(a, b))


def hypot(a: Tokens, b: Tokens):
    return sqrt(add(sqr(a), sqr(b)))


def sigmoid(a: Tokens):
    return divide(ONE, add(ONE, _exp(neg(a))))


# =============================================================================
# Numbers and constants
# =============================================================================


def number(n: int):
    if n == 0:
        return zero()
    m = abs(n) - 1
    return _plus_n(m, ONE) if n >= 0 else neg(_plus_n(m, ONE))


def fraction(n: int, m: int):
    return divide(number(n), number(m))


def constant(value: Constant) -> list[str]:
    match value:
        case "e":
            return _exp(ONE)
        case "i":
            return _exp(divide(_ln(neg(ONE)), number(2)))
        case "pi":
            return divide(_ln(neg(ONE)), constant("i"))
        case "phi":
            return divide(add(ONE, sqrt(number(5))), number(2))
        case _:
            raise ValueError("not a valid constant")


# =============================================================================
# Trigonometric
# =============================================================================


# _euler(add(θ, θ)) may save more than 2*θ
def _euler(theta: Tokens):
    return _exp(multiply(constant("i"), theta))


def _euler_pair(theta: Tokens):
    pos_val = _euler(theta)
    neg_val = _euler(neg(theta))
    return pos_val, neg_val


# (e^ix + e^-ix)/2
def cosine(theta: Tokens):
    return divide(add(*_euler_pair(theta)), number(2))


# (e^ix - e^-ix)/2i
def sine(theta: Tokens) -> Tokens:
    return divide(minus(*_euler_pair(theta)), multiply(number(2), constant("i")))


# (i) * (1 - u^2)/(u^2 + 1) -> u = e^ix
# i * (2/(1 + u^2) - 1)
def tangent(theta: Tokens) -> Tokens:
    z = _euler(multiply(number(2), theta))
    return multiply(constant("i"), minus(divide(number(2), add(z, ONE)), ONE))


# (i) * (1 + u^2)/(u^2 - 1) -> u = e^ix
# -i * (2/(1 - u^2) - 1)
# i * (2/(u^2 - 1) + 1)
def cotangent(theta: Tokens) -> Tokens:
    z = _euler(multiply(number(2), theta))
    return multiply(constant("i"), add(divide(number(2), minus(z, ONE)), ONE))


# =============================================================================
# Inverse Trigonometric
# =============================================================================


# ln(i*x + sqrt(1 - x²)) / i
# ln(i*x + sqrt((1 - x)(1 + x))) / i
def arc_sine(theta: Tokens):
    return divide(
        _ln(
            add(
                multiply(constant("i"), theta),
                sqrt(multiply(minus(ONE, theta), add(ONE, theta))),
            )
        ),
        constant("i"),
    )


# ln(x + sqrt(x² - 1)) / i
# pi/2 - arc_sine(x)
def arc_cosine(theta: Tokens):
    return minus(divide(constant("pi"), number(2)), arc_sine(theta))


# ln((1 + i*x) / (1 - i*x)) / (2i)
# ln(2/(1 - i*x) - 1) / (2i)
# ln(2i/(i + x) - 1) / 2i
def arc_tan(theta: Tokens):
    return divide(
        _ln(
            minus(
                divide(
                    multiply(number(2), constant("i")),
                    add(constant("i"), theta),
                ),
                ONE,
            )
        ),
        multiply(number(2), constant("i")),
    )


# =============================================================================
# Hyperbolic
# =============================================================================


# (e^x + e^-x)/2
def cosine_h(theta: Tokens):
    return divide(
        add(_exp(theta), _exp(neg(theta))),
        number(2),
    )


# (e^x - e^-x)/2
def sine_h(theta: Tokens):
    return divide(
        minus(_exp(theta), _exp(neg(theta))),
        number(2),
    )


# (u^2 - 1)/(u^2 + 1) -> u = e^x
# 1 - 2/(1 + u^2)
def tangent_h(theta: Tokens) -> Tokens:
    z = _exp(multiply(number(2), theta))
    return minus(ONE, divide(number(2), add(z, ONE)))


# (1 + u^2)/(u^2 - 1) -> u = e^x
# 1 + 2/(u^2 - 1)
def cotangent_h(theta: Tokens) -> Tokens:
    z = _exp(multiply(number(2), theta))
    return add(ONE, divide(number(2), minus(z, ONE)))


# =============================================================================
# Inverse Hyperbolic
# =============================================================================


# ln(x + sqrt(x² + 1))
def arc_sine_h(theta: Tokens):
    return _ln(add(theta, sqrt(add(sqr(theta), ONE))))


# ln(x + sqrt(x² - 1))
def arc_cosine_h(theta: Tokens):
    return _ln(add(theta, sqrt(minus(sqr(theta), ONE))))


# breaks in EML for +- 1
# ln((1 + x) / (1 - x)) / 2
def arc_tan_h(theta: Tokens):
    return divide(
        _ln(
            divide(
                add(ONE, theta),
                minus(ONE, theta),
            )
        ),
        number(2),
    )


# =============================================================================
# Calculus
# =============================================================================


def differentiate(tokens: Tokens):
    tree = tokens_to_tree(tokens)

    diff = _diff_tree(tree)

    return tree_to_tokens(diff)


def _diff_tree(node: Node) -> Node:
    if (d := _diff_by_rule(node)) is not None:
        return d

    match node:
        case Var():
            return One()

        case One():
            return _ln_node(One())

        case Exp(u):
            du = _diff_tree(u)
            return _mul_nodes(du, _exp_node(u))

        case Ln(u):
            du = _diff_tree(u)
            return _div_nodes(du, u)

        case Minus(u, v):
            du = _diff_tree(u)
            dv = _diff_tree(v)
            return _minus_nodes(du, dv)

        case Eml(u, v):
            du = _diff_tree(u)
            dv = _diff_tree(v)
            return _minus_nodes(_mul_nodes(du, _exp_node(u)), _div_nodes(dv, v))

        case _:
            raise ValueError(f"unknown node: {node}")


def _op_nodes(op: Callable[[Tokens, Tokens], Tokens], a: Node, b: Node):
    tokens_a = tree_to_tokens(a)
    tokens_b = tree_to_tokens(b)
    return tokens_to_tree(op(tokens_a, tokens_b))


def _add_nodes(a: Node, b: Node) -> Node:
    if _is_zero(a):
        return b
    if _is_zero(b):
        return a
    return _op_nodes(add, a, b)


def _minus_nodes(a: Node, b: Node) -> Node:
    if _is_zero(b):
        return a

    if _is_zero(a) and (parts := _as_minus(b)):
        c, d = parts
        if _is_zero(c):
            return d

    return _minus_node(a, b)


def _mul_nodes(a: Node, b: Node) -> Node:
    if _is_zero(a) or _is_zero(b):
        return _ln_node(One())

    return _op_nodes(multiply, a, b)


def _div_nodes(a: Node, b: Node) -> Node:
    if _is_zero(a):
        return _ln_node(One())
    return _op_nodes(divide, a, b)


def _diff_by_rule(node: Node):
    if (parts := _as_product(node)) is not None:
        u, v = parts
        a = _mul_nodes(_diff_tree(u), v)
        b = _mul_nodes(u, _diff_tree(v))
        return _add_nodes(a, b)

    if (parts := _as_quotient(node)) is not None:
        u, v = parts
        a = _mul_nodes(_diff_tree(u), v)
        b = _mul_nodes(u, _diff_tree(v))
        return _div_nodes(_minus_nodes(a, b), _mul_nodes(v, v))


def _as_product(node: Node):
    if (root := _as_exp(node)) is None:
        return None

    if (parts := _as_minus(root)) is None:
        return None

    left, right = parts
    if (u := _as_ln(left)) is None:
        return None

    if (parts := _as_minus(right)) is None:
        return None

    left, right = parts

    if _is_zero(left) and (v := _as_ln(right)):
        return u, v


def _as_quotient(node: Node):
    if (root := _as_exp(node)) is None:
        return None

    if (parts := _as_minus(root)) is None:
        return None

    left, right = parts
    if (u := _as_ln(left)) and (v := _as_ln(right)):
        return u, v


def _is_zero(node: Node):
    return isinstance(_as_ln(node), One)
