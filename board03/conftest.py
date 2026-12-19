import functools
import importlib
from pathlib import Path
from types import ModuleType

import pytest  # このファイルは実行するものではない。pytest がテストを集める前に自動で読み込む

import bench  # spec/bench.py。pyproject.toml の pythonpath で読める


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:  # pytest がテスト関数 1 つごとに呼ぶ。名前は pytest の決まり
	if 'ckt' in metafunc.fixturenames:  # 引数に ckt を持つテストだけが対象
		found = candidates(metafunc.module.__name__.removeprefix('test_'))  # test_resonance.py なら design/resonance*.py を全部読み込む
		metafunc.parametrize('ckt', found, ids=[bench.name(m) for m in found])  # 候補の数だけテストを増やす。test_light_20w[resonance20] のように候補名が付く


@functools.cache  # テスト関数ごとに同じフォルダを読み直さない
def candidates(kind: str) -> tuple[ModuleType, ...]:
	design = Path(__file__).parent / 'design'
	return tuple(importlib.import_module('design.' + f.stem) for f in sorted(design.glob(kind + '[0-9]*.py')))
