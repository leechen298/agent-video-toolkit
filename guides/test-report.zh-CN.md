# 本地复测报告

[English](test-report.md) · 简体中文 · [日本語](test-report.ja.md) · [制片指引](../production-guide/README.zh-CN.md) · [命令行用法](cli.zh-CN.md)

在可信的仓库根目录中使用 Python 3.10 或更新版本。默认两项检查只需标准库，其中资产清单还要求 POSIX 环境支持目录文件描述符和 `O_NOFOLLOW`。无需自备媒体、登录或联网。每个示例使用独立的临时目录，脚本将报告打印到标准输出。

~~~sh
python3 -B scripts/test_report.py
python3 -B scripts/test_report.py --json
python3 -B scripts/test_report.py --all --json
~~~

## 检查范围

| 示例 | 所需环境 | 通过时的观测 |
| --- | --- | --- |
| [cut-clock](../examples/production/check_cut.py) | Python | [递卡片段](../examples/production/cut.json)共 144 帧、288,000 个音频采样。指尖碰卡落在第 84 帧和第 168,000 个采样，均从零计。 |
| [asset-ledger](../examples/asset-ledger/demo.py) | POSIX 上的 Python | 6 条记录关联 3 个文件。读取 28 字节，按内容去重后为 21 字节。找到 1 组重复文件，调色板有 2 个直接和 2 个间接使用者。 |
| [gltf-inspector](../examples/gltf-inspector/triangle.py) | `--all` · Node.js 及[锁定的依赖](../tools/gltf-inspector/README.zh-CN.md) | 临时生成的三角形解量化后仍有 1 个网格、1 个节点。必需的扩展从 1 个（`KHR_mesh_quantization`）变为 0 个。 |
| [media-packager](../examples/media/demo.py) | `--all` · 在 PATH 中可找到 [FFmpeg 和 FFprobe](../tools/media-packager/README.zh-CN.md) | 封装后仍有 48 个视频包，解出 48 帧，含 2 条音轨和 2 条字幕轨。示例比对时序与包内容，并验证程序拒绝覆盖已有输出。 |
| [exr-check](../examples/exr-check/demo.py) | `--all` · 当前解释器可导入 [OpenEXR 和 NumPy](../tools/exr-check/README.zh-CN.md) | 6×4 基础图像中，Alpha 非零的像素占 0.666667，完全不透明的占 0.333333。多层文件中指定的 8 个通道通过，扫描全部 16 个通道后，在 `[3, 1]` 发现 1 处刻意放入的非有限深度值。 |

### 另测多集定稿恢复

多集制作可单独用 Python 3.11 或更新版本做[定稿恢复演练](../templates/series-project/FORMAT.zh-CN.md)。v1 报告仍按原有五项统计，方便前后比较。演练的 JSON 需核对 `finished_rebuilt`、两镜各自的 `identical` 和 `shared.archive_only`。

~~~sh
python3 -B templates/series_demo.py --json
~~~

脚本只运行预先指定的程序和参数，不执行资源条目中的命令，也不安装依赖。Python 子解释器以隔离模式启动，忽略用户包目录和 `PYTHONPATH`。选测所需的 Python 包可使用已准备好的虚拟环境。请确认外部程序可信，且 `PATH` 中列出的程序所在目录为绝对路径。

## 如何判断结果

- **passed** 表示示例运行成功，实际观测符合小样预期。
- **skipped** 列出选测依赖不可用的原因，跳过项不能计为通过。EXR 的缺包提示也可能表示当前绑定无法加载或缺少 `File` 接口。
- **failed** 表示子进程异常退出、超时、环境故障或结果不符。单个工具版本检查限时 8 秒，每项示例限时 90 秒。可在本机单独运行上表对应示例定位问题。

退出码 1 表示至少一项失败，参数错误返回 2。返回 0 时也可能有选测项跳过。要求完整复测时，还需确认 `scope` 为 `all`，5 项均通过，跳过数为零。

~~~python
import json
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-B", "scripts/test_report.py", "--all", "--json"],
    capture_output=True, text=True,
)
report = json.loads(result.stdout)
complete = (result.returncode == 0 and report["scope"] == "all" and
            report["summary"] == {"passed": 5, "failed": 0, "skipped": 0})
print(complete)
~~~

## 结论与分享

[v1 数据规范](../schemas/test-report.schema.json)采用 JSON Schema Draft 2020-12。报告列出 UTC 日期（`date_utc`）、操作系统类别、处理器架构与 Python 版本（`environment`），以及本次所选的各项结果（`results`）。每项的毫秒耗时 `duration_ms` 包含环境准备和依赖探测。无法识别的版本记为 `unknown`。单次耗时受本机负载影响。

报告省略主机名、文件路径、账户、原始日志和错误堆栈。分享前仍应复查统计结果。小样无法判断真实作品的画质、工程数据或交付验收状态。脚本不会更新目录。如需公开，可参考[制片指引](../production-guide/README.zh-CN.md)另行整理实测记录。

~~~sh
python3 -B -m unittest discover -s tests -p test_reproduction_report.py -v
~~~
