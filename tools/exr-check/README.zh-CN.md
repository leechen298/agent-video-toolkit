# OpenEXR 通道检查

[English](README.md) · **简体中文** · [日本語](README.ja.md)

**1.0.0** · [示例](../../examples/exr-check/demo.py) · [实测报告](../../benchmarks/exr-check.json)

合成前只读检查平面 EXR 文件。建议在独立的 Python 环境中使用。本次实测为 macOS arm64、Python 3.12.13、OpenEXR 3.5.5、NumPy 2.5.5。依赖 OpenEXR 的 Python 文件流接口。

## 试跑

如环境缺少依赖，先在自己的虚拟环境中安装。下列命令从仓库根目录执行。示例和测试会生成并清理临时文件，无需渲染器。

```sh
python3 -m pip install OpenEXR==3.5.5 numpy==2.5.5
python3 -B examples/exr-check/demo.py
python3 -B examples/exr-check/test_exr.py -v
```

6×4 示例中，Left 层通过检查。全量扫描在 Right.Depth.Z 的 (3, 1) 像素检出无穷值。未指定层的预设因歧义未通过。

## 检查本地文件

先查看所有通道的实际名称，再按交付要求替换路径、层前缀和尺寸。限定通道后，结果只覆盖所选范围。

```sh
python3 -B tools/exr-check/exr_check.py frame.exr --json
python3 -B tools/exr-check/exr_check.py frame.exr --preset passes --prefix Left --size 1920x1080 --json
python3 -B tools/exr-check/exr_check.py frame.exr --prefix Left --channel Depth.Z --channel Combined.A --alpha Combined.A --json
```

| 参数 | 检查范围 |
| --- | --- |
| `--preset all` | 默认逐通道检查 NaN 和正负无穷。 |
| `--preset rgba` | 要求 R、G、B 和 A，并检查透明度覆盖率。 |
| `--preset passes` | 要求 float32 的 Combined.R/G/B/A、Normal.X/Y/Z 和 Depth.Z，并检查 Combined.A。 |
| `--prefix NAME` | 层名不含末尾的点。rgba 或 passes 有歧义时须明确选层。无前缀组用 `.`。 |
| `--channel NAME` | 可多次指定相对层名的精确通道，不与 preset 同用。 |
| `--alpha NAME` | 在全部或自选模式下，指定已选中的透明度通道。 |
| `--size WxH`, `--dtype TYPE` | 限定数据窗口尺寸或所选通道类型，类型可选 float16、float32、uint32。 |
| `--max-mib N` | 解码前按全文件通道数组估算，默认上限 1024 MiB。 |
| `--json` | 标准输出一行 JSON，省略则缩进显示。 |
| `--version` | 显示版本并退出。 |

## 接口与解读

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("tools/exr-check").resolve()))
from exr_check import check, inspect

report = check("frame.exr", preset="passes", prefix="Left")
print(report["ok"], report["issues"])
```

- `check` 返回字典。`inspect(filename, *, prefix=None)` 使用严格八通道预设，返回简短摘要或抛出 `ValueError`。命令行检查通过返回 0，未通过或无法检查返回 1，参数语法错误返回 2。
- `finite` 仅表示所选通道是否全为有限数，null 表示未完成。极值仅统计有限像素。异常位置 `first_xy` 含数据窗口偏移。HDR 色值可超过 1。若深度用无穷值表示背景，检查该通道时仍会报异常。
- 透明度须有非零覆盖且在 0 到 1 内，容差为 0.00001。coverage 统计透明度大于零的比例，opaque 统计达到 0.999 的比例，分母都是整个数据窗口。默认模式不推断透明度通道。
- 适用于可信本地文件，支持单部件、全分辨率扫描线及单级瓦片。Deep EXR、多部件、降采样和多级瓦片不在范围内。只选部分通道时底层仍读取全部数组。估算按每像素每通道四字节计算，未计工作内存。解码错误有时会输出到标准错误流。数值通过不代表画质验收。
