# 动作分镜导演 · Action Video Director

把一句“这场打得太慢，没有力量”变成一组能拍、能剪、能逐帧检查的镜头。

**[下载 v0.1.0 安装包](https://github.com/doctorllll/action-video-director/releases/download/v0.1.0/action-video-director-v0.1.0.zip)**　·　[读 Skill](SKILL.md)　·　[成片案例](#成片案例)　·　[样片返工表](references/action.md)

适用于动作短片、赛事开场、动画打戏和体育镜头。用自然语言就能开始。先排分镜，再根据视频模型实际支持的时长、首尾帧或多图参考组织提示词。随包工具在本地运行，不含模型服务，不需要账号或 API 密钥。

## 成片案例

**《对面见》**　卓建杯王者荣耀争霸赛开赛宣传片 · 60 秒 · 水墨动画 · 无对白

在会议室，她接住他抛来的一支笔。到了峡谷，她撑开红伞，接住他射来的一支箭。

https://github.com/user-attachments/assets/248cf7e0-e12e-4109-a52a-aad85899f9e3

**[下载完整原片（MP4，48.8 MB）](https://github.com/doctorllll/action-video-director/releases/download/v0.1.0/duimianjian-opening-60s-480p.mp4?download=1)**　·　[团战分镜示例](assets/teamfight.json)　·　[一分钟剪辑示例](references/one-minute.md)

| 00:14　冲刺变身 | 00:42　枪刀交锋 | 00:55　凌空争杯 |
| :---: | :---: | :---: |
| [![律师向前冲刺，西装袖口化作朱墨，手里展开红伞](https://github.com/user-attachments/assets/8caf7570-4785-49f3-98d5-f0ce10e9b609)](docs/showcase/sprint.webp) | [![从红缨枪后方看向刀手，金色火星从枪尖与刀刃的交点迸开](https://github.com/user-attachments/assets/a1c82514-0903-4576-95f0-a61ae7267520)](docs/showcase/clash.webp) | [![两队从水晶台两侧同时跃起，伸手争夺台顶的金杯](https://github.com/user-attachments/assets/56913d63-1db5-459b-8059-32110e7d77ee)](docs/showcase/trophy.webp) |

**第 16–21 秒，跟着箭看一次镜头交接。** 镜头贴着蓝羽箭掠过水面，撞击声响起时切到伞心。伞手旋腕挑开箭，红伞擦过镜头，下一刻冲出来的是队友的长枪。

这支片子用早期版 Skill 编排动作、规划参考帧、写逐秒提示词，再用视频模型生成镜头，最后剪辑、配乐、拟音和题字。上面的两份示例根据这次制作改写，方便换题材复用。

## 直接试一次

下载上面的 ZIP，解压后把完整的 `action-video-director` 文件夹放到助手支持的 skills 目录，按所用客户端的方式重新加载。也可以让能读取本地文件的助手先读 `SKILL.md`，再发这句话。

> 用 $action-video-director 设计一条 6 秒的羽毛球反击镜头。先让观众以为接不到，再突然挑高、退步、起跳扣杀。给我逐秒分镜、能直接粘贴的提示词和回看时该查的画面。先别生成。

拿到的导演表会把动作、声音和剪辑点分开。以 [6 秒羽毛球回合](assets/duel.json) 为例，最重要的一拍可以这样安排。

| 时间 | 镜头 | 声音 | 怎么判断拍对了 |
| --- | --- | --- | --- |
| 1.3–2.4 秒 | 贴地看蓝衣急刹，左手从球下挑起。跟球抬到顶灯。 | 鞋底先响，风声随后抬起。 | 前脚先着地，球才转向左上。 |
| 2.4–4.2 秒 | 从同一盏灯下摇，白衣退到后场。蹬地、转肩，贴近拍框看回弹。 | 音乐空半拍，击球只响一次。 | 离地后击中，球托朝右下，手臂完成随挥。 |

## 改编这场团战

[45 秒水墨团战](assets/teamfight.json) 从两个人奔跑中变身开始。先跟离弦的箭，再跟受力的伞，伞面一掠，镜头交给伞下冲出的枪手。直到争杯，才重新看清两边各五人。

[一分钟剪辑表](references/one-minute.md) 在主段前补上邀约，在末尾安排定格和题字，还示范怎样把 8 秒交手交给只能生成短镜的模型。安装包保留可编辑的文字制作单，视频和剧照单独展示在本页。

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
