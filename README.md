# impractical-calculator

Scientific calculator built from a minimal key set, after the Numberphile video
[A Two-Button Scientific Calculator](https://www.youtube.com/watch?v=LxVW3b8jVdE)
and the paper
[All elementary functions from a single binary operator](https://arxiv.org/abs/2603.21852)
(Odrzywołek, 2026). Both calculators are RPN:

- four-key: `1`, `exp`, `ln`, `-`
- two-key: `1`, `eml(x, y) = exp(x) - ln(y)`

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

Python 3.12 or newer, standard library only.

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

- An expression is a list of RPN tokens, evaluated on a stack.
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
- Evaluation uses `cmath`. Intermediate values may be complex, a complex final
  result raises `ValueError`.
- The math was derived by me, then checked and verified against the paper's
  derivations.

## Limits

- Floating point: results carry rounding error, compare with a tolerance.
- Overflow: the two-key `minus(x, y) = eml(ln x, exp y)` evaluates `exp(y)`,
  so subtracting a number above ~709 (`ln` of the largest float) raises
  `OverflowError`. This also means integers below -709 cannot be built, and
  `tanh`/`coth` (which use `e^(2x)`) overflow past |x| of about 354. The
  four-key calculator only overflows when `exp` does.
- Length: an integer `n` costs O(n) tokens. The two-key version is about 5x
  longer than the four-key one (`add(2, 3)`: 21 vs 105 tokens, `sin(1)`:
  87 vs 423).
- `ln(0) = -inf`. Zeros keep their sign, which selects the branch of `ln`.
  Non-finite results are returned as is: `1/0 = inf`, `0/0 = nan`,
  `0^0 = nan`, `inv(0) = inf`. `0^-1` raises `math domain error`.
- Principal branch throughout. `asin` and `acos` raise for `|x| > 1`, `tan`
  raises within rounding distance of pi/2. `acot(x) = atan(1/x)`.
- Precision: `asinh` of large negative numbers loses digits (about 1e-11
  relative at -100), because `ln(x + sqrt(x^2 + 1))` subtracts nearly equal
  numbers.
- Known issue: on the two-key calculator `atanh(-1)` and `acoth(-1)` return
  `+inf` instead of `-inf` (four-key is correct).
- Two-key subtraction wraps the imaginary part of the subtrahend into
  (-pi, pi], so derivations avoid subtracting large imaginary parts
  (`atan` is built from `i +- x`, not `1 +- ix`).
- Derivations read a module-level active key set (`logic.keys`), set by each
  calculator through `set_keys` when it builds or reads an expression.
  Calling a `logic` function directly uses whichever calculator ran last.

## Structure

```
models.py        types, Keys, the FOUR and EML key sets
logic.py         active key set, derivations, evaluator
calculators.py   FourKeyCalculator, EMLCalculator
repl.py          interactive session with both calculators ready
```
