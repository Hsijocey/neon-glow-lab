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

## 青色预设 + 上传导出（2026-11-28）
- 预设「青」：量自 `psd-look/wburns`（WBurns.psd 荧光国徽：字身颜色叠加白、外发光 滤色 #0AD6E8 8px；实测字身 243,255,255、近光晕 88,234,243）。`PRESETS.cyan`、`STACK.cyan`（后排压深青）、参考图 `glowref/13.png`（PSD 成品里的国徽裁图）。叠字暗缝颜色改成按预设 `seamRGB`（青用深青，红/金仍是暖棕）。
- 上传图片以前只出现在预览里，导出区默认停在「叠字」，用户以为不能导出。现在：上传后导出区自动切到「上传的图标」并滚过去，旁边有「导出这张」按钮；「去纯色底」默认开：没透明通道的图（JPG、白/黑底）按四角平均色抠底（色差 <30 透明，30–70 渐变）。已在浏览器验证白底 JPG → 55–90px 透明 PNG（四角 alpha 0）。

## 艺术字栏（2026-11-28，页面下半「艺术字」）
- 来源：用户的 `Downloads\2023-02-03_economic_boom.psd`（64×64，只复原其中 Group 3 的 ℛℳ 金属花体字，火箭/火焰不管）。拆解与拟合脚本在 `psd-look/boom/`（`rm_render.py` 是 numpy 版，网页 `artRender` 与它逐像素一致，均差 <1 级）。
- 字形：PSD 里的字是栅格化的智能对象（122×63，`art/rm_glyph.png`），没有字体信息。R 与 Cambria Math 的 ℛ 重合 0.88，M 不是同一字体 → 默认直接用原字形；「自己输入」用 Cambria Math 花体（A–Z/a–z 自动转数学花体码位），没装 Cambria 的设备退到 STIX Two Math / serif。
- 质感 = 图案叠加（PSD 自带 Pattern 2，`art/metal_pattern.png`）→ 黑色渐变叠加 → 细斜面浮雕 → 字下黑色外发光 + 投影。PS 里斜面「大小 0」实际仍有约 0.8px 的边缘高光（不加误差 34 级，加了 13 级）。图案缩放/偏移、渐变强度、斜面深度是对原图搜出来的（`fit2.py`），亮度相关 0.94。
- 打光 = 两团「叠加」暖光（黄 #F7DA5A 60%、橙 #DE8F21 30%，在 M 上，径向剖面按 PSD 量的）；不打光 = 去掉这两团。
- 导出尺寸 `ART_SIZES = [30,40,50,60,70,80]`（用户要求 30–80 每个都要），打光/不打光各一套，透明 / 纯黑 / 原底色 #000A0D，可选是否把黑色暗边算进裁切。内部按 k=4（256 画布）渲染再缩。
- 这一栏「不算荧光」，和上面的霓虹预设/导出完全独立（自己的控件 art*、自己的导出）。
