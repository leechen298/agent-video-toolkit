# 本地渲染队列

[English](README.md) · 简体中文 · [日本語](README.ja.md)

**1.0.0** · Python 3.9 及以上版本的标准库。需要支持目录文件描述符、打开文件时拒绝跟随符号链接及本地建议锁的 POSIX 环境。已在 macOS 和 Python 3.14.7 上测试。

多个工作目录可以共用一组前台任务名额。先在仓库根目录运行示例。它在临时目录创建队列，启动短时 Python 进程，输出获准执行的顺序后回收测试文件。

```sh
python3 -B examples/render-queue/demo.py
python3 -B examples/render-queue/test_queue.py -v
```

## 查看与执行

选一个**专用目录**，上级目录应存在且受信任。各方使用完全相同的绝对路径和容量。第一次执行任务时按需创建末级目录并固定容量。仅查询状态不会创建目录。下方最后一条命令仅示意执行方式，使用时替换为审核过的前台程序。

```sh
queue="$(pwd -P)/.local-jobs"
python3 -B tools/render-queue/render_queue.py --queue "$queue" --capacity 2 status --json
python3 -B tools/render-queue/render_queue.py --queue "$queue" --capacity 2 run --timeout 60 -- python3 -B my_job.py "Part A"
```

- 默认操作 `status` 不接受待执行命令或 `--timeout`。加 `--json` 以紧凑格式输出 JSON。`active` 列出占用的槽号，`waiting` 按票号列出仍在等候的进程，`stale_tickets` 统计已解锁的残留票据。`free` 只显示当前空闲名额，查询不会预留位置。
- `run -- PROGRAM ARG ...` 直接传递参数列表。在调用方的 shell 中仍需正确使用引号。请只运行可信程序。它会接替排队进程，沿用进程号、工作目录和标准输入、输出及错误流。
- `--timeout` 以秒为单位，只限制获准执行前的等待时间，须填有限的非负数。0 表示立即尝试一次，省略则一直等待。程序运行时间不受此参数限制。等候时可用 Ctrl+C 或 SIGTERM 取消自己的进程。开始执行后由程序自己处理信号。
- `status` 和 `run` 都要传 `--queue` 和正整数 `--capacity`。要更改容量，先等旧队列中的任务全部退出，再协调各方切换到新目录。队列在用时请保持文件完整。

| 退出码 | 含义 |
| --- | --- |
| 0 | 查询或任务成功 |
| 1 / 2 | 路径或状态异常 / 用法错误 |
| 124 | 入场等待超时 |
| 126 / 127 | 无法执行 / 找不到程序 |
| 130 / 143 | 等候时中断 / 终止 |

任务入场后原样返回程序退出码，可能与上表重合。状态和启动错误通过标准错误输出 JSON，参数语法错误输出命令用法。

## Python 接口

将已核对的工具目录加入调用方的模块搜索路径。下例假定当前路径为仓库根目录。任务全部完成后再退出上下文。

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd() / "tools/render-queue"))
from render_queue import slot, status

directory = Path.cwd() / ".local-jobs"
print(status(directory, 2))
with slot(directory, 2, timeout=10) as number:
    print("Working in slot", number)
```

`status(directory, capacity)` 返回字典。`slot(directory, capacity, *, timeout=None)` 给出从 1 开始的槽号，正常结束或发生异常都会释放槽位。`exec_command(directory, capacity, argv, *, timeout=None)` 成功时**替换调用进程**。调用方需要处理 `QueueError`、`TimeoutError` 和操作系统错误。每项任务使用独立的前台进程。

## 适用范围

适用于同一可信账号使用的本地文件系统。目录应归当前账号所有，其他用户和用户组不可写入。已有目录须为空或是兼容队列。路径含符号链接、有未知文件、控制文件有其他硬链接、含数据、权限过宽或归属错误时都会拒绝操作。队列用空文件标识容量、槽位和等候票。只在核对身份后移除自己的票。强制终止可能留下已解锁的空票，查询仍可看见，后续任务会跳过。

任务按持有目录锁时登记的票号获准执行。同时空出多个位置时，程序实际开始工作的顺序可能不同。任务必须保持继承的锁描述符直到退出，提前关闭会提前释放，子进程继承可能延迟释放。本工具不常驻、不检查渲染器、不自动重试，无法约束绕过队列的程序。未覆盖敌对的同账号进程或网络文件系统。运行时请勿更名、替换或改写队列内容。
