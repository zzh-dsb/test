"""简单的天气预报 MCP 服务。

数据来源：Open-Meteo（https://open-meteo.com），免费、无需 API Key。

提供两个工具：
- get_current_weather(city)            查询城市实时天气
- get_weather_forecast(city, days=3)   查询未来 1-7 天预报

运行方式（stdio）：
    python server.py
"""

from __future__ import annotations

from datetime import datetime

import httpx
from mcp.server.mcpserver import MCPServer

mcp = MCPServer(
    "weather",
    instructions="查询城市实时天气与多日预报。城市支持中英文名称，例如「北京」「Shanghai」。",
)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT = 20.0

# WMO 天气代码，参考 https://open-meteo.com/en/docs
WMO_CODES = {
    0: "晴",
    1: "大致晴朗",
    2: "局部多云",
    3: "阴",
    45: "有雾",
    48: "雾凇",
    51: "小毛毛雨",
    53: "毛毛雨",
    55: "大毛毛雨",
    56: "冻毛毛雨",
    57: "强冻毛毛雨",
    61: "小雨",
    63: "中雨",
    65: "大雨",
    66: "冻雨",
    67: "强冻雨",
    71: "小雪",
    73: "中雪",
    75: "大雪",
    77: "米雪",
    80: "小阵雨",
    81: "阵雨",
    82: "强阵雨",
    85: "小阵雪",
    86: "强阵雪",
    95: "雷阵雨",
    96: "雷阵雨伴小冰雹",
    99: "雷阵雨伴大冰雹",
}

WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


async def _get_json(url: str, params: dict) -> dict:
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()


async def _locate(city: str) -> dict:
    """把城市名解析成经纬度；找不到时抛 LookupError。"""
    data = await _get_json(
        GEOCODING_URL,
        {"name": city.strip(), "count": 1, "language": "zh", "format": "json"},
    )
    results = data.get("results") or []
    if not results:
        raise LookupError(f"未找到城市「{city}」，请尝试更完整的名称，例如「杭州」或「Hangzhou」。")

    hit = results[0]
    return {
        "name": hit.get("name") or city,
        "admin": hit.get("admin1") or "",
        "country": hit.get("country") or "",
        "latitude": hit["latitude"],
        "longitude": hit["longitude"],
    }


def _place_label(place: dict) -> str:
    parts = [place["name"]]
    if place["admin"] and place["name"] not in place["admin"]:
        parts.append(place["admin"])
    if place["country"] and place["country"] not in parts:
        parts.append(place["country"])
    return "·".join(parts)


def _describe(code: int | None) -> str:
    return WMO_CODES.get(code, f"未知天气（代码 {code}）")


def _wind_direction(degrees: float | None) -> str:
    if degrees is None:
        return "未知"
    directions = ["北", "东北", "东", "东南", "南", "西南", "西", "西北"]
    index = round((degrees % 360) / 45) % 8
    return f"{directions[index]}风"


def _format_time(value: str) -> str:
    try:
        return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        return value or "未知"


@mcp.tool()
async def get_current_weather(city: str) -> str:
    """查询指定城市的实时天气。

    Args:
        city: 城市名称，支持中英文，例如「北京」「Shanghai」「杭州」。
    """
    try:
        place = await _locate(city)
        data = await _get_json(
            FORECAST_URL,
            {
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": (
                    "temperature_2m,relative_humidity_2m,apparent_temperature,"
                    "precipitation,weather_code,wind_speed_10m,wind_direction_10m"
                ),
                "timezone": "auto",
            },
        )
    except LookupError as exc:
        return str(exc)
    except httpx.HTTPError as exc:
        return f"天气服务请求失败：{exc}"

    current = data.get("current") or {}
    units = data.get("current_units") or {}
    temperature_unit = units.get("temperature_2m", "°C")
    wind_unit = units.get("wind_speed_10m", "km/h")
    precipitation_unit = units.get("precipitation", "mm")

    return "\n".join(
        [
            f"📍 {_place_label(place)}",
            f"天气：{_describe(current.get('weather_code'))}",
            f"气温：{current.get('temperature_2m')}{temperature_unit}"
            f"（体感 {current.get('apparent_temperature')}{temperature_unit}）",
            f"湿度：{current.get('relative_humidity_2m')}%",
            f"降水：{current.get('precipitation')}{precipitation_unit}",
            f"风速：{current.get('wind_speed_10m')}{wind_unit}"
            f"（{_wind_direction(current.get('wind_direction_10m'))}）",
            f"观测时间：{_format_time(current.get('time', ''))}",
        ]
    )


@mcp.tool()
async def get_weather_forecast(city: str, days: int = 3) -> str:
    """查询指定城市未来几天的天气预报。

    Args:
        city: 城市名称，支持中英文，例如「北京」「Shanghai」「杭州」。
        days: 预报天数，取值范围 1-7，默认 3。
    """
    days = max(1, min(7, int(days)))
    try:
        place = await _locate(city)
        data = await _get_json(
            FORECAST_URL,
            {
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "daily": (
                    "weather_code,temperature_2m_max,temperature_2m_min,"
                    "precipitation_probability_max"
                ),
                "forecast_days": days,
                "timezone": "auto",
            },
        )
    except LookupError as exc:
        return str(exc)
    except httpx.HTTPError as exc:
        return f"天气服务请求失败：{exc}"

    daily = data.get("daily") or {}
    dates = daily.get("time") or []
    codes = daily.get("weather_code") or []
    highs = daily.get("temperature_2m_max") or []
    lows = daily.get("temperature_2m_min") or []
    rains = daily.get("precipitation_probability_max") or []

    lines = [f"📍 {_place_label(place)} · 未来 {len(dates)} 天预报"]
    for index, date in enumerate(dates):
        try:
            day = datetime.strptime(date, "%Y-%m-%d")
            label = f"{day:%m-%d} {WEEKDAYS[day.weekday()]}"
        except ValueError:
            label = date

        code = codes[index] if index < len(codes) else None
        high = highs[index] if index < len(highs) else "-"
        low = lows[index] if index < len(lows) else "-"
        rain = rains[index] if index < len(rains) else "-"
        lines.append(f"{label} | {_describe(code)} | {low}~{high}°C | 降水概率 {rain}%")

    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run()
