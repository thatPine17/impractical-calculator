# impractical-calculator

Scientific calculator built from a minimal key set. It also does calculus. Based
on the Numberphile video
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

## Running it

Needs Python 3.12 or newer, no other packages.

`python -i repl.py` opens a session with `four` (four-key), `two` (two-key),
`Fraction` and the `logic` module (as `lg`) ready.

## Usage

### Basics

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

`display()` prints the expression after every key press or operation.
`display(True)` prints it in conventional notation instead (`e^(ln(1) - 1)`),
or `Incomplete Expression` if the tokens don't form one expression.
Operands are an `int`, a `Fraction`, a constant (`"e"`, `"i"`, `"pi"`,
`"phi"`), `"x"`, or `None`, which means the current expression.

### REPL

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

### Differentiation

`"x"` is a variable. `diff()` replaces the expression with its derivative, and
`diff(x=...)` returns the derivative at a point and leaves the expression alone.

```python
calc.clear()
calc.trig("sin", "x")
calc.compute(x=1)  # 0.8414709848078964
calc.diff(x=1)     # 0.5403023058681398, cos(1)
calc.diff()        # the expression is now cos(x), in 224 tokens
```

### Integration

`integrate()` replaces the expression with an antiderivative, and
`integrate(start, end)` returns the definite integral and leaves the expression
alone. It raises `ValueError` if it doesn't know the integral.

```python
calc.clear()
calc.trig_h("sinh", "x")
calc.integrate(0, 1)  # 0.5430806348152437, cosh(1) - cosh(0)
calc.integrate()      # the expression is now cosh(x)
calc.compute(x=1)     # 1.5430806348152437
```

### Solving

`solve(guess, target=0)` returns an `x` where the expression equals `target`,
using Newton's method. `guess` is where it starts looking, and `target` is any
operand, including `"x"`.

```python
calc.clear()
calc.times("x", "x")
calc.solve(guess=3, target=2)    # 1.4142135623730951, x^2 = 2
calc.solve(guess=-3, target=2)   # -1.4142135623730951, the other root
calc.solve(guess=3, target="x")  # 1.0, x^2 = x
```

## Supported

| Kind               | Methods                                                                       |
| ------------------ | ----------------------------------------------------------------------------- |
| Keys (four-key)    | `one`, `exp`, `ln`, `minus`                                                   |
| Keys (two-key)     | `one`, `eml`                                                                  |
| Arithmetic         | `add`, `subtract`, `times`, `divide`, `pow`, `log_n`                          |
| Algebraic          | `neg`, `half`, `inv`, `sqr`, `sqrt`, `abs`, `max`, `min`, `avg`, `hypot`      |
| Trig               | `trig("sin" \| "cos" \| "tan" \| "sec" \| "csc" \| "cot", x)`                 |
| Hyperbolic         | `trig_h("sinh" \| "cosh" \| "tanh" \| "sech" \| "csch" \| "coth", x)`         |
| Inverse trig       | `a_trig("asin" \| "acos" \| "atan" \| "asec" \| "acsc" \| "acot", x)`         |
| Inverse hyperbolic | `a_trig_h("asinh" \| "acosh" \| "atanh" \| "asech" \| "acsch" \| "acoth", x)` |
| Calculus           | `diff`, `diff(x=...)`, `integrate`, `integrate(start, end)`, `solve`          |
| Other              | `sigmoid`, `compute`, `clear`, `display`                                      |

## How it works

### Expressions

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

### Calculus

- Differentiation (`calculus.py`) only knows how to differentiate `exp`, `ln` and
  `-`. It applies the product and quotient rules when it recognises a product or
  a quotient.
- Integration works by trying a few rules on the tree: constants, constant
  multiples, subtraction, `e^u`, `ln u` and `1/u` where `u` is linear, `x^n`
  for a constant `n` (so `x^2`, `sqrt(x)` and `1/x^2` all go through one rule),
  u-substitution for `a * f(u)` where `f` is one of those three and `a` is a
  constant multiple of `u'`, and then integration by parts. If none of those
  match, it tries rewriting the expression as a sum of `coefficient * e^power`
  terms (products and quotients of exps become one exp with the powers added
  or subtracted) and integrates each term. This is what lets it handle things
  like `1/e^x` and `e^x * sin(x)`, which are exps in disguise. Every integral
  in the tests is checked by differentiating the answer back.
- Solving differentiates once and takes Newton steps until the guess stops
  moving, then plugs the answer back in to check it.

## Limits

### General

- Results carry floating-point rounding error, so compare with a tolerance.
- An integer `n` costs O(n) tokens. The two-key version is about 5x longer than
  the four-key one (`add(2, 3)`: 21 vs 105 tokens, `sin(1)`: 87 vs 423).
- `ln(0)` is `-inf`, and zeros keep their sign, which picks the branch of `ln`.
  Non-finite results are returned as they are: `1/0` is `inf`, `0/0` and `0^0`
  are `nan`, `inv(0)` is `inf`. `0^-1` raises `math domain error`.
- The principal branch is used throughout. `asin` and `acos` raise for
  `|x| > 1`, and `tan` raises within rounding distance of pi/2.
  `acot(x)` is `atan(1/x)`.
- `asinh` of large negative numbers loses digits (about 1e-11 relative at
  -100), because `ln(x + sqrt(x^2 + 1))` subtracts nearly equal numbers.
- Derivations read a module-level active key set (`logic.keys`), set by each
  calculator through `set_keys` when it builds or reads an expression. Calling
  a `logic` function directly uses whichever calculator ran last.

### Two-key calculator

- On the two-key calculator, subtracting a number above about 709 raises
  `OverflowError`, because `minus(x, y) = eml(ln x, exp y)` computes `exp(y)`.
  That also means integers below -709 can't be built, and `tanh` and `coth`
  overflow past |x| of about 354. The four-key calculator only overflows when
  `exp` does.
- `neg(1)` on the two-key calculator passes through `ln(0) = -inf` and
  `exp(-inf) = 0`. That works in floating point, and the paper relies on it,
  but in strict maths `ln(0)` is undefined.
- `atanh(-1)` and `acoth(-1)` return `+inf` instead of `-inf` on the two-key
  calculator. The four-key one is correct.
- On the two-key calculator, `x - y` is really `x - ln(exp(y))`, and that only
  equals `x - y` when the imaginary part of `y` is between -pi and pi. Outside
  that range the answer is off by a multiple of 2*pi*i. This is the bug at the
  top. The derivations avoid it where they can (`atan` uses `i +- x`, not
  `1 +- ix`), but a large enough expression can still hit it with real inputs
  and give a wrong or complex answer.

### Calculus

- Integration is partial. Integration by parts never picks an exponential as
  `u`, since differentiating it loops, and gives up after a fixed depth. Some
  integrals, like `e^(x^2)`, have no elementary answer at all.
- `1/x` integrates to `ln(x)`, so definite integrals only work where `x` is
  positive.
- A definite integral that crosses a pole (like `integrate(-1, 1)` on `1/x^2`)
  is not detected, and gives a wrong number. Only poles are the problem;
  `x^n` itself is handled correctly on both sides of 0.
- Dividing by a constant that can't be shown to be non-zero is refused rather
  than risked, since it could be a hidden cancellation (two things that are
  really the same value with opposite signs, like `i - i`, that a sloppier
  check could divide by as if it were nonzero). This is why `sin(x) * sin(x)`,
  `cos(x) * cos(x)` and `sin(x) * cos(x)` don't integrate: internally they are
  built from `exp` and `ln`, and rewriting them as a sum of exponentials hits
  exactly this kind of cancellation.
- `solve` finds at most one root, and which one depends on the guess. It raises
  if the slope is 0, or if it hasn't converged after 50 steps, which doesn't
  prove there's no solution.

### The two-button calculator

`ln(-1) * -ln(-1)` is `(i*pi) * (-i*pi)`, which is pi squared.

```python
>>> import logic as lg
>>> from models import EML
>>> lg.set_keys(EML)
>>> z = lg._ln(lg.neg(lg.ONE))
>>> lg.evaluate(lg.multiply(z, lg.neg(z)))
-9.869604401089363
```

So for some reason, under eml, `ln(-1)` is equal to its negative. It was
discovered completely by accident. After I had gotten differentiation working, I
was having an issue with the second derivative of `sin(x)` evaluating as complex.
Further investigation led me down this rabbit hole.

I'm not a mathematician, just a programmer, but as I understand it, `e^(i*x)` is
periodic: it repeats every `2*pi`. Which means that `e^(i*pi) = e^(-i*pi) = -1`.
So `ln(-1)` doesn't know which one to pick. Throughout all of the derivations I'd
been using the principal branch, but I guess that breaks here.

It turns out I had rediscovered the main problem with the paper. The author
mentions the wrong sign of `ln(-1)` in section 4.1, and
[two](https://github.com/tomdif/eml-lean)
[groups](https://github.com/nasqret/eml-formalization) formalising the paper in
Lean ran into the same branch cut. It can be worked around for a given
expression, but not for all of them at once, so I haven't fixed it.

17-12-2026: ...yet the `sin(x)` one was fixed as accidentally as it was
discovered. When trying to implement integration I was having an issue with how
eml subtraction was parsed (making it difficult to detect constants and
variables), so I made a change to how differentiation of subtraction works. It
ended up simplifying how certain expressions were parsed, and by coincidence this
meant that the second derivative of `sin(x)` no longer runs into that illegal
operation.

## Structure

```
models.py        types, Keys, the FOUR and EML key sets
tree.py          expression tree (One, Exp, Ln, Minus, Eml), tokens <-> tree
util.py          safe_pop, shared by the evaluator, parser and tree
logic.py         active key set, derivations, evaluator
calculus.py      symbolic differentiation and integration
calculators.py   FourKeyCalculator, EMLCalculator
repl.py          interactive session with both calculators ready
```
