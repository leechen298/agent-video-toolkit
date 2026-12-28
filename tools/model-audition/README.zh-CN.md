# 三档景别模型试镜

[English](README.md) · **简体中文** · [日本語](README.ja.md)

**1.0.0** · [Blender 脚本](audition.py) · [测试](../../tests/test_model_audition.py)

按观众实际看到的大小，哪些细节还能看清？在三个距离试拍同一模型，分别检查材质和灯光的影响。使用 Blender 5.2.2 LTS，需有 Cycles、自带的 NumPy 和 glTF 导入器。脚本在新的后台进程中运行，由 CPU 渲染。

## 试拍内置器材箱

将 `blender` 加入 PATH，从仓库根目录运行。脚本在本地生成几何体、材质、地面、灯光和相机，无需下载模型。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/model-audition/audition.py -- --demo --out case-preview
```

打开 `case-preview/report.json` 和九张 PNG，按实际像素大小逐行对照。默认尺寸 320×180，4 采样，关闭降噪。若噪声盖住细节，换一个新目录提高采样再试。

| 景别 | 原材质 | 中性灰模 | 侧光 |
| --- | --- | --- | --- |
| 远景 | `far-original.png` | `far-gray.png` | `far-side.png` |
| 中景 | `mid-original.png` | `mid-gray.png` | `mid-side.png` |
| 近景 | `near-original.png` | `near-gray.png` | `near-side.png` |

1. 从远到近，找出在哪一档开始看清把手开口和锁扣。用灰模检查箱底接地、圆角和握把下方的空隙。
2. 用侧光对照原材质。主灯改变位置，功率、尺寸和距离保持不变。比较漆面、钢件和橡胶上的高光宽度。
3. 放进目标镜头前，核对 `projected_width_px` 和 `width_fraction`。如果某个部件只有近景能看清，远景可能需要加强轮廓。

## 试拍本地 GLB

将 `model.glb` 换成可信的 GLB 2.0 普通文件。保留[离线依赖读取脚本](../gltf-inspector/dependencies.py)的原有位置。输入文件不能是符号链接，缓冲区和图像不接受任何 URI，包含 data URI。请使用二进制块。格式支持情况请另用 [glTF 检查工具](../gltf-inspector/README.zh-CN.md)核对。不要给此命令传入场景文件。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/model-audition/audition.py -- --glb model.glb --out model-preview --width 640 --samples 16 --frames 24
```

| 参数 | 含义 |
| --- | --- |
| `--demo` 或 `--glb FILE` | 两者选一。GLB 报告包含 SHA-256 摘要。 |
| `--out DIR` | 必填，指定已有父目录下的新目录。失败后可能留下部分文件，重试时换一个新目录名。 |
| `--width N` | 96–3840 像素，须为 16 的倍数。按 16:9 计算高度。默认 320。 |
| `--samples N` | Cycles 每像素采样 1–256 次，默认 4。 |
| `--frames N` | 默认 0。可选 2–240 帧，以中景距离绕拍 30°。 |

运行第二条命令后，按 24 fps 播放 `motion/0000.png` 到 `motion/0023.png`。观察细小部件的边缘、反光和贴图稳定性。若出现闪烁，先提高采样做对照，再判断是否由几何体导致。

## 解读报告

- `stills` 和 `motion` 逐张列出文件名、机位、主灯位置、景别以及渲染和保存总耗时，单位为秒。50 mm 相机对准模型包围盒中心。工具按画面横纵两轴容纳投影顶点，因此实测占宽随形状变化。
- `inside_frame` 检查网格顶点的投影位置，不计遮挡、透明度、着色器置换和运动模糊。灰模也会覆盖透明材质，实际轮廓请目视复核。
- 工具采用第 1 帧，使用自己的灯光。试拍时停用导入的灯光和相机。模型最大边长超出 0.0001–100000 个场景单位时请检查单位。地面略低于最低顶点。
- `review` 分别记录格式、外观与运动的检查状态。渲染成功不代表材质、绑定、碰撞、许可或制片验收通过。绕拍时姿态静止，目标动作和实际镜头需另测。
