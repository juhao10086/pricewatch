# PriceWatch 🛒

**跨平台电商比价与价格监控工具** — 同时搜索淘宝、京东、拼多多，比价、监控、降价提醒一条龙。

## 功能

| 功能 | 说明 |
|------|------|
| 🔍 多平台比价 | 输入关键词，同时在淘宝、京东、拼多多搜索，按价格排序 |
| 📊 价格历史 | 自动记录每次搜索的价格，可查看历史趋势 |
| 👀 价格监控 | 将商品加入监控，降价时获得通知 |
| 📢 降价提醒 | 监控的商品达到目标价时自动提示 |
| 💻 CLI 界面 | 简洁的命令行交互，支持交互式模式 |

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 安装 pricewatch
pip install -e .

# 3. 搜索比价（首次运行自动使用演示数据）
pricewatch search 机械键盘

# 4. 交互式模式
pricewatch interactive
```

## 演示数据模式

电商平台（淘宝、京东、拼多多）有严格的反爬限制。为了让您**开箱即用**体验完整功能，PriceWatch 内置了「演示数据模式」：

- 当所有平台都搜索失败时，自动切换为演示数据
- 演示数据包含常见商品（机械键盘、耳机、iPhone、显示器等）的模拟价格
- **所有功能的交互体验与真实数据完全一致**（比价、排序、监控、历史记录）
- 设置环境变量 `PRICEWATCH_DEMO=0` 可禁用演示模式

## 使用示例

### 搜索比价

```bash
$ pricewatch search 机械键盘
```

在淘宝、京东、拼多多三个平台同时搜索，结果按价格排序，最低价高亮显示。

### 交互模式

```bash
$ pricewatch interactive
# 然后直接输入关键词搜索，支持 !list / !check / !history 等快捷命令
```

### 价格监控

```bash
# 搜索后交互式添加监控
pricewatch search 机械键盘 -i

# 查看监控列表
pricewatch monitor

# 手动检查降价
pricewatch check
```

## 命令参考

| 命令 | 说明 |
|------|------|
| `pricewatch search <关键词>` | 搜索比价 |
| `pricewatch search <关键词> -p taobao,jd` | 指定平台 |
| `pricewatch search <关键词> -i` | 搜索后交互式添加监控 |
| `pricewatch monitor` | 查看监控列表 |
| `pricewatch history` | 查看搜索历史 |
| `pricewatch check` | 检查降价 |
| `pricewatch interactive` | 交互模式 |
| `pricewatch -v` | 查看版本 |

## 配置真实 API (进阶)

要让价格数据变成**实时真实数据**，需要注册各平台的开放平台 API：

| 平台 | API 平台 | 说明 |
|------|----------|------|
| 淘宝 | 淘宝客 API | 注册淘宝联盟，获取 app_key 和 secret |
| 京东 | 京东联盟 API | 注册京东联盟，获取 API 权限 |
| 拼多多 | 多多进宝 API | 注册拼多多开放平台 |

在 `pricewatch/platforms/` 下为各平台适配器配置 API key 即可切换到实时模式。

## 数据存储

- **数据库**: `data/pricewatch.db` (SQLite)
- 自动记录每次搜索的价格数据，支持历史回溯

## 项目结构

```
pricewatch/
├── pricewatch/
│   ├── cli.py            # CLI 入口 (Rich 表格/面板)
│   ├── core.py           # 比价引擎 (多线程并行搜索)
│   ├── storage.py        # SQLite 数据库存储
│   ├── notifier.py       # 通知模块 (可扩展)
│   ├── utils.py          # HTTP 工具/价格解析
│   ├── demo.py           # 演示数据生成
│   └── platforms/
│       ├── base.py       # 平台适配器基类
│       ├── taobao.py     # 淘宝适配器
│       ├── jd.py         # 京东适配器
│       └── pdd.py        # 拼多多适配器
├── data/                 # SQLite 数据库目录
├── tests/
├── requirements.txt
└── pyproject.toml
```

## 技术栈

- **Python 3.10+** — 类型注解，现代语法
- **多线程并行** — `ThreadPoolExecutor` 同时请求多个平台
- **Rich** — 终端表格、面板、状态提示
- **BeautifulSoup4 + lxml** — HTML 解析
- **SQLite** — 价格历史持久化
- **插件式架构** — 新增平台只需继承 `BasePlatform`

## 许可证

MIT
