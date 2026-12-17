from collections.abc import Callable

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
            return _ln_node(One())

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
        a = _mul_nodes(_diff_tree(u), v)
        b = _mul_nodes(u, _diff_tree(v))
        return _add_nodes(a, b)

    if (parts := _as_quotient(node)) is not None:
        u, v = parts
        a = _mul_nodes(_diff_tree(u), v)
        b = _mul_nodes(u, _diff_tree(v))
        return _div_nodes(_minus_nodes(a, b), _mul_nodes(v, v))


# =============================================================================
# Integration
# =============================================================================
def integrate(tokens: Tokens):
    tree = tokens_to_tree(tokens)

    result = _integrate_tree(tree)

    if result is None:
        raise ValueError("Unknown integral")

    return tree_to_tokens(result)


def _integrate_tree(node: Node) -> Node | None:
    # if (d := _diff_by_rule(node)) is not None:
    #     return d

    match node:
        case Var():
            return _div_nodes(_mul_nodes(Var(), Var()), _add_nodes(One(), One()))

        case _ if _is_constant(node):
            return _mul_nodes(node, Var())

        case _ if (u := _as_exp(node)) is not None:
            du = _diff_tree(u)
            if not _is_constant(du):
                return None
            return _div_nodes(_exp_node(u), du)

        # case Ln(u):
        #     du = _diff_tree(u)
        #     return _div_nodes(du, u)

        # case Minus(u, v):
        #     du = _diff_tree(u)
        #     dv = _diff_tree(v)
        #     return _minus_nodes(du, dv)

        # case Eml(u, v):
        #     du = _diff_tree(u)
        #     dv = _diff_tree(v)
        #     return _minus_nodes(_mul_nodes(du, _exp_node(u)), _div_nodes(dv, v))

        case _:
            return None


# =============================================================================
# Building nodes (go through the active key set)
# =============================================================================


def _exp_node(a: Node) -> Node:
    if lg.keys == FOUR:
        return Exp(a)

    return Eml(a, One())


def _ln_node(a: Node) -> Node:
    if lg.keys == FOUR:
        return Ln(a)

    return Eml(One(), Eml(Eml(One(), a), One()))


def _minus_node(a: Node, b: Node) -> Node:
    if lg.keys == FOUR:
        return Minus(a, b)

    return Eml(_ln_node(a), _exp_node(b))


# =============================================================================
# Recognising nodes (either key set)
# =============================================================================


def _as_exp(node: Node):
    match node:
        case Exp(a) | Eml(a, One()):
            return a

        case _:
            return None


def _as_ln(node: Node):
    match node:
        case Ln(a) | Eml(One(), Eml(Eml(One(), a), One())):
            return a

        case _:
            return None


def _as_minus(node: Node):
    match node:
        case Minus(a, b):
            return a, b

        case Eml(a, b):
            if (x := _as_ln(a)) and (y := _as_exp(b)):
                return x, y

        case _:
            return None


def _is_zero(node: Node):
    return isinstance(_as_ln(node), One)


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


# =============================================================================
# Arithmetic on nodes (simplifies as it builds)
# =============================================================================


def _op_nodes(op: Callable[[Tokens, Tokens], Tokens], a: Node, b: Node):
    tokens_a = tree_to_tokens(a)
    tokens_b = tree_to_tokens(b)
    return tokens_to_tree(op(tokens_a, tokens_b))


def _add_nodes(a: Node, b: Node) -> Node:
    if _is_zero(a):
        return b
    if _is_zero(b):
        return a
    return _op_nodes(lg.add, a, b)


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

    if a == One():
        return b
    if b == One():
        return a

    return _op_nodes(lg.multiply, a, b)


def _div_nodes(a: Node, b: Node) -> Node:
    if _is_zero(a):
        return _ln_node(One())

    return _op_nodes(lg.divide, a, b)
