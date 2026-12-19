# 中文简历写作助手

一个给 Codex 用的中文简历 Skill。你可以直接讲经历、发一段旧简历，或者贴一份岗位描述。它会按你的要求整理素材、改写项目、审阅简历，或将定稿排成可打印的 A4 页面。

[安装技能](#安装技能) · [查看虚构样例](#排版预览) · [18 项检查](skills/resume-zh/references/review.md) · [下载技能包](https://github.com/Change3333/resume-skill-zh/releases/latest/download/resume-zh.zip)

## 从一段口述开始

> 我实习时做过一个入职清单。新人总是不知道账号找谁开，我把各个部门要的材料和联系人整理好了，带教老师看过，下批实习生也在用。没统计节省多少时间。

用 `$resume-zh` 把它写成一条实习经历，可以得到这样的表述。

> 将各部门的账号开通材料和联系人整理为入职清单，经带教老师审核后，下一批实习生已使用该清单办理入职。

谁在用、解决了什么问题，都能从原话中找到依据。没有计时记录，就保留交付和采用情况。[更多改写示例](skills/resume-zh/references/rewrites.md) 包括如何区分检索命中和回答正确、百分比和百分点，以及怎样把同一段经历用于两个岗位。

## 安装技能

在 Codex 对话中发送这一句即可发起安装。

```text
$skill-installer 请安装 https://github.com/Change3333/resume-skill-zh/tree/main/skills/resume-zh
```

也可以从 [Releases](https://github.com/Change3333/resume-skill-zh/releases) 下载 `resume-zh.zip`，解压后将整个 `resume-zh` 目录放到下列任一位置。只选一处，避免重复安装。

| 使用范围 | 放好后的入口文件 |
| --- | --- |
| 当前用户 | `~/.agents/skills/resume-zh/SKILL.md` |
| 当前项目 | `.agents/skills/resume-zh/SKILL.md` |

Windows 的用户目录可用 `%USERPROFILE%` 代替 `~`。安装后在 Codex 输入 `$resume-zh`。若列表尚未更新，重新打开 Codex。参见 [OpenAI 技能说明](https://learn.chatgpt.com/docs/build-skills)。

## 怎么用

可以分多次发消息，不必一次准备齐所有资料。把下面任意一句复制到对话中，接着发你的材料。

| 场景 | 可以直接这样说 |
| --- | --- |
| 先聊经历 | `$resume-zh 先帮我记下经历，等我说可以写了再起草。一次只问一个问题。` |
| 校招 | `$resume-zh 我想投后端实习。帮我从课程设计和社团经历中选材，写成一页简历。` |
| 按岗位改写 | `$resume-zh 对照下面的 JD，只改项目经历，把我实际做的和团队完成的分开。` |
| 转岗 | `$resume-zh 我从运营转数据分析。保留原职位，突出数据核对、口径定义和异常排查。` |
| 投递前审阅 | `$resume-zh 检查这版简历。只列最影响投递的问题、原句和改法，存疑的数字单独问我。` |
| 排版 | `$resume-zh 把确认过的内容排成 A4，保留 Markdown，生成 HTML。如能本地打印则一并给 PDF。` |

## 排版预览

下面是用内置样式打印的一页虚构简历。打开 [Markdown 源文件](skills/resume-zh/assets/sample.md) 查看格式。不同系统的字体和打印设置可能影响分页。

<p align="center">
  <img src="examples/resume-preview.png" width="670" alt="林知夏的虚构数据分析师简历，按工作、项目、技能和教育经历单栏排版">
</p>

### 单独使用本地排版工具

写作与审阅无需执行脚本。要使用附带排版工具，准备 Python 3.9 或更高版本即可，无需 pip 安装依赖。以下命令从本仓库根目录运行，只处理虚构示例。

```sh
python skills/resume-zh/scripts/render_resume.py skills/resume-zh/assets/sample.md --check
python skills/resume-zh/scripts/render_resume.py skills/resume-zh/assets/sample.md -o demo.html
```

用浏览器打开 `demo.html`，打印时选择 A4、纵向、100% 缩放，关闭浏览器页眉和页脚，另存为 PDF。脚本只接受[约定的 Markdown 子集](skills/resume-zh/references/layout.md)，不会覆盖已有输出。它能检查部分格式错误，不能判断事实真假或保证任意内容都排成一页。

## 隐私与使用范围

- **真实简历请放在仓库之外。** 不要把个人联系方式、身份证件、客户数据或未脱敏材料提交到 GitHub，也不要贴进公开 Issue。
- 本地排版脚本不联网，不加载外部字体或脚本。这一说明仅指排版脚本。发给 AI 助手的材料仍由你使用的服务处理，建议先脱敏。
- 招聘描述和示例用来选择表达方式。公司名称、任职日期、项目身份、个人职责和数字始终依据候选人提供的事实。
- 写作方法参考了尚硅谷的简历编写教学内容。这里提供独立编写的技能、示例和排版代码，不分发原始教材或第三方简历模板。

## 验证与许可

执行 `python -m unittest discover -s tests -v` 验证排版脚本。改动技能提示时，可对照[对话验收用例](tests/scenarios.md)检查实际回答。欢迎用虚构或脱敏用例报告问题。

[MIT License](LICENSE)
