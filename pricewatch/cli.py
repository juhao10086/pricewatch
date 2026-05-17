"""CLI 命令行入口 — 使用 Rich 构建交互界面"""

import sys
import argparse
from datetime import datetime
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, IntPrompt, Confirm
from rich.layout import Layout
from rich.live import Live
from rich.text import Text
from rich import box

from . import __version__
from .core import compare, compare_and_pick_best, add_monitor
from .storage import (list_watches, search_history, remove_watch,
                      check_price_drops, get_price_history, DB_PATH)
from .platforms import platform_names
from .platforms.base import Product

console = Console()
err_console = Console(stderr=True)


def print_header():
    console.clear()
    console.print(Panel.fit(
        "[bold cyan]🛒 PriceWatch[/]  跨平台电商比价工具  "
        f"[dim]v{__version__}[/]",
        border_style="cyan"
    ))


def print_products(products: list[Product], title: str = "比价结果"):
    if not products:
        console.print("[yellow]没有找到商品[/]")
        return

    table = Table(
        title=title,
        box=box.ROUNDED,
        header_style="bold cyan",
        title_justify="left",
    )
    table.add_column("#", style="dim", width=3)
    table.add_column("平台", width=8)
    table.add_column("商品名称", width=50, no_wrap=False)
    table.add_column("价格", justify="right", width=10)
    table.add_column("店铺", width=16)

    platform_colors = {
        "taobao": "orange1",
        "jd": "red",
        "pdd": "bright_red",
    }

    for i, p in enumerate(products, 1):
        color = platform_colors.get(p.platform, "white")
        price_str = f"[bold green]¥{p.price:.2f}[/]" if i <= 3 else f"¥{p.price:.2f}"
        table.add_row(
            str(i),
            f"[{color}]{p.platform.upper()}[/]",
            p.title[:60],
            price_str,
            p.shop_name[:14] if p.shop_name else "—",
        )

    console.print(table)

    # 总结
    if products:
        best = products[0]
        console.print(
            f"\n[bold green]最低价: ¥{best.price:.2f}[/]  "
            f"[dim]来自 {best.platform.upper()} · {best.title[:40]}[/]"
        )


def cmd_compare(args):
    """比价命令"""
    keyword = " ".join(args.keyword)
    platforms = args.platforms.split(",") if args.platforms else None

    with console.status(f"[bold cyan]正在搜索「{keyword}」..."):
        products = compare_and_pick_best(keyword, platforms, args.max)

    print_header()
    console.print(f"\n[bold]关键词:[/] {keyword}")
    if platforms:
        console.print(f"[dim]平台: {', '.join(platforms.upper())}[/]")
    console.print()

    if not products:
        console.print("[yellow]所有平台均未找到商品[/]")
        console.print("[dim]提示: 电商平台可能有反爬限制，"
                      "可以稍后重试或更换关键词[/]")
        return

    print_products(products, f"「{keyword}」比价结果")

    # 交互：是否监控某个商品
    if args.interactive and products:
        console.print()
        if Confirm.ask("是否将某个商品加入价格监控?", default=False):
            idx = IntPrompt.ask(
                "选择商品编号",
                default=1,
                choices=[str(i) for i in range(1, len(products) + 1)]
            )
            prod = products[idx - 1]
            target = None
            if Confirm.ask("设置目标价?", default=False):
                target = float(Prompt.ask("目标价格 (¥)", default=str(prod.price)))
            add_monitor(prod, target)
            console.print(
                f"[green]已添加监控: {prod.title[:40]}...[/]"
            )


def cmd_monitor(args):
    """价格监控命令"""
    print_header()

    watches = list_watches()
    if not watches:
        console.print("[yellow]监控列表为空[/]")
        console.print("使用 [bold]pricewatch compare -i <关键词>[/] "
                      "搜索商品后添加监控")
        return

    table = Table(
        title=f"📋 监控列表 ({len(watches)} 个商品)",
        box=box.ROUNDED,
        header_style="bold yellow",
    )
    table.add_column("#", style="dim", width=3)
    table.add_column("平台", width=8)
    table.add_column("商品", width=45, no_wrap=False)
    table.add_column("目标价", justify="right")
    table.add_column("状态", width=10)

    for i, w in enumerate(watches, 1):
        target = f"¥{w['target_price']:.2f}" if w.get('target_price') else "—"
        status = "[green]监控中[/]" if w['enabled'] else "[dim]已暂停[/]"
        color_map = {"taobao": "orange1", "jd": "red", "pdd": "red"}
        plat = f"[{color_map.get(w['platform'], 'white')}]{w['platform'].upper()}[/]"
        table.add_row(str(i), plat, w['title'][:50], target, status)

    console.print(table)

    # 检查降价
    drops = check_price_drops()
    if drops:
        console.print("\n[bold green]📢 降价提醒![/]")
        for d in drops:
            console.print(
                f"  [green]{d['title'][:40]}[/]  "
                f"当前 ¥{d['current_price']:.2f}  "
                f"(目标 ¥{d['target_price']:.2f})"
            )


def cmd_history(args):
    """查看搜索/比价历史"""
    print_header()
    keyword = " ".join(args.keyword) if args.keyword else ""
    records = search_history(keyword, args.limit)

    if not records:
        console.print("[yellow]没有搜索历史[/]")
        return

    table = Table(
        title="搜索历史",
        box=box.ROUNDED,
        header_style="bold blue",
    )
    table.add_column("平台", width=8)
    table.add_column("商品", width=50)
    table.add_column("最新价格", justify="right")
    table.add_column("记录时间")

    for r in records:
        color_map = {"taobao": "orange1", "jd": "red", "pdd": "red"}
        plat = f"[{color_map.get(r['platform'], 'white')}]{r['platform'].upper()}[/]"
        table.add_row(
            plat,
            r['title'][:50],
            f"¥{r['price']:.2f}",
            r.get('last_seen', '')[:16],
        )

    console.print(table)
    console.print(f"\n[dim]数据库路径: {DB_PATH}[/]")


def cmd_watch_check(_args):
    """手动检查降价"""
    print_header()
    with console.status("[bold cyan]正在检查价格..."):
        drops = check_price_drops()

    if not drops:
        console.print("[green]所有监控商品价格正常，暂无降价[/]")
        return

    console.print(f"\n[bold green]📢 发现 {len(drops)} 个降价商品![/]\n")
    for d in drops:
        console.print(
            f"  [bold]{d['title'][:50]}[/]\n"
            f"  当前: [green]¥{d['current_price']:.2f}[/]  "
            f"目标: ¥{d['target_price']:.2f}  "
            f"平台: {d['platform'].upper()}\n"
        )


def cmd_interactive(_args):
    """交互式模式"""
    print_header()
    console.print(Panel.fit(
        "[bold]交互模式[/]\n"
        "输入商品关键词进行比价，输入 [bold]q[/] 退出\n"
        "输入 [bold]h[/] 查看更多命令",
        border_style="cyan"
    ))

    while True:
        try:
            cmd = Prompt.ask("\n[bold cyan]▶[/] 搜索关键词")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]退出[/]")
            break

        cmd = cmd.strip().lower()
        if cmd in ("q", "quit", "exit"):
            break
        if cmd in ("h", "help"):
            console.print("""
  [bold]命令:[/]
    <关键词>      搜索比价
    !list         查看监控列表
    !check        手动检查降价
    !history      搜索历史
    !clear        清屏
    q             退出
            """)
            continue
        if cmd == "!clear":
            print_header()
            continue
        if cmd == "!list":
            cmd_monitor(None)
            continue
        if cmd == "!check":
            cmd_watch_check(None)
            continue
        if cmd == "!history":
            cmd_history(argparse.Namespace(keyword=[], limit=20))
            continue

        with console.status(f"[bold cyan]正在搜索「{cmd}」..."):
            products = compare_and_pick_best(cmd)

        if not products:
            console.print("[yellow]未找到商品[/]")
            continue

        print_products(products, f"「{cmd}」比价结果")

        # 快捷添加监控
        if Confirm.ask("添加某个商品到监控?", default=False):
            idx = IntPrompt.ask(
                "编号", default=1,
                choices=[str(i) for i in range(1, len(products) + 1)]
            )
            prod = products[idx - 1]
            add_monitor(prod)
            console.print(f"[green]已添加: {prod.title[:40]}...[/]")


def main():
    parser = argparse.ArgumentParser(
        prog="pricewatch",
        description="🛒 跨平台电商比价工具 — 支持淘宝、京东、拼多多",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  pricewatch search 机械键盘          搜索比价
  pricewatch search 机械键盘 -p jd    只在京东搜索
  pricewatch search 机械键盘 -i       搜索后交互式添加监控
  pricewatch monitor                  查看价格监控
  pricewatch history                  查看比价历史
  pricewatch interactive              进入交互模式
        """,
    )
    parser.add_argument(
        "-v", "--version", action="version",
        version=f"pricewatch v{__version__}"
    )

    sub = parser.add_subparsers(dest="cmd")

    # search / compare
    p_search = sub.add_parser("search", aliases=["s", "compare"],
                              help="搜索并比价")
    p_search.add_argument("keyword", nargs="+", help="搜索关键词")
    p_search.add_argument("-p", "--platforms",
                          help="平台代码，逗号分隔 (taobao,jd,pdd)")
    p_search.add_argument("-m", "--max", type=int, default=5,
                          help="每平台最大结果数 (默认 5)")
    p_search.add_argument("-i", "--interactive", action="store_true",
                          help="搜索后交互式添加监控")

    # monitor
    sub.add_parser("monitor", aliases=["m", "watch"],
                   help="查看价格监控列表")

    # history
    p_hist = sub.add_parser("history", aliases=["hist"],
                            help="查看比价历史")
    p_hist.add_argument("keyword", nargs="*", help="过滤关键词")
    p_hist.add_argument("-l", "--limit", type=int, default=20,
                        help="最大条数")

    # check
    sub.add_parser("check", aliases=["c"],
                   help="手动检查降价")

    # interactive
    sub.add_parser("interactive", aliases=["i", "shell"],
                   help="进入交互模式")

    args = parser.parse_args()

    if not args.cmd:
        parser.print_help()
        return

    cmd_map = {
        "search": cmd_compare,
        "s": cmd_compare,
        "compare": cmd_compare,
        "monitor": cmd_monitor,
        "m": cmd_monitor,
        "watch": cmd_monitor,
        "history": cmd_history,
        "hist": cmd_history,
        "check": cmd_watch_check,
        "c": cmd_watch_check,
        "interactive": cmd_interactive,
        "i": cmd_interactive,
        "shell": cmd_interactive,
    }

    cmd_fn = cmd_map.get(args.cmd)
    if cmd_fn:
        cmd_fn(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
