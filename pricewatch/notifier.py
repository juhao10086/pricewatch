"""通知模块 — 控制台输出及可扩展的通知方式"""

from datetime import datetime
from typing import Optional


class Notifier:
    """通知器基类"""

    def send(self, title: str, message: str, level: str = "info"):
        raise NotImplementedError


class ConsoleNotifier(Notifier):
    """控制台通知 — 用 Rich 打印"""

    def send(self, title: str, message: str, level: str = "info"):
        from rich.console import Console
        console = Console()
        style_map = {
            "info": "blue",
            "success": "green",
            "warning": "yellow",
            "danger": "red",
        }
        ts = datetime.now().strftime("%H:%M:%S")
        style = style_map.get(level, "white")
        console.print(f"  [{style}]﹒{ts} {title}[/]")
        if message:
            console.print(f"     {message}")


class AggregateNotifier(Notifier):
    """组合多个通知器"""

    def __init__(self, notifiers: list[Notifier] | None = None):
        self.notifiers = notifiers or [ConsoleNotifier()]

    def add(self, notifier: Notifier):
        self.notifiers.append(notifier)

    def send(self, title: str, message: str = "", level: str = "info"):
        for n in self.notifiers:
            try:
                n.send(title, message, level)
            except Exception:
                pass


# 全局默认通知器
default_notifier = AggregateNotifier([ConsoleNotifier()])
