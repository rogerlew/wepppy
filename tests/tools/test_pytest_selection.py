"""Exercise selection through real pytest sessions without native simulations."""
import os
from pathlib import Path
import subprocess
import sys

import pytest

pytestmark = pytest.mark.unit
ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("opt_in", [False, True])
def test_disturbed_matrix_selection_preserves_lightweight_contracts(tmp_path, opt_in):
    (tmp_path / 'test_sample.py').write_text('''
from pathlib import Path
import pytest

def test_contract():
    Path('contract-ran').touch()

@pytest.mark.disturbed_matrix
class TestNativeMatrix:
    def test_simulation(self):
        Path('native-ran').touch()
    def test_summary(self):
        assert Path('native-ran').exists()
''')
    environment = dict(os.environ, PYTHONPATH=str(ROOT), PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
    environment.pop('PYTEST_ADDOPTS', None)
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', '-p', 'tests.pytest_selection', '-q',
         *(['--run-disturbed-matrix'] if opt_in else [])],
        cwd=tmp_path, env=environment, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / 'contract-ran').exists()
    assert (tmp_path / 'native-ran').exists() is opt_in
    assert ('3 passed' if opt_in else '1 passed, 2 deselected') in result.stdout


@pytest.fixture
def discovery(tmp_path):
    """Run the real plugin in a tiny checkout, including its path matching."""
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "__init__.py").touch()
    (tests / "pytest_selection.py").write_bytes((ROOT / "tests/pytest_selection.py").read_bytes())
    for folder in ("rq", "disturbed", "soils", "scripts"):
        (tests / folder).mkdir()
    (tests / "disturbed/test_disturbed_matrix.py").write_text("def test_native(): pass\n")
    (tests / "scripts/test_deploy_production_execution.py").write_text("def test_deploy(): pass\n")
    (tests / "soils/test_native_capacity_integration.py").write_text(
        "def test_real_disturbed_and_spawn_argument_preparation(): pass\n"
        "def test_other_writer(): pass\n"
    )
    (tests / "rq/test_optional_discord_imports.py").write_text("""
import pytest

@pytest.mark.parametrize("state", ["missing_token", "configured"])
def test_task_imports_with_optional_discord(state): pass

def test_other_contract(): pass
""")

    (tests / "conftest.py").write_text("pytest_plugins = ['tests.pytest_selection']\n")

    def run(*args, command=("-m", "pytest", "-p", "tests.pytest_selection", "-v")):
        environment = dict(os.environ, PYTHONPATH=str(tmp_path), PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
        environment["COVERAGE_FILE"] = str(tmp_path / ".coverage")
        environment.pop("PYTEST_ADDOPTS", None)
        return subprocess.run(
            [sys.executable, *command, *args],
            cwd=tmp_path, env=environment, capture_output=True, text=True, timeout=30,
        )

    return run


@pytest.mark.parametrize("args,full,native", [
    (["tests"], False, False),
    (["."], False, False),
    ([], False, False),
    (["tests/", "--run-disturbed-matrix"], False, True),
    (["tests", "--full-suite"], True, False),
    (["tests", "--full-suite", "--run-disturbed-matrix"], True, True),
    (["tests", "--lf"], True, False),
    (["tests", "-m", "not nonexistent"], True, False),
])
def test_broad_selection_and_native_opt_in_are_independent(discovery, args, full, native):
    result = discovery(*args)
    assert result.returncode == 0, result.stdout + result.stderr
    for name in ("test_other_contract", "test_real_disturbed_and_spawn_argument_preparation", "missing_token]"):
        assert f"{name} PASSED" in result.stdout
    for name in ("test_deploy", "test_other_writer", "configured]"):
        assert (f"{name} PASSED" in result.stdout) is full
    assert ("test_native PASSED" in result.stdout) is native


@pytest.mark.parametrize("args", [
    ["tests/rq"],
    ["tests/rq/test_optional_discord_imports.py"],
    ["tests/rq/test_optional_discord_imports.py::test_task_imports_with_optional_discord[configured]"],
    ["tests", "-k", "configured"],
])
def test_explicit_selection_runs_deferred_cases(discovery, args):
    result = discovery(*args)
    assert result.returncode == 0, result.stdout + result.stderr
    assert ("1 passed" if "configured" in args[-1] else "3 passed") in result.stdout


def test_renamed_example_fails_broad_collection(discovery, tmp_path):
    module = tmp_path / "tests/rq/test_optional_discord_imports.py"
    module.write_text(module.read_text().replace("missing_token", "changed"))
    result = discovery("tests")
    assert result.returncode == pytest.ExitCode.USAGE_ERROR
    assert "Missing broad examples" in result.stderr and "missing_token" in result.stderr


@pytest.mark.parametrize("coverage", ["--cov", "--cov=tests"])
def test_nightly_coverage_keeps_all_domain_cases(discovery, coverage):
    result = discovery("tests", "-p", "pytest_cov.plugin", coverage, "--cov-report=")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "6 passed" in result.stdout


@pytest.mark.parametrize("workers", [1, 2])
def test_sharded_inventory_includes_entirely_deferred_files(discovery, tmp_path, workers):
    tools = tmp_path / "tools"
    tools.mkdir()
    script = tools / "run_pytest_sharded.py"
    script.write_bytes((ROOT / "tools" / script.name).read_bytes())
    result = discovery("--workers", str(workers), "--", "tests", command=(str(script),))
    assert result.returncode == 0, result.stdout + result.stderr
    assert ("6 passed" if workers == 1 else "Total tests: 6") in result.stdout


def test_isolation_repeat_matches_full_file_inventory(discovery, tmp_path):
    module = tmp_path / "check_test_isolation.py"
    module.write_bytes((ROOT / "tools" / module.name).read_bytes())
    worker = """
from check_test_isolation import run_pytest_worker
_, code = run_pytest_worker(dict(targets=['tests'], enable_state_scan=False))
raise SystemExit(code)
"""
    result = discovery(command=("-c", worker))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "6 passed" in result.stdout
