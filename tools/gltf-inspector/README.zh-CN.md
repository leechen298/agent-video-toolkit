# glTF 模型检查与解压 · 1.0.0

[English](README.md) · **简体中文** · [日本語](README.ja.md)

[离线样例](../../examples/gltf-inspector/triangle.py) · [本机实测](../../benchmarks/gltf-inspector.json)

导入模型前先在本地检查 glTF 2.0 文件。如果目标软件无法读取 Meshopt 网格、量化顶点或 BasisU 纹理，可以另存一份展开后的 GLB。保留原件，便于日后换用其他导入器。

## 安装和试跑

在仓库根目录执行。准备 Python 3.9 以上版本，以及支持 ESM、WebAssembly 和同步 `import.meta.resolve` 的新版 Node.js，将 node 和 npm 加入 PATH。本次实测使用 arm64 macOS、Python 3.14.7、Node.js 26.0.0 和 npm 11.12.1。其他平台和版本尚未验证。

```sh
npm ci --prefix tools/gltf-inspector --ignore-scripts --no-fund --no-audit
python3 -B examples/gltf-inspector/triangle.py
python3 -B tools/gltf-inspector/test_inspector.py -v
```

安装命令会根据 [package-lock.json](package-lock.json) 获取固定版本，替换本工具目录下的 node_modules。样例和测试均可离线执行，无需安装 Python 第三方包或渲染软件。生成文件保存在临时目录，结束时自动清理。样例成功时输出的 JSON 中，`ok` 为 true，`after` 为空列表。测试还会检查展开后的顶点坐标、外置缓冲区、非法路径、缺失依赖、不支持的材质，以及拒绝覆盖已有文件的行为。

## 检查自己的模型

将 `assets` 换成实际工作目录，模型文件名相对于该目录填写。

```sh
python3 -B tools/gltf-inspector/inspector.py validate scene.gltf --root assets --json
python3 -B tools/gltf-inspector/inspector.py validate model.glb --root assets --json
python3 -B tools/gltf-inspector/inspector.py prepare model.glb --root assets --out expanded --json
python3 -B tools/gltf-inspector/inspector.py validate expanded/model.glb --root assets --json
```

| 参数 | 用途 |
| --- | --- |
| `validate SOURCE` | 只读检查 GLB 或 glTF 的结构、扩展声明和本地依赖。 |
| `prepare SOURCE` | 展开支持的压缩 GLB，复验并返回转换报告。 |
| `--root DIR` | 默认使用当前工作目录。输入和输出都在此目录内解析，绝对路径也须位于其中。 |
| `--out DIR` | prepare 必填，需指定新目录。已有目录或文件均会拒绝。 |
| `--json` | 输出一个 JSON 对象。省略时输出便于阅读的摘要。 |

退出码 0 表示 `ok` 为 true。退出码 1 涵盖输入错误、不支持的扩展、检查不完整或工具故障。退出码 2 表示参数不合法，使用说明写入标准错误流。即使错误数为零，验证器也可能无法识别某些扩展，请同时查看 `unsupported`、`truncated` 和 `warnings`。计数取自验证器，`issues` 优先展示错误，最多列出 12 条样本。验证器最多收集 400 条问题，截断的检查无法通过。

展开成功后，新目录中有 `model.glb` 和 `prepare.json`。报告包含前后文件的 SHA-256、`before` 和 `after` 两次检查、转换的顶点属性和纹理、材质扩展名及耗时。后续步骤失败时可能留下目录和失败报告，可先查看原因，再换一个新目录重试。只有命令成功且报告中 `ok` 为 true 时才取用副本。

## Python 调用

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("tools/gltf-inspector").resolve()))
from inspector import validate, prepare

root = Path("assets")
result = validate(root, Path("model.glb"))
print(result["ok"], result["unsupported"], result["issues"])
# Only for an eligible compressed asset, with a fresh destination.
copy = prepare(root, Path("model.glb"), Path("expanded-python"))
print(copy, validate(root, copy)["ok"])
```

`validate` 返回字典，检查失败也有报告。`prepare` 成功时返回复验后的文件路径，失败时抛出异常。同目录的两个 Node 脚本供可信程序调用，标准输入读取一份 JSON，结果写入标准输出最后一行。验证脚本接收 `{source, dependencies, extensions}`，依次为已解析的源文件绝对路径、获准读取且已解码的相对依赖路径列表和扩展名列表。转换脚本接收 `{source, target}` 两个绝对路径。通常从 Python 入口调用，以便执行前后检查、超时控制和目标保护。

## 适用范围和限制

- 在可信、运行时无人改写的工作目录中使用。拒绝路径越界和工作目录下的符号链接，外置缓冲区与图像必须在模型所在目录或其子目录。验证支持 data URI，转换只接受没有 URI 引用的内嵌 GLB。此工具不隔离进程，大模型可能消耗较多内存。每个 Node 子进程超时为 120 秒。
- 展开要求至少包含 `EXT_meshopt_compression`、`KHR_mesh_quantization`、`KHR_texture_basisu` 中的一种。普通未压缩文件、Draco 和不在支持列表内的扩展会被拒绝。对于验证器无法检查的受支持压缩扩展，可以尝试展开后再验证。原包有验证错误时停止转换。
- 展开整数 POSITION、NORMAL、TANGENT 和 TEXCOORD 等顶点属性，对基础几何体的法线和切线方向归一化，保留场景中的节点变换。KTX2 要求单张 2D 图像，最多 16,777,216 像素，取最高分辨率一层转为 RGBA PNG。应为解压后的副本预留更多空间。
- 比较前后的网格、节点、材质、纹理、动画和蒙皮数量。核对材质名称及清漆、镜面反射、发光强度、透射这四类扩展的标量与颜色。遇到扩展内的纹理贴图或未识别字段会停止。这些检查无法证明视觉一致，仍需在目标软件里复核法线、颜色、动画和真实尺寸。
- 报告可能含模型名称和诊断信息，转发前请检查。工具沿用仓库许可证，依赖和素材的授权需单独核对。

## 用真实模型复测

运行 `python3 -B avt show tevy-street-lamp --json` 查看来源及固定版本的下载信息。自行准备符合条目的 v1-lod0 原件。脚本只读取本地文件，核对大小和摘要后使用临时副本测试，保留用户提供的原件。

```sh
python3 -B examples/gltf-inspector/verify_lamp.py street-lamp.glb
```

初验预期有两项扩展无法验证。本次副本复验通过，仍有两条切线空间警告。重复写入须失败且已有文件保持原样。实测覆盖文件兼容性，未进行画质验收。

## 更新记录

**1.0.0 · 2026-12-25** 发布首版命令行、Python 接口、本地依赖检查、GLB 解压副本、离线测试和可复现的真实模型试验。
