import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from garden_db import GardenDB  # noqa: E402
from garden_engine import GardenEngine  # noqa: E402
from runner_backends import MockRunner  # noqa: E402


def make_engine(seed=1):
    """Fresh engine on a throwaway DB (never touches data/garden.sqlite3)."""
    d = tempfile.mkdtemp(prefix="zen_test_")
    return GardenEngine(GardenDB(os.path.join(d, "t.sqlite3")), MockRunner(seed=seed))
