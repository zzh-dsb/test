# 天气预报 MCP 服务

一个简单的 MCP（Model Context Protocol）天气服务，基于 [Open-Meteo](https://open-meteo.com) 免费 API，**无需注册、无需 API Key**。接入后可以在支持 MCP 的 AI 客户端里直接查询实时天气和未来预报。

## 功能

| 工具 | 参数 | 说明 |
| --- | --- | --- |
| `get_current_weather` | `city` | 查询城市实时天气：天气现象、气温、体感、湿度、降水、风速风向 |
| `get_weather_forecast` | `city`、`days`（1-7，默认 3） | 查询未来几天的预报：天气、最高/最低温、降水概率 |

城市名支持中英文，例如「北京」「杭州」「Shanghai」。

## 文件结构

```
.
├── server.py          # MCP 服务实现（stdio）
├── requirements.txt   # 依赖
├── chatmcp.yaml       # ChatMCP 客户端配置示例
└── README.md
```

## 安装

需要 Python 3.10 及以上版本。

```bash
pip install -r requirements.txt
```

## 运行

```bash
python server.py
```

服务通过 stdio 与客户端通信，单独运行会等待客户端输入，属于正常现象。

## 接入 ChatMCP

把 `chatmcp.yaml` 里的 `mcpServers` 配置加入 ChatMCP 的配置文件，并确保 `server.py` 的路径正确：

```yaml
mcpServers:
  weather:
    command: python
    args:
      - server.py
```

如果 `python` 不在 PATH，把 `command` 改成解释器的绝对路径，例如 Windows 下的 `C:\Users\you\anaconda3\python.exe`。

## 接入其他 MCP 客户端

Claude Desktop 等客户端使用 JSON 配置，内容等价：

```json
{
  "mcpServers": {
    "weather": {
      "command": "python",
      "args": ["D:\\path\\to\\weather-mcp\\server.py"]
    }
  }
}
```

## 调用示例

对助手说：

- 「北京现在天气怎么样？」
- 「帮我查一下杭州未来 5 天的天气」
- 「上海明天会下雨吗？」

工具返回示例：

```
📍 北京·北京市·中国
天气：晴
气温：8.5°C（体感 6.1°C）
湿度：32%
降水：0.0mm
风速：11.2km/h（西北风）
观测时间：2026-11-26 14:00
```

```
📍 杭州·浙江省·中国 · 未来 3 天预报
11-26 周四 | 局部多云 | 9.0~17.2°C | 降水概率 10%
11-27 周五 | 小雨 | 11.3~15.8°C | 降水概率 70%
11-28 周六 | 阴 | 10.1~14.6°C | 降水概率 20%
```

## 数据来源与限制

- 数据来自 Open-Meteo 的 [Geocoding API](https://open-meteo.com/en/docs/geocoding-api) 与 [Forecast API](https://open-meteo.com/en/docs)。
- 免费额度适用于非商业用途，商用请查看 Open-Meteo 的授权条款。
- 城市名解析取匹配度最高的一个结果；同名城市可通过更完整的名称（如「杭州」「Hangzhou」）区分。
- 服务不缓存数据，每次调用都会实时请求上游接口。
