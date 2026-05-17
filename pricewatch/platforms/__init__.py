"""平台注册与工厂"""

from typing import Optional
from .base import BasePlatform
from .taobao import Taobao
from .jd import JD
from .pdd import PDD

# 平台注册表
_PLATFORMS: dict[str, type[BasePlatform]] = {
    "taobao": Taobao,
    "jd": JD,
    "pdd": PDD,
}

# 中文别名映射
_ALIASES: dict[str, str] = {
    "淘宝": "taobao",
    "tb": "taobao",
    "京东": "jd",
    "jdcom": "jd",
    "拼多多": "pdd",
    "pinduoduo": "pdd",
}


def get_platform(code: str) -> Optional[BasePlatform]:
    """根据代码获取平台实例"""
    code = _ALIASES.get(code, code)
    cls = _PLATFORMS.get(code)
    return cls() if cls else None


def all_platforms() -> list[BasePlatform]:
    """获取所有平台实例"""
    return [cls() for cls in _PLATFORMS.values()]


def platform_names() -> list[tuple[str, str]]:
    """返回 [(代码, 中文名), ...]"""
    return [(p.code, p.name) for p in all_platforms()]
