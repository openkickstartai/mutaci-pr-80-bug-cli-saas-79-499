#!/usr/bin/env python3
"""MutaCI - PR-level incremental mutation testing engine."""
import ast, subprocess, sys, os, json
import click

MUTATIONS = {
    ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div,
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
    ast.Lt: ast.GtE, ast.Gt: ast.LtE, ast.LtE: ast.Gt, ast.GtE: ast.Lt,
}


def _repl(op):
    for k, v in MUTATIONS.items():
        if isinstance(op, k):
            return v()
    return None


class Mutator(ast.NodeTransformer):
    def __init__(self, target=-1, lines=None):
        self.target = target
        self.idx = 0
        self.lines = lines
        self.info = None

    def _in(self, n):
        return self.lines is None or getattr(n, "lineno", 0) in self.lines

    def _try_mutate(self, node, op_attr, op, i=None):
        r = _repl(op)
        if not r or not self._in(node):
            return
        if self.idx == self.target:
            self.info = (node.lineno, type(op).__name__, type(r).__name__)
            if i is not None:
                getattr(node, op_attr)[i] = r
            else:
                setattr(node, op_attr, r)
        self.idx += 1

    def visit_BinOp(self, node):
        self.generic_visit(node)
        self._try_mutate(node, "op", node.op)
        return node

    def visit_Compare(self, node):
        self.generic_visit(node)
        for i, op in enumerate(node.ops):
            self._try_mutate(node, "ops", op, i)
        return node


def changed_lines(path):
    try:
        r = subprocess.run(
            ["git", "diff", "HEAD~1", "--unified=0", "--", path],
            capture_output=True, text=True, timeout=10,
        )
        lines = set()
        for line in r.stdout.splitlines():
            if line.startswith("@@"):
                p = line.split("+")[1].split(" ")[0].split(",")
                s, c = int(p[0]), int(p[1]) if len(p) > 1 else 1
                lines.update(range(s, s + c))
        return lines if lines else None
    except Exception:
        return None


def run(source_path, test_cmd, incremental=False, max_mutants=50):
    with open(source_path) as f:
        source = f.read()
    lines = changed_lines(source_path) if incremental else None
    counter = Mutator(lines=lines)
    counter.visit(ast.parse(source))
    total = min(counter.idx, max_mutants)
    killed, survived, survivors = 0, 0, []
    for i in range(total):
        m = Mutator(target=i, lines=lines)
        tree = m.visit(ast.parse(source))
        ast.fix_missing_locations(tree)
        try:
            code = ast.unparse(tree)
        except Exception:
            killed += 1
            continue
        with open(source_path, "w") as f:
            f.write(code)
        try:
            r = subprocess.run(test_cmd, shell=True, capture_output=True, timeout=30)
            if r.returncode != 0:
                killed += 1
            else:
                survived += 1
                if m.info:
                    survivors.append(m.info)
        except subprocess.TimeoutExpired:
            killed += 1
        finally:
            with open(source_path, "w") as f:
                f.write(source)
    score = (killed / total * 100) if total > 0 else 100.0
    return {"total": total, "killed": killed, "survived": survived,
            "score": round(score, 1), "survivors": survivors}


@click.command()
@click.argument("source")
@click.option("--test-cmd", default="pytest -x -q", help="Test command to run")
@click.option("--incremental", is_flag=True, help="Only mutate git-changed lines")
@click.option("--max-mutants", default=50, help="Max mutants per run (free: 50)")
@click.option("--json-output", is_flag=True, help="Output as JSON")
@click.option("--threshold", default=80.0, help="Min mutation score to pass")
def cli(source, test_cmd, incremental, max_mutants, json_output, threshold):
    """MutaCI - Catch the bugs your coverage misses."""
    if max_mutants > 50:
        click.echo("\u26a1 Unlimited mutants requires MutaCI Pro ($79/mo) https://mutaci.dev/pricing")
        max_mutants = 50
    result = run(source, test_cmd, incremental, max_mutants)
    if json_output:
        click.echo(json.dumps(result, indent=2))
        sys.exit(0 if result["score"] >= threshold else 1)
    click.echo(f"\n\U0001f9ec MutaCI Results for {source}")
    click.echo(f"   Mutants: {result['total']} | Killed: {result['killed']} | Survived: {result['survived']}")
    click.echo(f"   Mutation Score: {result['score']}%")
    if result["survivors"]:
        click.echo("\n   \u26a0\ufe0f  Surviving mutants (weak tests!):")
        for s in result["survivors"]:
            click.echo(f"      Line {s[0]}: {s[1]} \u2192 {s[2]}")
    if result["score"] < threshold:
        click.echo(f"\n   \u274c Below threshold ({threshold}%)")
        sys.exit(1)
    click.echo(f"\n   \u2705 Above threshold ({threshold}%)")


if __name__ == "__main__":
    cli()
