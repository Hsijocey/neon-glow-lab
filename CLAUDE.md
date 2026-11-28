# 霓虹光效实验台 · 交接说明

公开网址：<https://hsijocey.github.io/neon-glow-lab/>（GitHub Pages，仓库 Hsijocey/neon-glow-lab，公开）

- `index.html` = `tno-event-maker/work/glow_lab.html` 的发布副本。**改的时候改 work 里那份，再拷过来推送**（或者以后直接在这里改，并同步回去）。
- `glowref/` = 用户提供的 TNO 俄罗斯线截图（1–4 红、5–11 金、12 叠字），页面里当参考图显示。
- 研究结论、配方、叠字规律、按像素导出的做法都写在 `tno-event-maker/CLAUDE.md` 的「红 / 金霓虹光效研究」一节。
- 用户说要把这套效果合并进「金欧工作台」（还没找到是哪个工具，**不是** TNO 事件制作器，那边已撤回）。
- 踩过两次的坑：行尾加 `// 注释` 时，如果后面同一行还有代码，代码会被注释吃掉。改完先跑一遍 `node --check`（把 `<script>` 抽出来检查）再推。

发布：
```
cd C:\Users\Lyu\ClaudeAgent\neon-glow-lab
C:\Users\Lyu\ClaudeAgent\tools\mingit\cmd\git.exe commit -am "..." ; C:\Users\Lyu\ClaudeAgent\tools\mingit\cmd\git.exe push
```
