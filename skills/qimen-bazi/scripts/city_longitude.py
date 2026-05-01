"""城市经度查表。

数据源：city-longitude.json（35 个中国主要城市），从 tt-qimen 同步。

设计：
    - 用户输入的城市名通过模糊匹配（拼音 / 中文别名）→ 经度
    - 未匹配时返回 None，调用方决定是否兜底（如默认北京 116.41）
"""

from __future__ import annotations

from functools import lru_cache
from typing import Optional, Iterable, Tuple

from data_loader import load_json


STANDARD_MERIDIAN_BEIJING = 120.0


# 中文常用名 → 拼音 key 的别名表（让用户能用中文输入）
_CN_ALIAS: dict[str, str] = {
    "北京": "beijing",
    "上海": "shanghai",
    "天津": "tianjin",
    "重庆": "chongqing",
    "石家庄": "shijiazhuang",
    "太原": "taiyuan",
    "呼和浩特": "hohhot",
    "沈阳": "shenyang",
    "长春": "changchun",
    "哈尔滨": "harbin",
    "南京": "nanjing",
    "杭州": "hangzhou",
    "合肥": "hefei",
    "福州": "fuzhou",
    "南昌": "nanchang",
    "济南": "jinan",
    "台北": "taipei",
    "郑州": "zhengzhou",
    "武汉": "wuhan",
    "长沙": "changsha",
    "广州": "guangzhou",
    "南宁": "nanning",
    "海口": "haikou",
    "成都": "chengdu",
    "贵阳": "guiyang",
    "昆明": "kunming",
    "拉萨": "lhasa",
    "西安": "xian",
    "兰州": "lanzhou",
    "西宁": "xining",
    "银川": "yinchuan",
    "乌鲁木齐": "urumqi",
    "香港": "hongkong",
    "澳门": "macau",
}


@lru_cache(maxsize=1)
def _city_table() -> dict[str, float]:
    return load_json("city-longitude.json")


def get_city_longitude(city: str) -> Optional[float]:
    """根据用户输入的城市名（中文或拼音）查询经度。

    Args:
        city: 城市名，支持中文（"北京"）或拼音（"beijing"），不区分大小写。

    Returns:
        经度（°E 为正值），未匹配时返回 None。
    """

    if not city or not isinstance(city, str):
        return None

    key = city.strip().lower()
    table = _city_table()

    if key in table:
        return float(table[key])

    cn_key = _CN_ALIAS.get(city.strip())
    if cn_key is not None:
        return float(table[cn_key])

    return None


def list_cities() -> list[Tuple[str, str, float]]:
    """列出所有已知城市：(中文名, 拼音, 经度)。"""

    table = _city_table()
    cn_by_pinyin = {pinyin: cn for cn, pinyin in _CN_ALIAS.items()}
    return [
        (cn_by_pinyin.get(pinyin, pinyin), pinyin, float(lon))
        for pinyin, lon in table.items()
    ]
