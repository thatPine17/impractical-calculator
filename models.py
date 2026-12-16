from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

# =============================================================================
# Types
# =============================================================================


type Operand = Literal["x"] | Constant | Fraction | int | None
type Tokens = list[str]
type Constant = Literal["pi", "i", "e", "phi"]
type Trig = Literal["sin", "cos", "tan", "sec", "csc", "cot"]
type TrigH = Literal["sinh", "cosh", "tanh", "sech", "csch", "coth"]
type InvTrig = Literal["asin", "acos", "atan", "asec", "acsc", "acot"]
type InvTrigH = Literal["asinh", "acosh", "atanh", "asech", "acsch", "acoth"]


class WrapStr(str):
    pass


@dataclass(frozen=True)
class Keys:
    exp: Callable[[Tokens], Tokens]
    ln: Callable[[Tokens], Tokens]
    minus: Callable[[Tokens, Tokens], Tokens]


# =============================================================================
# Key sets
# =============================================================================

FOUR = Keys(
    lambda a: [*a, "exp"],
    lambda a: [*a, "ln"],
    lambda a, b: [*a, *b, "-"],
)

EML = Keys(
    lambda a: [*a, "1", "eml"],
    lambda a: ["1", "1", *a, "eml", "1", "eml", "eml"],
    lambda a, b: ["1", "1", *a, "eml", "1", "eml", "eml", *b, "1", "eml", "eml"],
)
