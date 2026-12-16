# impractical-calculator

Scientific calculator built from a minimal key set, after the Numberphile video
[A Two-Button Scientific Calculator](https://www.youtube.com/watch?v=LxVW3b8jVdE)
and the paper
[All elementary functions from a single binary operator](https://arxiv.org/abs/2603.21852)
(Odrzywołek, 2026). Both calculators are RPN:

- four-key: `1`, `exp`, `ln`, `-`
- two-key: `1`, `eml(x, y) = exp(x) - ln(y)`

The paper has been criticised for relying on the principal branch of the complex
logarithm, so some of its identities only hold for a limited range of values
([Lozano-Robledo](https://youtu.be/iAjWqH8vx48),
[dzfrias](https://dzfrias.dev/blog/eml)). The author's reply is in section 2.2 of
[arXiv 2609.11210](https://arxiv.org/abs/2609.11210). This project only takes real
operands, see Limits.

## Usage

```python
from calculators import EMLCalculator, FourKeyCalculator

calc = FourKeyCalculator()
calc.one()        # prints: 1
calc.exp()        # prints: 1 exp
calc.display(True)  # prints: e^(1)
calc.compute()    # 2.718281828459045

calc.clear()
calc.add(2, 3)    # prints the expression, 21 tokens
calc.compute()    # 5.0

two = EMLCalculator()
two.add(2, 3)     # 105 tokens, only "1" and "eml"
two.compute()     # 5.0
```

Needs Python 3.12 or newer, no other packages.

`python -i repl.py` opens a session with `four` (four-key), `two` (two-key),
`Fraction` and the `logic` module (as `lg`) ready.

`display()` prints the expression after every key press or operation.
`display(True)` prints it in conventional notation instead (`e^(ln(1) - 1)`),
or `Incomplete Expression` if the tokens don't form one expression.
Operands are an `int`, a `Fraction`, a constant (`"e"`, `"i"`, `"pi"`,
`"phi"`) or `None`, which means the current expression.

A session in `python -i repl.py`:

```text
>>> two.one()
1
>>> two.one()
1 1
>>> two.eml()
1 1 eml
>>> two.display(True)
eml(1, 1)
>>> two.compute()
2.718281828459045
```

## Supported

| Kind | Methods |
|---|---|
| Keys (four-key) | `one`, `exp`, `ln`, `minus` |
| Keys (two-key) | `one`, `eml` |
| Arithmetic | `add`, `subtract`, `times`, `divide`, `pow`, `log_n` |
| Algebraic | `neg`, `half`, `inv`, `sqr`, `sqrt`, `abs`, `max`, `min`, `avg`, `hypot` |
| Trig | `trig("sin" \| "cos" \| "tan" \| "sec" \| "csc" \| "cot", x)` |
| Hyperbolic | `trig_h("sinh" \| "cosh" \| "tanh" \| "sech" \| "csch" \| "coth", x)` |
| Inverse trig | `a_trig("asin" \| "acos" \| "atan" \| "asec" \| "acsc" \| "acot", x)` |
| Inverse hyperbolic | `a_trig_h("asinh" \| "acosh" \| "atanh" \| "asech" \| "acsch" \| "acoth", x)` |
| Other | `sigmoid`, `compute`, `clear`, `display` |

## How it works

- An expression is a list of RPN tokens, evaluated on a stack. `tree.py` turns
  tokens into a tree (`tokens_to_tree`) and back (`tree_to_tokens`). Both are
  iterative, because two-key trees are deeper than Python's recursion limit.
- Derivations are pure functions on token lists (`add`, `multiply`,
  `power`, ...) over three primitives: `exp`, `ln`, `minus`.
- A `Keys` set defines the primitives. `FOUR` emits its tokens directly.
  `EML` uses the following identities:

  ```
  exp(x)      = eml(x, 1)
  ln(x)       = eml(1, eml(eml(1, x), 1))
  minus(x, y) = eml(ln(x), exp(y))
  ```

- The rest follows from those: `x * y = exp(ln x + ln y)`,
  `x ^ y = exp(y * ln x)`, trig from Euler's formula, inverse trig by solving
  for `e^(i*theta)`.
- Both calculators share a base class and differ only in their `Keys`.
- Evaluation uses `cmath`. Intermediate values can be complex or infinite. A
  final result with an imaginary part raises `ValueError`; `inf` and `nan` are
  returned as they are.
- The math was derived by me, then checked and verified against the paper's
  derivations.

## Limits

- Results carry floating-point rounding error, so compare with a tolerance.
- On the two-key calculator, subtracting a number above about 709 raises
  `OverflowError`, because `minus(x, y) = eml(ln x, exp y)` computes `exp(y)`.
  That also means integers below -709 can't be built, and `tanh` and `coth`
  overflow past |x| of about 354. The four-key calculator only overflows when
  `exp` does.
- An integer `n` costs O(n) tokens. The two-key version is about 5x longer than
  the four-key one (`add(2, 3)`: 21 vs 105 tokens, `sin(1)`: 87 vs 423).
- `ln(0)` is `-inf`, and zeros keep their sign, which picks the branch of `ln`.
  Non-finite results are returned as they are: `1/0` is `inf`, `0/0` and `0^0`
  are `nan`, `inv(0)` is `inf`. `0^-1` raises `math domain error`.
- `neg(1)` on the two-key calculator passes through `ln(0) = -inf` and
  `exp(-inf) = 0`. That works in floating point, and the paper relies on it,
  but in strict maths `ln(0)` is undefined.
- The principal branch is used throughout. `asin` and `acos` raise for
  `|x| > 1`, and `tan` raises within rounding distance of pi/2.
  `acot(x)` is `atan(1/x)`.
- `asinh` of large negative numbers loses digits (about 1e-11 relative at
  -100), because `ln(x + sqrt(x^2 + 1))` subtracts nearly equal numbers.
- `atanh(-1)` and `acoth(-1)` return `+inf` instead of `-inf` on the two-key
  calculator. The four-key one is correct.
- On the two-key calculator, `x - y` is really `x - ln(exp(y))`, and that only
  equals `x - y` when the imaginary part of `y` is between -pi and pi. Outside
  that range the answer is off by a multiple of 2*pi*i. Real numbers never hit
  this, but trig does, so the derivations avoid subtracting large imaginary
  values (`atan` uses `i +- x`, not `1 +- ix`). No real input I tried leaves
  that range, but that is from testing, not a proof. The paper only claims
  real inputs and real results, so complex operands are not supported.
- Derivations read a module-level active key set (`logic.keys`), set by each
  calculator through `set_keys` when it builds or reads an expression. Calling
  a `logic` function directly uses whichever calculator ran last.

## Structure

```
models.py        types, Keys, the FOUR and EML key sets
tree.py          expression tree (One, Exp, Ln, Minus, Eml), tokens <-> tree
util.py          safe_pop, shared by the evaluator, parser and tree
logic.py         active key set, derivations, evaluator
calculators.py   FourKeyCalculator, EMLCalculator
repl.py          interactive session with both calculators ready
```
