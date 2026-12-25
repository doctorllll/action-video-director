# 制作单与本地命令

只需要分镜时，读 [短镜示例](../assets/duel.json) 就能开始。命令使用 Python 3.11+ 标准库，从解压后的 `action-video-director` 目录运行。只有 `inspect` 另需能从命令行调用的 FFmpeg 和 ffprobe，FFmpeg 需支持 `-fps_mode`。

## 一份制作单对应一段连续时间

```sh
python3 scripts/direct.py build assets/duel.json
python3 scripts/direct.py build assets/teamfight.json --timeline
```

复制一份 JSON 到自己的工作目录再改。只用示例时无需素材或任何账号。普通 `build` 能在报价未知时编稿。填写了限制或成本就会检查这些值，不符合时退出。要保留更长的全片构想，另存一份不带渠道限制的总稿。

| 字段 | 怎么填 |
| --- | --- |
| `fps`、`seconds` | 目标帧率和秒数，均为正数。全片时码另存。 |
| `opening`、`closing` | 共享设定和收尾要求，均为字符串数组，可以是空数组。 |
| `shots` | 依时间顺序的数组。每段用数字 `from`、`to`，从 0 开始，首尾相接，止于 `seconds`，每段至少一帧。 |
| `action` | 发给模型的动作和镜头。会自动加上起止秒数。 |
| `evidence`、`out` | 画面验收依据、下一镜的接点。两项必填，只出现在导演表里。 |
| `sound` | 可选。供后期使用的声音落点。需要模型直接合成的声音另写进 `action` 或 `closing`。 |
| `inputs` | 默认 `{}`。可放 `first`、`last` 图片对象和 `references` 图片数组。尾帧搭配首帧。 |
| `allowed_modes`、`allowed_seconds`、`cost` | 可选的本次能力、时长和报价快照。离线预检要求三项齐全。 |

提示词由 `opening`、逐段时间与 `action`、`closing` 依次组成。工具不会自动把图片用途、预算和验收备注插进提示词。图片的具体用法需自己写进设定或动作。`--timeline` 输出 Markdown 表格。`--compare` 对照文本，忽略文件开头的 UTF-8 BOM、行尾制式和末尾换行。

```sh
python3 scripts/direct.py build assets/duel.json > prompt.txt
python3 scripts/direct.py build assets/duel.json --compare prompt.txt
```

## 有图片时

先计算文件指纹，把命令输出的 64 位十六进制值写入相应的 `sha256`。把图放在制作单旁边或其子目录下，图片路径以制作单目录为准。优先使用已获授权的本地素材。

```sh
python3 scripts/direct.py hash images/start.png
```

下例是替换原有 `inputs` 字段用的片段。`frame` 表示单幅图，`board` 表示拼板。仅用首帧就删掉 `last`，多图参考则按同样格式在 `references` 数组里逐张填写。工具核对文件内容与登记指纹是否相符，图片用途、构图与接口支持情况仍需人工核对。

```json
{
  "inputs": {
    "first": {"file": "images/start.png", "sha256": "替换为首帧指纹", "type": "frame", "role": "半开伞，左手持伞，箭从右来"},
    "last": {"file": "images/end.png", "sha256": "替换为尾帧指纹", "type": "frame", "role": "伞沿向右上擦镜，枪尖露出"}
  }
}
```

## 需要核对输入模式和预算时

`allowed_modes` 填已确认的完整组合，分别支持两种模式不代表可以混用。脚本自动从 `inputs` 推断本段用哪种。

| 制作单的输入 | 组合名称 |
| --- | --- |
| 纯文字 | `text` |
| 首帧 | `first` |
| 首帧和尾帧 | `first-last` |
| 只用参考图 | `references` |
| 首帧和参考图 | `first+references` |
| 首尾帧和参考图 | `first-last+references` |

以下是假设值，仅示范字段。按真实报价替换后合并进一份制作单的最外层。限长为区间时，可只登记这次已经核实的具体秒数。

```json
{
  "allowed_modes": ["text", "first", "first-last"],
  "allowed_seconds": [4, 6],
  "cost": {"quote": 12, "limit": 15, "free_balance": 20, "unit": "示例点数"}
}
```

```sh
python3 scripts/direct.py build plan.json --preflight
```

`quote` 为本次报价，`limit` 为本次剩余预算上限，`free_balance` 为本渠道可用余额，三者用同一种单位。报价超过任一上限就报错。多段生成要更新余额和剩余预算。预检只核对手填数据，不查询在线能力、图像数量上限、账号、价格或授权。没有实际核实的字段留空或省略，不要填入猜测值来通过预检。

## 抽查实片

```sh
python3 scripts/direct.py inspect take.mp4
python3 scripts/direct.py inspect take.mp4 --board start-grid.jpg --board end-grid.jpg
```

视频与拼板都使用本地文件。`--board` 只填真正的拼板，多个拼板使用不同文件名。工具读取第一条视频轨并缩成 96 × 54 灰度图逐帧比较。帧号从 0 开始，区间含起点、不含终点。`[0, 10]` 指第 0 至 9 帧。

- `boards` 标出与输入拼板平均亮度差小于 15 的帧。查相邻帧，特别留心淡出的边线。
- `black` 标出平均亮度小于 8 的暗帧。`near_static` 标出相邻帧平均差小于 0.75、按平均帧率持续约 0.42 秒以上的片段。
- `inspect_frames` 给出相邻画面变化较大的位置，优先取变化幅度大的帧，相距至少 4 帧。闪白、摇镜和快速运动也会入选。
- `frames` 是实际解码帧数，`fps` 为平均帧率，`seconds` 优先取视频轨时长，缺失时才用帧数估算。可变帧率剪辑请查实际时间戳。

输出供快速定位。工具不剪片、不判断解剖、人数或声音是否合格。复盘时用原画和原声确认。
