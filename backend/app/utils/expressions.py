"""
The expression language used by Formula, Filter and the other tools that take an expression.

It is a real parser rather than text substitution: text -> tokens -> Polars expression.
Nothing is ever passed to eval(), so an expression can only do what is listed here.

    IF [Age] >= 18 AND [Country] = "US" THEN "Adult" ELSEIF ... ELSE "Minor" ENDIF
    Uppercase(Left([Name], 3)) + "-" + ToString([Id])
    [Status] IN ("Open", "New")      [City] LIKE "San%"      [Qty] BETWEEN 1 AND 5
    [Row-1:Total] + [Amount]         (Multi-Row Formula)
"""
import datetime as dt
import re
from typing import Any, Callable, Dict, List, Optional, Tuple

import polars as pl

from app.utils.dtypes import DATE_FORMATS, DATETIME_FORMATS, cast_expr, is_integer, is_numeric, is_string, number_from_text, try_strptime, wide


class ExpressionError(ValueError):
    """The expression can't be understood. The message is written for the person who typed it."""


_TOKENS = re.compile(r"""
    (?P<COMMENT>/\*.*?\*/|//[^\n]*)
  | (?P<STRING>"(?:[^"\\]|\\.|"")*"|'(?:[^'\\]|\\.|'')*')
  | (?P<COLUMN>\[(?:[^\]]|\]\])+\])
  | (?P<NUMBER>\d+(?:\.\d+)?(?:[eE][-+]?\d+)?|\.\d+)
  | (?P<OP>==|!=|<>|>=|<=|&&|\|\||[-+*/%=<>!(),;&|])
  | (?P<NAME>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<WS>\s+)
  | (?P<BAD>.)
""", re.VERBOSE | re.DOTALL)

KEYWORDS = {"IF", "THEN", "ELSEIF", "ELSE", "ENDIF", "AND", "OR", "NOT", "IN", "LIKE", "BETWEEN", "IS", "NULL",
            "TRUE", "FALSE", "CASE", "WHEN", "END", "CONTAINS", "STARTSWITH", "ENDSWITH"}


class Token:
    __slots__ = ("kind", "text", "pos")

    def __init__(self, kind: str, text: str, pos: int):
        self.kind, self.text, self.pos = kind, text, pos


def tokenize(source: str) -> List[Token]:
    out = []
    for m in _TOKENS.finditer(source):
        kind, text = m.lastgroup, m.group()
        if kind in ("WS", "COMMENT"):
            continue
        if kind == "BAD":
            hint = " A quote is not closed." if text in "\"'" else " A [column] bracket is not closed." if text == "[" else ""
            raise ExpressionError(f"Unexpected character {text!r} at position {m.start() + 1}.{hint}")
        if kind == "NAME" and text.upper() in KEYWORDS:
            kind, text = "KEYWORD", text.upper()
        out.append(Token(kind, text, m.start()))
    out.append(Token("END", "", len(source)))
    return out


def _unquote(raw: str) -> str:
    quote, body = raw[0], raw[1:-1].replace(raw[0] * 2, raw[0])
    # Only quotes are escaped, so regex patterns such as "\d+" need no doubled backslashes.
    return body.replace("\\" + quote, quote)


class Value:
    """An expression with its type. `literal` keeps the original constant when there is one."""
    __slots__ = ("expr", "dtype", "literal", "is_literal")

    def __init__(self, expr: pl.Expr, dtype: Any, literal: Any = None, is_literal: bool = False):
        self.expr, self.dtype, self.literal, self.is_literal = expr, dtype, literal, is_literal


def is_date(dtype: Any) -> bool:
    return dtype == pl.Date or isinstance(dtype, pl.Datetime)


def lit(value: Any) -> Value:
    dtype = {bool: pl.Boolean, int: pl.Int64, float: pl.Float64, str: pl.String}.get(type(value), pl.Null)
    return Value(pl.lit(value, dtype=dtype), dtype, value, True)


class Compiler:
    def __init__(self, source: str, df: pl.DataFrame, extra: Optional[Dict[str, Value]] = None,
                 row_groups: Optional[List[str]] = None, row_fill: Any = None, allow_rows: bool = False):
        self.source = source
        self.tokens = tokenize(source)
        self.i = 0
        self.probe = df.head(0).lazy()
        self.schema = df.schema
        self.by_lower: Dict[str, List[str]] = {}
        for col in df.columns:
            self.by_lower.setdefault(col.lower(), []).append(col)
        self.extra = extra or {}
        self.row_groups = row_groups or []
        self.row_fill = row_fill
        self.allow_rows = allow_rows
        self.bare_names = extra is not None

    # -- token helpers

    @property
    def tok(self) -> Token:
        return self.tokens[self.i]

    def at(self, *texts: str) -> bool:
        return self.tok.kind in ("OP", "KEYWORD") and self.tok.text in texts

    def take(self, *texts: str) -> bool:
        if self.at(*texts):
            self.i += 1
            return True
        return False

    def expect(self, text: str, context: str) -> None:
        if not self.take(text):
            found = "the end" if self.tok.kind == "END" else f"'{self.tok.text}'"
            raise ExpressionError(f"Expected {text} {context}, but found {found}.")

    # -- typing

    def typed(self, expr: pl.Expr) -> Value:
        try:
            return Value(expr, self.probe.select(expr.alias("x")).collect_schema()["x"])
        except Exception as exc:
            raise ExpressionError(str(exc).splitlines()[0])

    def as_text(self, v: Value) -> pl.Expr:
        return v.expr if v.dtype == pl.String else cast_expr(v.expr, v.dtype, pl.String)

    def as_number(self, v: Value) -> pl.Expr:
        if is_numeric(v.dtype):
            return wide(v.expr, v.dtype)
        if is_string(v.dtype):
            return number_from_text(v.expr.cast(pl.String).str.strip_chars())
        return v.expr.cast(pl.Float64, strict=False)

    def as_bool(self, v: Value) -> pl.Expr:
        if v.dtype == pl.Boolean:
            return v.expr
        if is_numeric(v.dtype):
            return v.expr != 0
        if v.dtype == pl.Null:
            return pl.lit(None, dtype=pl.Boolean)
        raise ExpressionError("A condition must be true or false. Compare the value to something, for example [Name] = \"Ann\".")

    def as_datetime(self, v: Value) -> pl.Expr:
        if is_date(v.dtype):
            return v.expr
        if is_string(v.dtype):
            text = v.expr.str.strip_chars()
            return pl.coalesce([try_strptime(text, pl.Datetime("us"), DATETIME_FORMATS),
                                try_strptime(text, pl.Date, DATE_FORMATS).cast(pl.Datetime("us"))])
        raise ExpressionError("This function needs a date column or a date in quotes such as \"2024-01-31\".")

    # -- grammar

    def compile(self) -> Value:
        if self.tok.kind == "END":
            raise ExpressionError("The expression is empty.")
        value = self.or_expr()
        self.take(";")
        if self.tok.kind != "END":
            raise ExpressionError(f"Unexpected '{self.tok.text}' at position {self.tok.pos + 1}.")
        return value

    def or_expr(self) -> Value:
        left = self.and_expr()
        while self.take("OR", "||", "|"):
            left = Value(self.as_bool(left) | self.as_bool(self.and_expr()), pl.Boolean)
        return left

    def and_expr(self) -> Value:
        left = self.not_expr()
        while self.take("AND", "&&", "&"):
            left = Value(self.as_bool(left) & self.as_bool(self.not_expr()), pl.Boolean)
        return left

    def not_expr(self) -> Value:
        if self.take("NOT", "!"):
            return Value(~self.as_bool(self.not_expr()), pl.Boolean)
        return self.comparison()

    def comparison(self) -> Value:
        left = self.additive()
        while True:
            if self.at("=", "==", "!=", "<>", ">", "<", ">=", "<="):
                op = self.tok.text
                self.i += 1
                left = self.compare(left, op, self.additive())
            elif self.take("IS"):
                negate = self.take("NOT")
                self.expect("NULL", "after IS")
                left = Value(left.expr.is_not_null() if negate else left.expr.is_null(), pl.Boolean)
            elif self.at("NOT", "IN", "LIKE", "BETWEEN", "CONTAINS", "STARTSWITH", "ENDSWITH"):
                negate = self.take("NOT")
                left = self.membership(left)
                if negate:
                    left = Value(~left.expr, pl.Boolean)
            else:
                return left

    def membership(self, left: Value) -> Value:
        if self.take("IN"):
            self.expect("(", "after IN")
            result = None
            while True:
                test = self.compare(left, "=", self.additive()).expr
                result = test if result is None else result | test
                if not self.take(","):
                    break
            self.expect(")", "to close the IN list")
            return Value(result, pl.Boolean)
        if self.take("BETWEEN"):
            low = self.additive()
            self.expect("AND", "in BETWEEN ... AND ...")
            high = self.additive()
            return Value(self.compare(left, ">=", low).expr & self.compare(left, "<=", high).expr, pl.Boolean)
        if self.take("LIKE"):
            pattern = self.additive()
            if not (pattern.is_literal and isinstance(pattern.literal, str)):
                raise ExpressionError("LIKE needs a pattern in quotes, for example \"San%\".")
            regex = "".join(".*" if c == "%" else "." if c == "_" else re.escape(c) for c in pattern.literal)
            return Value(self.as_text(left).str.contains(f"(?s)^{regex}$"), pl.Boolean)
        for word, name in (("CONTAINS", "contains"), ("STARTSWITH", "startswith"), ("ENDSWITH", "endswith")):
            if self.take(word):
                return FUNCTIONS[name][0](self, [left, self.additive()])
        raise ExpressionError(f"Unexpected '{self.tok.text}'.")

    def compare(self, left: Value, op: str, right: Value) -> Value:
        a, b = left.expr, right.expr
        lt, rt = left.dtype, right.dtype
        if is_date(lt) and is_string(rt):
            b, rt = self.as_datetime(right), pl.Datetime("us")
            if right.is_literal and self.is_null_literal(b):
                raise ExpressionError(f"'{right.literal}' is not a date. Write dates as \"2024-01-31\".")
        elif is_date(rt) and is_string(lt):
            a, lt = self.as_datetime(left), pl.Datetime("us")
        elif is_integer(lt) and right.is_literal and re.fullmatch(r"\s*[-+]?\d{1,18}\s*", str(right.literal)):
            b = pl.lit(int(right.literal), dtype=pl.Int64)  # Long ids keep every digit.
        elif is_string(lt) and is_integer(rt):
            whole, number = a.cast(pl.String).str.strip_chars().cast(pl.Int64, strict=False), self.as_number(left)
            test = {"=": "eq", "==": "eq", "!=": "ne", "<>": "ne", ">": "gt", "<": "lt", ">=": "ge", "<=": "le"}[op]
            return self.typed(pl.when(whole.is_not_null()).then(getattr(whole, test)(b)).otherwise(getattr(number, test)(b)))
        elif is_numeric(lt) and is_string(rt):
            b = self.as_number(right)
            if right.is_literal and self.is_null_literal(b):
                raise ExpressionError(f"'{right.literal}' is not a number, so it can't be compared to a numeric column.")
        elif is_string(lt) and is_numeric(rt):
            a = self.as_number(left)
        elif lt == pl.Boolean and is_string(rt):
            b = cast_expr(b, rt, pl.Boolean)
        elif is_string(lt) and rt == pl.Boolean:
            a = cast_expr(a, lt, pl.Boolean)
        elif lt == pl.Boolean and is_numeric(rt):
            a = a.cast(pl.Int64)
        elif lt == pl.Time and is_string(rt):
            b = cast_expr(b, rt, pl.Time)
        if is_date(lt) and is_date(rt) and lt != rt:
            a, b = a.cast(pl.Datetime("us")), b.cast(pl.Datetime("us"))
        ops: Dict[str, Callable] = {"=": lambda: a == b, "==": lambda: a == b, "!=": lambda: a != b, "<>": lambda: a != b,
                                    ">": lambda: a > b, "<": lambda: a < b, ">=": lambda: a >= b, "<=": lambda: a <= b}
        self.typed(ops[op]())
        return Value(ops[op](), pl.Boolean)

    @staticmethod
    def is_null_literal(expr: pl.Expr) -> bool:
        return pl.select(expr.alias("x"))["x"][0] is None

    def days_between(self, left: Value, right: Value) -> Value:
        gap = self.as_datetime(left).cast(pl.Datetime("us")) - self.as_datetime(right).cast(pl.Datetime("us"))
        return Value(gap.dt.total_seconds() / 86400, pl.Float64)

    def additive(self) -> Value:
        left = self.multiplicative()
        while self.at("+", "-"):
            op = self.tok.text
            self.i += 1
            right = self.multiplicative()
            if op == "+" and (is_string(left.dtype) or is_string(right.dtype)):
                left = Value(pl.concat_str([self.as_text(left), self.as_text(right)]), pl.String)
            elif op == "-" and is_date(left.dtype) != is_date(right.dtype) and is_string(left.dtype if is_date(right.dtype) else right.dtype):
                left = self.days_between(left, right)
            elif op == "-" and is_date(left.dtype) and is_date(right.dtype):
                left = self.days_between(left, right)
            elif is_date(left.dtype) and is_numeric(right.dtype):
                step = pl.duration(days=right.expr)
                left = self.typed(left.expr + step if op == "+" else left.expr - step)
            else:
                left = self.arithmetic(left, op, right)
        return left

    def arithmetic(self, left: Value, op: str, right: Value) -> Value:
        a, b = self.as_number(left), self.as_number(right)
        if op == "*" and isinstance(left.dtype, pl.Decimal) and isinstance(right.dtype, pl.Decimal):
            a = a.cast(pl.Float64)  # Decimals would round 0.01 * 0.05 to 0.00.
        work = {"+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b}[op]
        if not (is_integer(left.dtype) and is_integer(right.dtype)):
            return self.typed(work())
        # Whole numbers get room to spare. A result that does not fit is an error, never a wrong number.
        a, b = a.cast(pl.Int128), b.cast(pl.Int128)
        return self.typed(work().cast(pl.Int64))

    def multiplicative(self) -> Value:
        left = self.unary()
        while self.at("*", "/", "%"):
            op = self.tok.text
            self.i += 1
            right = self.unary()
            a, b = self.as_number(left), self.as_number(right)
            if op == "*":
                left = self.arithmetic(left, op, right)
            else:
                # Dividing by zero gives null, not infinity.
                safe = pl.when(b != 0).then(b)
                if op == "/" and pl.Decimal in (left.dtype, right.dtype):
                    a = a.cast(pl.Float64)  # Decimals would round the answer to as many places as the column has.
                left = self.typed(a / safe if op == "/" else a % safe)
        return left

    def unary(self) -> Value:
        if self.take("-"):
            inner = self.unary()
            if inner.is_literal and isinstance(inner.literal, (int, float)) and not isinstance(inner.literal, bool):
                return lit(-inner.literal)
            return self.typed(-self.as_number(inner))
        if self.take("+"):
            return self.unary()
        return self.primary()

    def primary(self) -> Value:
        token = self.tok
        if token.kind == "NUMBER":
            self.i += 1
            return lit(int(token.text) if token.text.isdigit() and int(token.text) < 2 ** 63 else float(token.text))
        if token.kind == "STRING":
            self.i += 1
            return lit(_unquote(token.text))
        if token.kind == "COLUMN":
            self.i += 1
            return self.column(token.text[1:-1].replace("]]", "]"))
        if self.take("TRUE"):
            return lit(True)
        if self.take("FALSE"):
            return lit(False)
        if self.take("NULL"):
            if self.take("("):
                self.expect(")", "after Null(")
            return Value(pl.lit(None), pl.Null, None, True)
        if self.take("("):
            inner = self.or_expr()
            self.expect(")", "to close the bracket")
            return Value(inner.expr, inner.dtype)
        if self.take("IF"):
            return self.if_block()
        if self.take("CASE"):
            return self.case_block()
        if token.kind == "NAME" or (token.kind == "KEYWORD" and token.text in ("CONTAINS", "STARTSWITH", "ENDSWITH")):
            self.i += 1
            if self.take("("):
                return self.call(token.text)
            if self.bare_names and token.text in self.extra:
                return self.extra[token.text]
            if token.text.lower() in self.by_lower:
                raise ExpressionError(f"Write column names in square brackets: [{self.by_lower[token.text.lower()][0]}].")
            raise ExpressionError(f"'{token.text}' is not known. Put text in quotes and column names in [brackets].")
        found = "The expression ends too early." if token.kind == "END" else f"Unexpected '{token.text}' at position {token.pos + 1}."
        raise ExpressionError(found)

    def column(self, name: str) -> Value:
        if name in self.extra:
            return self.extra[name]
        if name in self.schema:
            return Value(pl.col(name), self.schema[name])
        row = re.fullmatch(r"(?i)row\s*([+-]\s*\d+)\s*:\s*(.+)", name)
        if row:
            if not self.allow_rows:
                raise ExpressionError("[Row-1:Column] only works in the Multi-Row Formula tool.")
            inner = self.column(row.group(2))
            offset = int(row.group(1).replace(" ", ""))
            shifted = inner.expr.shift(-offset)
            if self.row_groups:
                shifted = shifted.over(self.row_groups)
            if self.row_fill == "zero":
                blank = pl.lit("") if is_string(inner.dtype) else pl.lit(0) if is_numeric(inner.dtype) else None
                if blank is not None:
                    index = pl.int_range(pl.len())
                    index = index.over(self.row_groups) if self.row_groups else index
                    size = pl.len().over(self.row_groups) if self.row_groups else pl.len()
                    outside = (index + offset < 0) | (index + offset >= size)
                    shifted = pl.when(outside).then(blank).otherwise(shifted)
            return self.typed(shifted)
        close = self.by_lower.get(name.strip().lower(), [])
        if len(close) == 1:
            return Value(pl.col(close[0]), self.schema[close[0]])
        available = ", ".join(f"[{c}]" for c in list(self.schema)[:12])
        raise ExpressionError(f"There is no column called [{name}]. Available columns: {available}")

    def if_block(self) -> Value:
        branches = []
        while True:
            cond = self.as_bool(self.or_expr())
            self.expect("THEN", "after the IF condition")
            branches.append((cond, self.or_expr()))
            if not self.take("ELSEIF"):
                break
        fallback = self.or_expr() if self.take("ELSE") else Value(pl.lit(None), pl.Null)
        self.expect("ENDIF", "at the end of the IF")
        return self.branches(branches, fallback)

    def case_block(self) -> Value:
        branches = []
        while self.take("WHEN"):
            cond = self.as_bool(self.or_expr())
            self.expect("THEN", "after WHEN")
            branches.append((cond, self.or_expr()))
        if not branches:
            raise ExpressionError("CASE needs at least one WHEN ... THEN ...")
        fallback = self.or_expr() if self.take("ELSE") else Value(pl.lit(None), pl.Null)
        self.expect("END", "at the end of the CASE")
        return self.branches(branches, fallback)

    def branches(self, pairs: List[Tuple[pl.Expr, Value]], fallback: Value) -> Value:
        """All outcomes share one type. If they differ, text wins."""
        values = [v for _, v in pairs] + [fallback]
        kinds = {str(v.dtype) for v in values if v.dtype != pl.Null}
        if len(kinds) > 1 and not all(v.dtype == pl.Null or is_numeric(v.dtype) for v in values):
            values = [v if v.dtype == pl.Null else Value(self.as_text(v), pl.String) for v in values]
        chain: Any = pl
        for (cond, _), value in zip(pairs, values):
            chain = chain.when(cond).then(value.expr)
        return self.typed(chain.otherwise(values[-1].expr))

    def call(self, name: str) -> Value:
        args = []
        if not self.take(")"):
            while True:
                args.append(self.or_expr())
                if not self.take(","):
                    break
            self.expect(")", f"to close {name}(")
        entry = FUNCTIONS.get(name.lower())
        if entry is None:
            import difflib
            close = difflib.get_close_matches(name.lower(), FUNCTIONS, n=1)
            hint = f" Did you mean {FUNCTIONS[close[0]][3]}?" if close else ""
            raise ExpressionError(f"There is no function called {name}.{hint}")
        fn, low, high, shown = entry[:4]
        if len(args) < low or (high is not None and len(args) > high):
            need = f"{low}" if low == high else f"at least {low}" if high is None else f"{low} to {high}"
            raise ExpressionError(f"{shown} takes {need} value(s) but got {len(args)}. Usage: {entry[4]}")
        result = fn(self, args)
        return result if isinstance(result, Value) else self.typed(result)


# --------------------------------------------------------------------------- functions

FUNCTIONS: Dict[str, tuple] = {}
FUNCTION_DOCS: List[Dict[str, str]] = []


def function(usage: str, group: str, about: str, low: int, high: Optional[int], *aliases: str):
    """Register a function under the name in `usage`, plus any aliases. The UI lists these docs."""
    shown = usage.split("(")[0]

    def wrap(fn: Callable) -> Callable:
        for name in (shown, *aliases):
            FUNCTIONS[name.lower()] = (fn, low, high, shown, usage)
        FUNCTION_DOCS.append({"name": shown, "usage": usage, "group": group, "description": about})
        return fn
    return wrap


def _const(v: Value, what: str) -> Any:
    if not v.is_literal:
        raise ExpressionError(f"{what} must be a fixed value, not a column.")
    return v.literal


def _int(c: Compiler, v: Value) -> pl.Expr:
    return c.as_number(v).cast(pl.Int64, strict=False)


def _flag(args: List[Value], index: int) -> bool:
    return len(args) > index and bool(_const(args[index], "The ignore-case option"))


def _text_test(method: str) -> Callable:
    def run(c: Compiler, a: List[Value]) -> pl.Expr:
        text, find = c.as_text(a[0]), c.as_text(a[1])
        if _flag(a, 2):
            text, find = text.str.to_lowercase(), find.str.to_lowercase()
        return text.str.contains(find, literal=True) if method == "contains" else getattr(text.str, method)(find)
    return run


T, N, D, L, R = "Text", "Numbers", "Dates", "Logic", "Regex"

function("Contains(text, find, [ignore_case])", T, "True if the text includes the value", 2, 3)(_text_test("contains"))
function("StartsWith(text, find, [ignore_case])", T, "True if the text starts with the value", 2, 3)(_text_test("starts_with"))
function("EndsWith(text, find, [ignore_case])", T, "True if the text ends with the value", 2, 3)(_text_test("ends_with"))
function("Uppercase(text)", T, "ALL CAPITALS", 1, 1, "Upper")(lambda c, a: c.as_text(a[0]).str.to_uppercase())
function("Lowercase(text)", T, "all small letters", 1, 1, "Lower")(lambda c, a: c.as_text(a[0]).str.to_lowercase())
function("TitleCase(text)", T, "Capital At Each Word", 1, 1, "Proper")(lambda c, a: c.as_text(a[0]).str.to_titlecase())
function("Length(text)", T, "Number of characters", 1, 1, "Len")(lambda c, a: c.as_text(a[0]).str.len_chars().cast(pl.Int64))
function("Left(text, count)", T, "First characters", 2, 2)(lambda c, a: c.as_text(a[0]).str.head(_int(c, a[1])))
function("Right(text, count)", T, "Last characters", 2, 2)(lambda c, a: c.as_text(a[0]).str.tail(_int(c, a[1])))
function("Substring(text, start, [count])", T, "Part of the text. The first character is 0", 2, 3, "Substr", "Mid")(
    lambda c, a: c.as_text(a[0]).str.slice(_int(c, a[1]), _int(c, a[2]) if len(a) > 2 else None))
function("FindString(text, find)", T, "Position of the value, or -1", 2, 2, "IndexOf")(
    lambda c, a: c.as_text(a[0]).str.find(c.as_text(a[1]), literal=True).cast(pl.Int64).fill_null(-1))
function("Replace(text, find, new)", T, "Replace every match", 3, 3)(
    lambda c, a: c.as_text(a[0]).str.replace_all(c.as_text(a[1]), c.as_text(a[2]), literal=True))
function("ReplaceFirst(text, find, new)", T, "Replace the first match", 3, 3)(
    lambda c, a: c.as_text(a[0]).str.replace(c.as_text(a[1]), c.as_text(a[2]), literal=True))


def _trim(method: str) -> Callable:
    return lambda c, a: getattr(c.as_text(a[0]).str, method)(_const(a[1], "The characters to trim") if len(a) > 1 else None)


function("Trim(text, [characters])", T, "Remove spaces around the text", 1, 2)(_trim("strip_chars"))
function("TrimLeft(text, [characters])", T, "Remove spaces before the text", 1, 2, "LTrim")(_trim("strip_chars_start"))
function("TrimRight(text, [characters])", T, "Remove spaces after the text", 1, 2, "RTrim")(_trim("strip_chars_end"))
function("PadLeft(text, length, character)", T, "Fill the front to a fixed length", 3, 3)(
    lambda c, a: c.as_text(a[0]).str.pad_start(int(_const(a[1], "The length")), str(_const(a[2], "The fill character"))))
function("PadRight(text, length, character)", T, "Fill the end to a fixed length", 3, 3)(
    lambda c, a: c.as_text(a[0]).str.pad_end(int(_const(a[1], "The length")), str(_const(a[2], "The fill character"))))
function("ReverseString(text)", T, "Text backwards", 1, 1)(lambda c, a: c.as_text(a[0]).str.reverse())
function("GetWord(text, index)", T, "One word. The first word is 0", 2, 2)(
    lambda c, a: c.as_text(a[0]).str.extract_all(r"\S+").list.get(_int(c, a[1]), null_on_oob=True))
function("CountWords(text)", T, "Number of words", 1, 1)(lambda c, a: c.as_text(a[0]).str.count_matches(r"\S+").cast(pl.Int64))
function("Concat(a, b, ...)", T, "Join values, skipping blanks", 1, None)(
    lambda c, a: pl.concat_str([c.as_text(x) for x in a], ignore_nulls=True))
function("ToString(value, [decimals])", T, "Turn a value into text", 1, 2)(
    lambda c, a: c.as_text(a[0]) if len(a) < 2 else pl.format(
        "{}", c.as_number(a[0]).round(int(_const(a[1], "The decimals"))).cast(pl.Decimal(38, int(a[1].literal)), strict=False)))

function("ToNumber(text)", N, "Turn text into a number. $ , and % are understood", 1, 1)(lambda c, a: c.as_number(a[0]).cast(pl.Float64))
function("ToInteger(value)", N, "Whole number, decimals cut off", 1, 1)(lambda c, a: _int(c, a[0]))


def _round(c: Compiler, a: List[Value]) -> pl.Expr:
    digits = int(_const(a[1], "The decimals")) if len(a) > 1 else 0
    x = c.as_number(a[0])
    if digits >= 0:
        return x.cast(pl.Float64).round(digits, mode="half_away_from_zero")
    return (x / 10 ** -digits).round(0, mode="half_away_from_zero") * 10 ** -digits


function("Round(number, [decimals])", N, "Round. Use -2 for hundreds", 1, 2)(_round)
function("Ceil(number)", N, "Round up", 1, 1, "Ceiling")(lambda c, a: c.as_number(a[0]).cast(pl.Float64).ceil())
function("Floor(number)", N, "Round down", 1, 1)(lambda c, a: c.as_number(a[0]).cast(pl.Float64).floor())
function("Abs(number)", N, "Drop the minus sign", 1, 1)(lambda c, a: c.as_number(a[0]).abs())
function("Sqrt(number)", N, "Square root", 1, 1)(lambda c, a: c.as_number(a[0]).sqrt().fill_nan(None))
function("Pow(number, power)", N, "Raise to a power", 2, 2, "Power")(lambda c, a: c.as_number(a[0]).cast(pl.Float64).pow(c.as_number(a[1])))
function("Exp(number)", N, "e to the power", 1, 1)(lambda c, a: c.as_number(a[0]).exp())


def _log(base: Optional[float]) -> Callable:
    def run(c: Compiler, a: List[Value]) -> pl.Expr:
        x = c.as_number(a[0]).cast(pl.Float64)
        x = pl.when(x > 0).then(x)
        return x.log() if base is None else x.log(base)
    return run


function("Log(number)", N, "Natural logarithm", 1, 1, "Ln")(_log(None))
function("Log10(number)", N, "Base 10 logarithm", 1, 1)(_log(10))
function("Mod(number, divisor)", N, "Remainder", 2, 2)(
    lambda c, a: c.as_number(a[0]) % pl.when(c.as_number(a[1]) != 0).then(c.as_number(a[1])))
function("Sign(number)", N, "-1, 0 or 1", 1, 1)(lambda c, a: c.as_number(a[0]).sign())
function("Rand()", N, "Random number from 0 to 1", 0, 0, "Random")(
    lambda c, a: Value(pl.int_range(pl.len()).map_batches(_random, return_dtype=pl.Float64), pl.Float64))


def _random(s: pl.Series) -> pl.Series:
    import numpy as np
    return pl.Series(np.random.default_rng().random(len(s)))


def _extreme(pick: Callable) -> Callable:
    def run(c: Compiler, a: List[Value]) -> pl.Expr:
        if any(is_string(v.dtype) for v in a) and not any(is_numeric(v.dtype) for v in a):
            return pick([c.as_text(v) for v in a])
        return pick([v.expr if v.dtype.is_temporal() else c.as_number(v) for v in a])
    return run


function("Min(a, b, ...)", N, "Smallest of the values in this row", 1, None)(_extreme(pl.min_horizontal))
function("Max(a, b, ...)", N, "Largest of the values in this row", 1, None)(_extreme(pl.max_horizontal))
function("Average(a, b, ...)", N, "Mean of the values in this row", 1, None)(
    lambda c, a: pl.mean_horizontal([c.as_number(v) for v in a]))

function("IIF(condition, yes, no)", L, "Short form of IF THEN ELSE", 3, 3)(
    lambda c, a: c.branches([(c.as_bool(a[0]), a[1])], a[2]))


def _switch(c: Compiler, a: List[Value]) -> Value:
    if len(a) % 2:
        raise ExpressionError("Switch needs a value and default, then pairs of case and result.")
    return c.branches([(c.compare(a[0], "=", a[i]).expr, a[i + 1]) for i in range(2, len(a), 2)], a[1])


function("Switch(value, default, case1, result1, ...)", L, "Pick a result by matching a value", 4, None)(_switch)
function("Coalesce(a, b, ...)", L, "First value that is not null", 1, None, "IfNull")(
    lambda c, a: pl.coalesce([v.expr for v in a] if len({str(v.dtype) for v in a if v.dtype != pl.Null}) < 2 or
                             all(is_numeric(v.dtype) for v in a) else [c.as_text(v) for v in a]))
function("IsNull(value)", L, "True if there is no value", 1, 1)(lambda c, a: a[0].expr.is_null())
function("IsNotNull(value)", L, "True if there is a value", 1, 1)(lambda c, a: a[0].expr.is_not_null())
function("IsEmpty(value)", L, "True if null, blank or only spaces", 1, 1, "IsBlank")(
    lambda c, a: a[0].expr.is_null() | (c.as_text(a[0]).str.strip_chars() == ""))
function("IsNumber(value)", L, "True if the text is a number", 1, 1, "IsNumeric")(
    lambda c, a: a[0].expr.is_not_null() if is_numeric(a[0].dtype)
    else c.as_text(a[0]).str.strip_chars().str.contains(r"^[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?$").fill_null(False))


def _pattern(v: Value) -> str:
    pattern = _const(v, "The regex pattern")
    try:
        pl.Series(["x"]).str.contains(str(pattern))
    except Exception as exc:
        raise ExpressionError(f"The regex pattern is not valid: {str(exc).splitlines()[0]}")
    return str(pattern)


function("Regex_Match(text, pattern)", R, "True if the pattern is found", 2, 2)(
    lambda c, a: c.as_text(a[0]).str.contains(_pattern(a[1])))
function("Regex_Replace(text, pattern, new)", R, "Replace each match. Use $1 for a group", 3, 3)(
    lambda c, a: c.as_text(a[0]).str.replace_all(_pattern(a[1]), str(_const(a[2], "The replacement"))))
function("Regex_Extract(text, pattern, [group])", R, "The matching part, or one group of it", 2, 3)(
    lambda c, a: c.as_text(a[0]).str.extract(
        _pattern(a[1]), int(_const(a[2], "The group")) if len(a) > 2 else int(re.compile(a[1].literal).groups > 0)))
function("Regex_CountMatches(text, pattern)", R, "How many times the pattern is found", 2, 2)(
    lambda c, a: c.as_text(a[0]).str.count_matches(_pattern(a[1])).cast(pl.Int64))

_now = lambda: dt.datetime.now().replace(microsecond=0)
function("DateTimeNow()", D, "Date and time now", 0, 0)(lambda c, a: Value(pl.lit(_now()), pl.Datetime("us")))
function("DateTimeToday()", D, "Today's date", 0, 0)(lambda c, a: Value(pl.lit(dt.date.today()), pl.Date))
function("DateTimeUTC()", D, "Date and time now in UTC", 0, 0)(
    lambda c, a: Value(pl.lit(dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)), pl.Datetime("us")))
for _name, _part, _about in [("Year", "year", "Year number"), ("Quarter", "quarter", "1 to 4"), ("Month", "month", "1 to 12"),
                             ("Week", "week", "ISO week number"), ("Day", "day", "Day of the month"),
                             ("Weekday", "weekday", "1 is Monday, 7 is Sunday")]:
    function(f"DateTime{_name}(date)", D, _about, 1, 1)(
        lambda c, a, part=_part: getattr(c.as_datetime(a[0]).dt, part)().cast(pl.Int64))
for _name, _part in [("Hour", "hour"), ("Minute", "minute"), ("Second", "second")]:
    function(f"DateTime{_name}(date)", D, f"The {_part}", 1, 1)(
        lambda c, a, part=_part: getattr(c.as_datetime(a[0]).cast(pl.Datetime("us")).dt, part)().cast(pl.Int64))

_UNITS = {"year": "y", "month": "mo", "week": "w", "day": "d", "hour": "h", "minute": "m", "second": "s", "quarter": "q"}


def _unit(v: Value) -> str:
    unit = str(_const(v, "The unit")).lower().rstrip("s")
    if unit not in _UNITS:
        raise ExpressionError(f"The unit must be one of: {', '.join(_UNITS)}.")
    return unit


def _date_add(c: Compiler, a: List[Value]) -> pl.Expr:
    unit = _unit(a[2])
    base = c.as_datetime(a[0])
    if unit in ("hour", "minute", "second"):
        base = base.cast(pl.Datetime("us"))
    return base.dt.offset_by(pl.format("{}" + _UNITS[unit], _int(c, a[1])))


def _date_diff(c: Compiler, a: List[Value]) -> pl.Expr:
    later, earlier = c.as_datetime(a[0]).cast(pl.Datetime("us")), c.as_datetime(a[1]).cast(pl.Datetime("us"))
    unit = _unit(a[2])
    if unit in ("month", "quarter", "year"):
        months = (later.dt.year().cast(pl.Int64) - earlier.dt.year()) * 12 + later.dt.month() - earlier.dt.month()
        # Only whole months count: Jan 31 to Feb 1 is 0 months.
        moved = earlier.dt.offset_by(pl.format("{}mo", months))
        months = months - ((months > 0) & (moved > later)).cast(pl.Int64) + ((months < 0) & (moved < later)).cast(pl.Int64)
        size = {"month": 1, "quarter": 3, "year": 12}[unit]
        return (months / size).cast(pl.Int64)
    seconds = (later - earlier).dt.total_seconds()
    return (seconds / {"week": 604800, "day": 86400, "hour": 3600, "minute": 60, "second": 1}[unit]).cast(pl.Int64)


function("DateTimeAdd(date, amount, unit)", D, 'Move a date, for example 3, "months"', 3, 3)(_date_add)
function("DateTimeDiff(later, earlier, unit)", D, 'Whole units between two dates', 3, 3)(_date_diff)
function("DateTimeTrim(date, unit)", D, "Start of the month, week, year...", 2, 2)(
    lambda c, a: c.as_datetime(a[0]).dt.truncate("1" + _UNITS[_unit(a[1])]))
function("DateTimeFormat(date, format)", D, 'Date as text, for example "%d %b %Y"', 2, 2)(
    lambda c, a: c.as_datetime(a[0]).dt.to_string(date_format(str(_const(a[1], "The format")))))


def _date_parse(c: Compiler, a: List[Value]) -> pl.Expr:
    text = c.as_text(a[0])
    if len(a) < 2:
        return c.as_datetime(Value(text, pl.String))
    fmt = date_format(str(_const(a[1], "The format")))
    if any(code in fmt for code in ("%H", "%I", "%M", "%S", "%T", "%R")):
        return text.str.strptime(pl.Datetime("us"), fmt, strict=False)
    return text.str.strptime(pl.Date, fmt, strict=False).cast(pl.Datetime("us"))


function("DateTimeParse(text, [format])", D, 'Text to a date, for example "%d/%m/%Y"', 1, 2)(_date_parse)
function("ToDate(value)", D, "Text or date and time to a date", 1, 1)(lambda c, a: c.as_datetime(a[0]).cast(pl.Date))

_WORD_CODES = [("yyyy", "%Y"), ("yy", "%y"), ("MMMM", "%B"), ("MMM", "%b"), ("MM", "%m"), ("dddd", "%A"), ("ddd", "%a"),
               ("dd", "%d"), ("HH", "%H"), ("hh", "%I"), ("mm", "%M"), ("ss", "%S"), ("tt", "%p")]


def date_format(fmt: str) -> str:
    """Accept both %Y-%m-%d and yyyy-MM-dd."""
    if "%" in fmt:
        return fmt
    codes = dict(_WORD_CODES)
    return re.sub("|".join(w for w, _ in _WORD_CODES), lambda m: codes[m.group()], fmt)


# --------------------------------------------------------------------------- entry points

def compile_expression(source: str, df: pl.DataFrame, **kwargs: Any) -> Value:
    """Parse `source` against the columns of `df`. Raises ExpressionError with a readable message."""
    return Compiler(source, df, **kwargs).compile()


def compile_condition(source: str, df: pl.DataFrame, **kwargs: Any) -> pl.Expr:
    compiler = Compiler(source, df, **kwargs)
    return compiler.as_bool(compiler.compile())
