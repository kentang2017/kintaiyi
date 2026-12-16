"""
kintaiyi - Python 太乙神數排盤工具

A Python library for Taiyi Shenshu (太乙神數) divination calculations,
one of the three great ancient Chinese divination systems alongside
Qimen Dunjia and Liuren.
"""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _pkg_version

try:
    __version__: str = _pkg_version("kintaiyi")
except PackageNotFoundError:  # running from a source checkout without installed metadata
    __version__ = "0.0.0.dev0"

__all__: list[str] = [
    "kintaiyi",
    "config",
    "jieqi",
    "chart",
    "taiyidict",
    "taiyimishu",
    "taiyi_life_dict",
    "historytext",
    "ruler",
    "kinliuren",
    "cerebras_client",
    "cli",
]
