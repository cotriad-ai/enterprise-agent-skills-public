"""Bounded symbolic math for real x, y and z. Requires the pinned SymPy environment."""
import argparse
import ast
import json
import re
import sys
from fractions import Fraction
from math import comb

try:
    import sympy as sp
except ImportError:
    sys.exit("Install the reviewed dependencies in requirements.txt in an isolated environment.")

SYMBOLS = dict(zip("xyz", sp.symbols("x y z", real=True)))
FUNCTIONS = {"sin": sp.sin, "cos": sp.cos, "exp": sp.exp, "log": sp.log}
COMMANDS = {
    "evaluate": "EXPR [x=NUMBER y=NUMBER z=NUMBER]",
    "polynomial": "EXPR",
    "linear": "A B  (A*x+B=0)",
    "quadratic": "A B C  (A*x**2+B*x+C=0)",
    "system": "N rows of N coefficients plus RHS, row-major, N=2 or 3",
    "vector": "X1 Y1 Z1 X2 Y2 Z2",
    "trig": "sin|cos|tan NUMBER deg|rad",
    "derivative": "EXPR VARIABLE [ORDER]",
    "gradient": "EXPR",
    "integral": "EXPR VARIABLE",
    "definite": "EXPR VARIABLE LOWER UPPER",
    "limit": "EXPR VARIABLE POINT [both|left|right]",
    "taylor": "EXPR VARIABLE POINT DEGREE",
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def scalar(value):
    check(len(value) <= 40 and re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+|[0-9]+/[0-9]+)", value),
          "expected a bounded rational literal")
    ratio = Fraction(value)
    return sp.Rational(ratio.numerator, ratio.denominator)


def small(value, low=0, high=10):
    check(re.fullmatch(r"[0-9]{1,2}", value) and low <= int(value) <= high, "order outside supported range")
    return int(value)


class Formula:
    """Translate an allowlisted grammar to trusted constructors without string evaluation."""
    def __init__(self, text, assignments):
        check(0 < len(text) <= 220 and re.fullmatch(r"[a-zA-Z0-9+*/()., \-]+", text),
              "use explicit multiplication, ** for powers and a single line")
        check(not re.search(r"\b0[bBoOxX]", text), "use decimal integers")
        tree = ast.parse(text.strip(), mode="eval")
        check(len(list(ast.walk(tree))) <= 70, "expression too large")
        self.assignments = assignments
        self.conditions = []
        self.variables = set()
        self.functions = set()
        self.expr = self.convert(tree.body)
        check(self.variables.issuperset(assignments), "unused assignment")
        check(sp.count_ops(self.expr) <= 40, "expression exceeds calculation budget")

    def condition(self, test):
        check(test != sp.false, "outside the real domain")
        if test != sp.true:
            # A numerical restriction must be established before simplification
            # can cancel it out of the final expression, as in a/a at a = 0.
            check(test.free_symbols, "unable to verify a numeric domain restriction")
            self.conditions.append(str(test))

    def convert(self, node, depth=0, powers=0, funcs=0):
        check(depth < 13 and powers <= 2 and funcs <= 2, "nesting limit exceeded")
        def child(item, power=False, function=False):
            return self.convert(item, depth + 1, powers + int(power), funcs + int(function))
        if isinstance(node, ast.Constant) and type(node.value) is int:
            check(abs(node.value) < 10**12, "constant too large")
            return sp.Integer(node.value)
        if isinstance(node, ast.Name):
            if node.id in SYMBOLS:
                self.variables.add(node.id)
                return self.assignments.get(node.id, SYMBOLS[node.id])
            if node.id in ("pi", "E"):
                return sp.pi if node.id == "pi" else sp.E
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            value = child(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Pow):
                exponent = node.right
                sign = 1
                if isinstance(exponent, ast.UnaryOp) and isinstance(exponent.op, ast.USub):
                    exponent, sign = exponent.operand, -1
                check(isinstance(exponent, ast.Constant) and type(exponent.value) is int
                      and exponent.value <= 12, "expected literal integer power between -12 and 12")
                value = child(node.left, power=True)
                n = sign * exponent.value
                if n <= 0:
                    self.condition(sp.Ne(value, 0))
                return value ** n
            a, b = child(node.left), child(node.right)
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div):
                self.condition(sp.Ne(b, 0))
                return a / b
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            key = node.func.id
            check(key in FUNCTIONS and not node.keywords and len(node.args) in ((1, 2) if key == "log" else (1,)),
                  "unsupported function or arity")
            self.functions.add(key)
            args = [child(v, function=True) for v in node.args]
            if key == "log":
                self.condition(args[0] > 0)
                if len(args) == 2:
                    self.condition(args[1] > 0)
                    self.condition(sp.Ne(args[1], 1))
            return FUNCTIONS[key](*args)
        raise ValueError("unsupported syntax. Use integers and explicit fractions in formulas")


def safe(value):
    check(not value.has(sp.nan, sp.zoo, sp.oo, -sp.oo, sp.Integral, sp.Limit, sp.AccumBounds)
          and value.is_real is not False and value.is_finite is not False, "no verified finite real result")
    if not value.free_symbols:
        check(value.is_real is True and value.is_finite is True, "unverified numerical result")
    text = str(value)
    check(len(text) <= 3000, "result too large")
    return text


def expansion_terms(expr):
    """Bound the expansion before constructing a Poly, including symbolic coefficients."""
    sizes = [expansion_terms(child) for child in expr.args]
    terms = 1
    if expr.is_Add:
        terms = sum(sizes)
    elif expr.is_Mul:
        for size in sizes:
            terms *= size
    elif expr.is_Pow and expr.exp.is_Integer:
        power = abs(int(expr.exp))
        check(power <= 1024, "power too large to expand")
        terms = comb(sizes[0] + power - 1, power)
    check(terms <= 4096, "expansion exceeds term budget")
    return terms


def degree_bound(expr, variables):
    if not expr.has(*variables):
        return 0
    if expr in variables:
        return 1
    if expr.is_Add:
        return max(degree_bound(arg, variables) for arg in expr.args)
    if expr.is_Mul:
        return sum(degree_bound(arg, variables) for arg in expr.args)
    if expr.is_Pow and expr.exp.is_Integer and expr.exp >= 0:
        return int(expr.exp) * degree_bound(expr.base, variables)
    raise ValueError("requires a polynomial")


def ensure_polynomial(expr, *variables):
    check(degree_bound(expr, variables) <= 36, "degree exceeds 36")
    expansion_terms(expr)


def calculus(op, operands):
    expr, *rest = operands
    assigns = {}
    if op == "evaluate":
        for pair in rest:
            name, sep, val = pair.partition("=")
            check(sep and name in SYMBOLS and name not in assigns, "invalid variable assignment")
            assigns[name] = scalar(val)
    formula = Formula(expr, assigns)
    f = formula.expr
    conditions = formula.conditions
    result = {"domain": conditions, "expression": safe(f)}
    if op == "evaluate":
        check(formula.variables == set(assigns), "assign each input variable exactly once")
        result["answer"] = safe(f)
        return result
    if op in ("gradient", "polynomial"):
        check(not rest, "unexpected arguments")
        if op == "gradient":
            result["gradient"] = {k: safe(sp.diff(f, v)) for k, v in SYMBOLS.items()}
        else:
            ensure_polynomial(f, *SYMBOLS.values())
            result["answer"] = safe(sp.expand(f))
        return result
    check(rest and rest[0] in SYMBOLS, "select x, y or z")
    var = SYMBOLS[rest[0]]
    bounds = rest[1:]
    if op == "derivative":
        check(len(bounds) <= 1, "too many arguments")
        ans = sp.diff(f, var, small(bounds[0], 1, 4) if bounds else 1)
    elif op in ("integral", "definite"):
        check(len(bounds) == (2 if op == "definite" else 0), "check integral bounds")
        check(not conditions, "possible domain holes. Review manually")
        ensure_polynomial(f, var)
        primitive = sp.Poly(f, var).integrate().as_expr()
        check(sp.expand(sp.diff(primitive, var) - f) == 0, "antiderivative check failed")
        if bounds:
            a, b = map(scalar, bounds)
            ans = primitive.subs(var, b) - primitive.subs(var, a)
            result["antiderivative"] = safe(primitive)
        else:
            ans = primitive
            result["constant"] = "add C independent of " + str(var)
    elif op == "limit":
        check(len(bounds) in (1, 2) and formula.variables <= {str(var)}, "expected a univariate formula and finite point")
        check("log" not in formula.functions, "limits with logarithms unsupported")
        expansion_terms(f)
        point = scalar(bounds[0])
        side = bounds[1] if len(bounds) > 1 else "both"
        check(side in ("both", "left", "right"), "unknown direction")
        sides = ["-", "+"] if side == "both" else ["-" if side == "left" else "+"]
        limits = [sp.limit(f, var, point, dir=d) for d in sides]
        check(len(set(limits)) == 1, "one-sided limits disagree")
        ans = limits[0]
    elif op == "taylor":
        check(len(bounds) == 2 and formula.variables <= {str(var)}, "expected a univariate formula, point and degree")
        point, degree = scalar(bounds[0]), small(bounds[1], 0, 8)
        check(not conditions, "use a formula without uncertain domain boundaries")
        ans = sum(sp.diff(f, var, k).subs(var, point) * (var - point)**k / sp.factorial(k)
                  for k in range(degree + 1))
        result["approximation"] = "local polynomial of requested degree, no global error bound"
    else:
        raise ValueError("unsupported mode")
    result["answer"] = safe(ans)
    return result


def compute(op, args):
    check(op in COMMANDS and 1 <= len(args) <= 12, "invalid operation or argument count")
    if op == "trig":
        func, value, units = args
        check(func in ("sin", "cos", "tan") and units in ("deg", "rad"), "select function and angular unit")
        angle = scalar(value) * (sp.pi / 180 if units == "deg" else 1)
        out = {"sin": sp.sin, "cos": sp.cos, "tan": sp.tan}[func](angle)
        return {"answer": safe(out), "approximation": safe(out.evalf(16))}
    if op not in ("linear", "quadratic", "system", "vector"):
        return calculus(op, args)
    numbers = [scalar(x) for x in args]
    if op == "linear":
        a, b = numbers
        check(a != 0, "zero leading coefficient. Classify as inconsistent or an identity")
        return {"x": safe(-b / a)}
    if op == "quadratic":
        a, b, c = numbers
        check(a != 0, "not a quadratic")
        d = b*b - 4*a*c
        roots = [] if d < 0 else [safe((-b + k * sp.sqrt(d)) / (2*a)) for k in (-1, 1)]
        return {"discriminant": safe(d), "real_roots": list(dict.fromkeys(roots))}
    if op == "system":
        check(len(numbers) in (6, 12), "two or three augmented rows required")
        n = 2 if len(numbers) == 6 else 3
        matrix = sp.Matrix(n, n+1, numbers)
        left, right = matrix[:, :n], matrix[:, n:]
        check(left.det() != 0, "no unique solution")
        solution = left.inv() * right
        check(left * solution == right, "substitution failed")
        return {k: safe(v) for k, v in zip("xyz", solution)}
    check(len(numbers) == 6, "two 3D vectors required")
    a, b = sp.Matrix(numbers[:3]), sp.Matrix(numbers[3:])
    return {"dot": safe(a.dot(b)), "cross": [safe(x) for x in a.cross(b)]}


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter,
        epilog="\n".join(f"{key} {value}" for key, value in COMMANDS.items()))
    cli.add_argument("operation", choices=COMMANDS)
    # Negative fractions and formulas such as -x**2 are operands, not options.
    cli.add_argument("arguments", nargs=argparse.REMAINDER)
    args = cli.parse_args()
    try:
        print(json.dumps(compute(args.operation, args.arguments), sort_keys=True))
    except (ValueError, ArithmeticError, SyntaxError, TypeError, NotImplementedError,
            RecursionError, sp.PolynomialError, OverflowError):
        cli.error("invalid input, unsupported domain or no verified finite result")


if __name__ == "__main__":
    main()
