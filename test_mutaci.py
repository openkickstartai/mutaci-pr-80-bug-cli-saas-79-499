"""Tests for MutaCI mutation testing engine."""
import ast
import os
import tempfile

from mutaci import Mutator, _repl, run, changed_lines


def test_mutation_operators():
    """Verify all operator replacements produce correct types."""
    assert isinstance(_repl(ast.Add()), ast.Sub)
    assert isinstance(_repl(ast.Sub()), ast.Add)
    assert isinstance(_repl(ast.Mult()), ast.Div)
    assert isinstance(_repl(ast.Eq()), ast.NotEq)
    assert isinstance(_repl(ast.NotEq()), ast.Eq)
    assert isinstance(_repl(ast.Lt()), ast.GtE)
    assert isinstance(_repl(ast.Gt()), ast.LtE)
    assert isinstance(_repl(ast.LtE()), ast.Gt)
    assert isinstance(_repl(ast.GtE()), ast.Lt)
    assert _repl(ast.Load()) is None
    assert _repl(ast.Store()) is None


def test_mutant_counting():
    """Count mutable nodes in source code."""
    code = "x = a + b\ny = c - d\nz = a == b\nw = a < b"
    m = Mutator()
    m.visit(ast.parse(code))
    assert m.idx == 4  # +, -, ==, <


def test_mutant_counting_with_line_filter():
    """Only count mutations on specified lines."""
    code = "x = a + b\ny = c - d\nz = a == b\n"
    m = Mutator(lines={1})
    m.visit(ast.parse(code))
    assert m.idx == 1  # only `+` on line 1

    m2 = Mutator(lines={2})
    m2.visit(ast.parse(code))
    assert m2.idx == 1  # only `-` on line 2

    m3 = Mutator(lines={99})
    m3.visit(ast.parse(code))
    assert m3.idx == 0  # no mutations on nonexistent line


def test_mutation_application():
    """Verify a mutation is actually applied to the AST."""
    code = "result = a + b\n"
    m = Mutator(target=0)
    tree = m.visit(ast.parse(code))
    ast.fix_missing_locations(tree)
    output = ast.unparse(tree)
    assert "-" in output
    assert m.info is not None
    assert m.info[1] == "Add"
    assert m.info[2] == "Sub"


def test_full_mutation_run_killed():
    """Integration test: mutant is killed by strong tests."""
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "example.py")
        tst = os.path.join(d, "run_test.py")
        with open(src, "w") as f:
            f.write("def add(a, b):\n    return a + b\n")
        with open(tst, "w") as f:
            f.write(f"import sys; sys.path.insert(0, r'{d}')\n")
            f.write("from example import add\n")
            f.write("assert add(2, 3) == 5\n")
            f.write("assert add(-1, 1) == 0\n")
        result = run(src, f"python {tst}", max_mutants=10)
        assert result["total"] == 1
        assert result["killed"] == 1
        assert result["survived"] == 0
        assert result["score"] == 100.0


def test_full_mutation_run_survived():
    """Integration test: mutant survives with weak test."""
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "example.py")
        tst = os.path.join(d, "run_test.py")
        with open(src, "w") as f:
            f.write("def add(a, b):\n    return a + b\n")
        with open(tst, "w") as f:
            f.write(f"import sys; sys.path.insert(0, r'{d}')\n")
            f.write("from example import add\n")
            f.write("assert add(0, 0) == 0\n")  # 0+0==0-0, mutant survives!
        result = run(src, f"python {tst}", max_mutants=10)
        assert result["total"] == 1
        assert result["survived"] == 1
        assert result["score"] == 0.0
        assert len(result["survivors"]) == 1


def test_changed_lines_no_git():
    """Gracefully handle missing git repo."""
    result = changed_lines("/nonexistent/path/file.py")
    assert result is None


def test_empty_source():
    """Handle source with no mutable operations."""
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "empty.py")
        with open(src, "w") as f:
            f.write("x = 'hello'\nprint(x)\n")
        result = run(src, "python -c 'pass'", max_mutants=10)
        assert result["total"] == 0
        assert result["score"] == 100.0
