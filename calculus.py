import cmath
from collections.abc import Callable
from itertools import product

import logic as lg
from models import FOUR, Tokens
from tree import (
    Eml,
    Exp,
    Ln,
    Minus,
    Node,
    One,
    Var,
    tokens_to_tree,
    tree_to_tokens,
)

# =============================================================================
# Differentiation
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
            return _zero()

        case Exp(u):
            du = _diff_tree(u)
            return _mul_nodes(du, _exp_node(u))

        case Ln(u):
            du = _diff_tree(u)
            return _div_nodes(du, u)

        case _ if (parts := _as_minus(node)) is not None:
            u, v = parts
            du = _diff_tree(u)
            dv = _diff_tree(v)
            return _minus_nodes(du, dv)

        case Eml(u, v):
            du = _diff_tree(u)
            dv = _diff_tree(v)

            return _minus_nodes(_mul_nodes(du, _exp_node(u)), _div_nodes(dv, v))

        case _:
            raise ValueError(f"unknown node: {node}")


def _diff_by_rule(node: Node):
    if (parts := _as_product(node)) is not None:
        u, v = parts
        du_v = _mul_nodes(_diff_tree(u), v)
        u_dv = _mul_nodes(u, _diff_tree(v))
        return _add_nodes(du_v, u_dv)

    if (parts := _as_quotient(node)) is not None:
        u, v = parts
        du_v = _mul_nodes(_diff_tree(u), v)
        u_dv = _mul_nodes(u, _diff_tree(v))
        return _div_nodes(_minus_nodes(du_v, u_dv), _mul_nodes(v, v))

    return None


# =============================================================================
# Integration
# =============================================================================

DEPTH_LIMIT = 5


def integrate(tokens: Tokens):
    tree = tokens_to_tree(tokens)

    result = _integrate_tree(tree)

    if result is None:
        raise ValueError("Unknown integral")

    return tree_to_tokens(result)


def _integrate_tree(node: Node):
    if (result := _integrate_rules(node)) is not None:
        return result

    if (exp_sum := _as_sum_exps(node)) is None:
        return None

    total = _zero()
    for c, p in exp_sum:
        new_node = _mul_nodes(c, _exp_node(p))
        if node == new_node:
            return None
        if (result := _integrate_rules(new_node)) is None:
            return None
        total = _add_nodes(total, result)

    return total


def _integrate_rules(node: Node, *, depth: int = 0) -> Node | None:
    # if (d := _diff_by_rule(node)) is not None:
    #     return d

    match node:
        case Var():
            return _div_nodes(_mul_nodes(Var(), Var()), _add_nodes(One(), One()))

        # constant
        case _ if _is_constant(node):
            return _mul_nodes(node, Var())

        # constant * variable
        case _ if (parts := _as_constant_multiple(node)) is not None:
            constant, u = parts
            iu = _integrate_rules(u, depth=depth)
            return _mul_nodes(constant, iu) if iu is not None else None

        case _ if (parts := _as_power_x(node)) is not None:
            c, p = parts
            if _count_nodes(p) == -1:
                return _mul_nodes(c, _ln_node(Var()))
            n_plus_one = _add_nodes(p, One())

            return _mul_nodes(
                c,
                _div_nodes(
                    _exp_node(_mul_nodes(n_plus_one, _ln_node(Var()))), n_plus_one
                ),
            )

        # variable * variable
        case _ if (parts := _as_product(node)) is not None:
            # u-substitution
            for outer, v in (parts, parts[::-1]):
                if (quotient := _as_quotient(outer)) and quotient[0] == One():
                    u = quotient[1]
                elif (u := _as_exp(outer)) is None and (u := _as_ln(outer)) is None:
                    continue

                du = _diff_tree(u)

                ratio = _as_constant_ratio(v, du)

                if ratio:
                    u_sub = _replace_nodes(outer, u, Var())
                    i_u_sub = _integrate_rules(u_sub, depth=depth)
                    if i_u_sub is None:
                        continue

                    return _mul_nodes(ratio, _replace_nodes(i_u_sub, Var(), u))

            # by parts
            if depth > DEPTH_LIMIT:
                return None
            for u, dv in (parts, parts[::-1]):
                if _is_loopy(u):
                    continue
                v = _integrate_rules(dv, depth=depth + 1)
                if v is None:
                    continue

                du = _diff_tree(u)
                idu_v = _integrate_rules(_mul_nodes(du, v), depth=depth + 1)
                if idu_v is None:
                    continue
                return _minus_nodes(_mul_nodes(u, v), idu_v)
            return None

        # 1/x
        case _ if (parts := _as_quotient(node)) is not None:
            u, v = parts
            if u == One():
                dv = _diff_tree(v)
                if _is_zero(dv):
                    return _mul_nodes(node, Var())
                if _is_constant(dv) and not _might_be_zero(dv):
                    return _div_nodes(_ln_node(v), dv)
            else:
                return _integrate_rules(
                    _mul_nodes(u, _div_nodes(One(), v)), depth=depth
                )

            return None

        # e^(linear variable)
        case _ if (u := _as_exp(node)) is not None:
            du = _diff_tree(u)
            if not _is_constant(du) or _might_be_zero(du):
                return None
            if _is_zero(du):
                return _mul_nodes(node, Var())
            return _div_nodes(_exp_node(u), du)

        # ln(linear variable)
        case _ if (u := _as_ln(node)) is not None:
            du = _diff_tree(u)
            if not _is_constant(du) or _might_be_zero(du):
                return None
            if _is_zero(du):
                return _mul_nodes(node, Var())
            return _div_nodes(_minus_nodes(_mul_nodes(u, _ln_node(u)), u), du)

        # any - any
        case _ if (parts := _as_minus(node)) is not None:
            u, v = parts
            iu = _integrate_rules(u, depth=depth)
            iv = _integrate_rules(v, depth=depth)
            if iu is None or iv is None:
                return None
            return _minus_nodes(iu, iv)

        case Eml(u, v):
            iu = _integrate_rules(_exp_node(u), depth=depth)
            iv = _integrate_rules(_ln_node(v), depth=depth)
            if iu and iv:
                return _minus_nodes(iu, iv)
            return None

        case _:
            return None


def _replace_nodes(node: Node, a: Node, b: Node):
    if node == a:
        return b
    if not (children := node.children):
        return node

    new_children: list[Node] = []
    for child in children:
        new_children.append(_replace_nodes(child, a, b))
    return type(node)(*new_children)


# =============================================================================
# Solving
# =============================================================================

NEWTON_ITERATIONS = 50


def newtons_formula(tokens: Tokens, guess: float, target: Tokens):
    """x_next = x - fx/f'x"""
    x_next = None
    expression = lg.minus(tokens, target)
    diff = differentiate(expression)
    for _ in range(NEWTON_ITERATIONS):
        x_prev = guess if x_next is None else x_next
        dx = lg.evaluate(diff, x_prev)
        if dx == 0:
            raise ValueError(f"Slope is 0 at x = {x_prev}, try a different guess")
        fx = lg.evaluate(expression, x_prev)
        x_next = x_prev - fx / dx
        if cmath.isclose(x_prev, x_next, abs_tol=1e-12):
            break
    else:
        raise ValueError("Unable to solve")

    return x_next


# =============================================================================
# Building nodes (go through the active key set)
# =============================================================================


def _zero():
    return _ln_node(One())


def _exp_node(u: Node) -> Node:
    if lg.keys == FOUR:
        return Exp(u)

    return Eml(u, One())


def _ln_node(u: Node) -> Node:
    if lg.keys == FOUR:
        return Ln(u)

    return Eml(One(), Eml(Eml(One(), u), One()))


def _minus_node(u: Node, v: Node) -> Node:
    if lg.keys == FOUR:
        return Minus(u, v)

    return Eml(_ln_node(u), _exp_node(v))


# =============================================================================
# Recognising primitives (either key set)
# =============================================================================


def _as_exp(node: Node):
    match node:
        case Exp(u) | Eml(u, One()):
            return u

        case _:
            return None


def _as_ln(node: Node):
    match node:
        case Ln(u) | Eml(One(), Eml(Eml(One(), u), One())):
            return u

        case _:
            return None


def _as_minus(node: Node):
    match node:
        case Minus(u, v):
            return u, v

        case Eml(ln_u, exp_v):
            if (u := _as_ln(ln_u)) and (v := _as_exp(exp_v)):
                return u, v
            return None

        case _:
            return None


# =============================================================================
# Recognising products and quotients
# =============================================================================


def _as_product(node: Node):
    """a product is e^(lnu + lnv) but here it is written as e^(lnu - (ln1 - lnv))"""
    # (lnu - (ln1 - lnv)
    if (power := _as_exp(node)) is None:
        return None

    # (lnu), (ln1 - lnv)
    if (parts := _as_minus(power)) is None:
        return None

    ln_u, negative = parts
    # u, (ln1 - lnv)
    if (u := _as_ln(ln_u)) is None:
        return None

    # u, ln1, lnv
    if (parts := _as_minus(negative)) is None:
        return None

    zero, ln_v = parts
    # u, v
    if _is_zero(zero) and (v := _as_ln(ln_v)):
        return u, v

    return None


def _as_quotient(node: Node):
    if (power := _as_exp(node)) is None:
        return None

    if (parts := _as_minus(power)) is None:
        return None

    ln_u, ln_v = parts
    if (u := _as_ln(ln_u)) and (v := _as_ln(ln_v)):
        return u, v

    return None


def _as_sum_exps(node: Node) -> list[tuple[Node, Node]] | None:
    if _is_constant(node) or isinstance(node, Var):
        return [(node, _zero())]

    if parts := _as_minus(node):
        op = "sub"
    elif parts := _as_product(node):
        op = "prod"
    elif parts := _as_quotient(node):
        op = "quot"
    elif u := _as_exp(node):
        return [(One(), u)]
    else:
        return None

    a, b = parts
    sum_a = _as_sum_exps(a)
    sum_b = _as_sum_exps(b)

    if sum_a is None or sum_b is None:
        return None

    if op == "sub":
        result = sum_a + [(_minus_nodes(_zero(), c), p) for c, p in sum_b]
        return [pair for pair in result if not _is_zero(pair[0])]
    if op == "prod":
        return [
            (_mul_nodes(n1, n2), _add_nodes(p1, p2))
            for (n1, p1), (n2, p2) in product(sum_a, sum_b)
        ]
    if op == "quot" and len(sum_b) == 1:
        n, m = sum_b[0]
        return [(_div_nodes(c, n), _minus_nodes(p, m)) for c, p in sum_a]

    return None


def _as_power_x(node: Node) -> tuple[Node, Node] | None:
    if (power := _as_exp(node)) is not None and (
        parts := _as_product(power)
    ) is not None:
        for c, ln_x in (parts, parts[::-1]):
            if _is_constant(c) and _as_ln(ln_x) == Var():
                return One(), c

    match node:
        case Var():
            return One(), One()
        case _ if _is_constant(node):
            return node, _zero()

        case _:
            if parts := _as_product(node):
                op = "prod"
            elif parts := _as_quotient(node):
                op = "quot"
            else:
                return None

            a, b = _as_power_x(parts[0]), _as_power_x(parts[1])

            if a is None or b is None:
                return None

            c_a, n_a = a
            c_b, n_b = b

            if op == "prod":
                return _mul_nodes(c_a, c_b), _add_nodes(n_a, n_b)
            elif op == "quot":
                return _div_nodes(c_a, c_b), _minus_nodes(n_a, n_b)


# =============================================================================
# Constants and zeros
# =============================================================================


def _is_constant(node: Node) -> bool:
    match node:
        case One():
            return True
        case Var():
            return False
        case Ln(u) | Exp(u):
            return _is_constant(u)
        case Eml(u, v) | Minus(u, v):
            return _is_constant(u) and _is_constant(v)
        case _:
            return False


def _is_loopy(node: Node) -> bool:
    match node:
        case _ if (parts := _as_product(node)) or (parts := _as_quotient(node)):
            u, v = parts
            return _is_loopy(u) or _is_loopy(v)
        case _ if _as_exp(node):
            return True
        case _:
            return False


def _count_nodes(node: Node) -> int | None:
    match node:
        case One():
            return 1

        case _ if _as_ln(node) == One():
            return 0

        case _ if (parts := _as_minus(node)) is not None:
            u, v = parts
            count_u = _count_nodes(u)
            count_v = _count_nodes(v)
            if count_u is None or count_v is None:
                return None
            return count_u - count_v

        case _:
            return None


def _is_zero(node: Node):
    return _count_nodes(node) == 0


def _might_be_zero(node: Node) -> bool:
    """Only meaningful after _is_zero says no: could this constant still be a
    cancellation we can't see, like i - i? Only a minus of two uncountable
    things can be."""
    if parts := _as_minus(node):
        left, right = parts
        return _count_nodes(left) is None and _count_nodes(right) is None

    return False


# =============================================================================
# Constant multiples
# =============================================================================


def _as_constant_multiple(node: Node):
    if (parts := _as_product(node)) is not None:
        u, v = parts
        if _is_constant(u):
            return u, v
        if _is_constant(v):
            return v, u
    if (parts := _as_quotient(node)) is not None:
        u, v = parts
        if _is_constant(v):
            return _div_nodes(One(), v), u

    return None  # none are constants


def _split_node(node: Node) -> tuple[Node, Node]:
    if (parts := _as_constant_multiple(node)) is not None:
        return parts

    if (parts := _as_minus(node)) is not None:
        u, v = parts
        coeff_v, term_v = _split_node(v)
        coeff_u, term_u = (_zero(), term_v) if _is_zero(u) else _split_node(u)
        if term_u == term_v:
            return _minus_nodes(coeff_u, coeff_v), term_u
    return (One(), node)


def _as_constant_ratio(u: Node, v: Node):
    coeff_u, term_u = _split_node(u)
    coeff_v, term_v = _split_node(v)
    if term_u != term_v:
        return None
    return _div_nodes(coeff_u, coeff_v)


# =============================================================================
# Arithmetic on nodes (simplifies as it builds)
# =============================================================================


def _op_nodes(op: Callable[[Tokens, Tokens], Tokens], u: Node, v: Node):
    tokens_u = tree_to_tokens(u)
    tokens_v = tree_to_tokens(v)
    return tokens_to_tree(op(tokens_u, tokens_v))


def _add_nodes(u: Node, v: Node) -> Node:
    if _is_zero(u):
        return v
    if _is_zero(v):
        return u
    return _op_nodes(lg.add, u, v)


def _minus_nodes(u: Node, v: Node) -> Node:
    if _is_zero(v):
        return u

    if _is_zero(u) and (parts := _as_minus(v)):
        zero, negated = parts
        if _is_zero(zero):
            return negated

    return _minus_node(u, v)


def _mul_nodes(u: Node, v: Node) -> Node:
    if _is_zero(u) or _is_zero(v):
        return _zero()

    if u == One():
        return v
    if v == One():
        return u

    return _op_nodes(lg.multiply, u, v)


def _div_nodes(u: Node, v: Node) -> Node:
    if _is_zero(u):
        return _zero()

    return _op_nodes(lg.divide, u, v)
