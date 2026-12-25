# 动作分镜导演 · Action Video Director

把一句“这场打得太慢，没有力量”变成一组能拍、能剪、能逐帧检查的镜头。

**[下载 v0.1.0 安装包](https://github.com/doctorllll/action-video-director/releases/download/v0.1.0/action-video-director-v0.1.0.zip)**　·　[读 Skill](SKILL.md)　·　[一分钟赛事片](references/one-minute.md)　·　[样片返工表](references/action.md)

适用于动作短片、赛事开场、动画打戏和体育镜头。用自然语言就能开始。先排分镜，再根据视频模型实际支持的时长、首尾帧或多图参考组织提示词。随包工具在本地运行，不含模型服务，不需要账号或 API 密钥。

## 直接试一次

下载上面的 ZIP，解压后把完整的 `action-video-director` 文件夹放到助手支持的 skills 目录，按所用客户端的方式重新加载。也可以让能读取本地文件的助手先读 `SKILL.md`，再发这句话。

> 用 $action-video-director 设计一条 6 秒的羽毛球反击镜头。先让观众以为接不到，再突然挑高、退步、起跳扣杀。给我逐秒分镜、能直接粘贴的提示词和回看时该查的画面。先别生成。

拿到的导演表会把动作、声音和剪辑点分开。以 [6 秒羽毛球回合](assets/duel.json) 为例，最重要的一拍可以这样安排。

| 时间 | 镜头 | 声音 | 怎么判断拍对了 |
| --- | --- | --- | --- |
| 1.3–2.4 秒 | 贴地看蓝衣急刹，左手从球下挑起。跟球抬到顶灯。 | 鞋底先响，风声随后抬起。 | 前脚先着地，球才转向左上。 |
| 2.4–4.2 秒 | 从同一盏灯下摇，白衣退到后场。蹬地、转肩，贴近拍框看回弹。 | 音乐空半拍，击球只响一次。 | 离地后击中，球托朝右下，手臂完成随挥。 |

## 看完整的多人动作

[45 秒水墨团战](assets/teamfight.json) 从两个人奔跑中变身开始。先跟离弦的箭，再跟受力的伞，伞面一掠，镜头交给伞下冲出的枪手。直到争杯，才重新看清两边各五人。

[一分钟剪辑表](references/one-minute.md) 在主段前补上邀约，在末尾安排定格和题字，还示范怎样把 8 秒交手交给只能生成短镜的模型。两份示例都是可编辑的文字制作单，不含成片或参考图。

## 可选的本地工具

Python 3.11 或更高版本。打开解压出的文件夹，在该目录下运行下列命令。前两条可以直接用。

```sh
python3 scripts/direct.py build assets/duel.json
python3 scripts/direct.py build assets/teamfight.json --timeline
```

有样片时，另装 FFmpeg 和 ffprobe，运行 `python3 scripts/direct.py inspect take.mp4`。脚本会列出暗帧、静止段和画面突变处。参考拼板比对、图片指纹、报价快照和提示词核对见 [制作单与本地命令](references/plan.md)。

## 版本与验证

v0.1.0 是首个分享版。制作单和提示词可独立于视频平台使用。实际提交生成时，输入格式、时长和价格以所选服务为准。

仓库另含测试与打包工具。从源码根目录运行 `python3 -m unittest discover -s tests -v` 和 `python3 tools/package.py`。打包工具只收录运行文件、参考文档和两份示例。直接使用时下载页首的安装包即可。
