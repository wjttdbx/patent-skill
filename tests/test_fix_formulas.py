from pathlib import Path
import importlib.util


MODULE_PATH = Path(__file__).parents[1] / "tools" / "fix_formulas.py"
SPEC = importlib.util.spec_from_file_location("fix_formulas", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def test_explicit_math_fence_is_converted() -> None:
    source = "```math\ny = αxₘₐₓ + ν̇²\n```"
    result = MODULE.process_markdown(source)
    assert result.startswith("$$\n")
    assert r"\alpha" in result
    assert r"_{\text{max}}" in result
    assert r"\dot{\nu}^{2}" in result


def test_language_code_fence_is_preserved() -> None:
    source = "```python\ny = a + b * c\n```"
    assert MODULE.process_markdown(source) == source


def test_unclosed_fence_is_preserved() -> None:
    source = "before\n```math\ny = x + 1"
    assert MODULE.process_markdown(source) == source
