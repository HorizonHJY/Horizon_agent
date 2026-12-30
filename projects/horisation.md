# Arch Bay (Horisation) — Acceptance Record

Applies the general pipeline in `WORKFLOW.md`; the extra gates below are Arch Bay-specific.

## Frontend design review

**Arch Bay 界面改版先给 Horizon 看样稿。** 这条优先于通用流程中「自查后直接开发」。在仓库外画出 390 和 1440 的实际比例，先过[前端经验本](../agents/lessons/frontend.md)的样稿关卡。把图片直接贴进对话。涉及动效时给能播放一整轮的 GIF 或短视频，另附关键帧。若图片打不开，先换交付方式。确认设计后再改产品代码和开 PR。保留已认可的部分，只调整被指出的问题。上线另看明确授权。

- **简约、清新、有层次。** 跟随站点字号和间距，给文字和操作留白。用自然配色、少量明暗和不完全对称的轮廓。避免通用高光图标、过大标签、无关人物和页底布景。手稿看构图与动线，参考图看光色与质感。
- **让动作说明选择。** 一张卡突出一个动作。先试角落、边框和局部反馈，别让动效挤动内容。遮字检查能否区分，静音看一轮检查动作的先后和联动。另测减少动态效果、长文案和深浅主题。
- **真心话 · 大冒险 V4（2026-12-27，Horisation #87）。** 绿框内小叶随卷风走，左上弯曲日芒旋转并带黄晕，火焰沿四边跳动配左下小火山，随机轮换三种天气。哑光红心每跳一次，卡片轻动、上方落小心。闪电从云层往下劈完才闪。其他页面按功能选动作，不照搬这些图案。
- **插画画风：水墨水彩（2026-12-30，只属于 Arch Bay）。** 深棕黑手绘墨线，粗细有变化，暗部用细密排线；水彩、水粉上色，看得见纸纹；钴蓝、暖金黄、奶油纸色、草绿，少量砖红。它是[定画风的方法](../horizon_prompt/design/art-style.md)的一个例子：从 Horizon 喜欢的塔罗新牌面取画法，去掉牌框、符号这些塔罗元素，三张样图看过后重画了娱乐页的 10 张封面。界面颜色、按钮、表单和正文不跟着变；农场游戏里面仍用自己的卡通画风。
- **静态图放在固定位置，换图用同名文件。** 路径都在 Horisation 仓库：
  - 娱乐页封面：`frontend/public/fun/<card>.webp`，换图后把 `frontend/src/pages/FunGroup.jsx` 图片地址的 `?v=` 加一。
  - 塔罗新牌面：`frontend/public/tarot/upgraded/<id>.jpg`，同时换 `frontend/public/tarot/thumb/upgraded/<id>.webp`。
  - 宠物店背景：`frontend/src/assets/pet-shop/` 的 `phone`、`wide`、`door`（webp），猫和文字不画进图里；柜子位置变了，同时改 `frontend/src/lib/petShop.js` 里的位置。

## Acceptance checks

- **UI acceptance is the heaviest.** The agent operates the UI tests, checks for regressions in nearby flows, measures 390 and 1440, and sends screenshots to Horizon. Horizon must confirm before production.
- **GitHub checks (2026-12-27).** How to read them: `WORKFLOW.md` Rules.
  - `Frontend tests and build`: `npm test` (unit tests, i18n shadow check, release script tests) and `npm run build`, on every PR.
  - `pytest (Python 3.11)`: the backend tests, on every PR except those that only change docs or `frontend/**`. There it does not run and is not waited for.
  - Neither opens a browser: the route smoke, contrast, 390/1440 screenshots and iPhone items below still need someone to run them.
- **Route and interaction smoke.** Each touched route loads at 390 and 1440 with zero pageerror/console error and a non-empty root; the primary interaction has a smoke test.
- **Contrast and layout.** Text/background contrast is checked; no horizontal overflow or clipped content.
- **Chat card check.** A diff touching `Friends.jsx` chat rendering must be opened at 390 width against a conversation containing a card message; confirm the page renders instead of a blank screen.
- **Evidence (changed 2026-12-24).** Test and acceptance images go in the PR, not in the repo. This overrides the `Doc/fix-shots/` default in `WORKFLOW.md` ⑤ and in the agent files (`frontend-developer`, `frontend-designer`, `frontend-reviewer`, `data-viz`, `requirements-analyst`, `doc-updater`, `taste-reviewer`) for Arch Bay.
  - Screenshots, screen recordings and sample PDFs are not committed to git. Attach them in the PR description or a PR comment, or as a CI artifact. Keep local copies outside the repo.
  - Written results stay in the repo: the result in the commit's 验证 line; measurements and review verdicts in `Doc/fix-shots/<date>-<topic>/verification.md` (text files only). Point to images by PR link. A `/tmp` path is not evidence.
  - Before production, the 390 and 1440 screenshots still go to Horizon, and the release waits for his nod.
  - Images the product itself uses are not affected.
  - If the tools at hand cannot upload an image to the PR, say so in the PR and propose a workable way (a CI artifact, or sending the images to Horizon directly). Do not commit them instead.
  - Old screenshots already in the repo stay for now; no deletion and no history rewrite.
- **Release check.** `release.json` is bumped; deploy is complete only when `/api/version` returns the pushed sha. A failed or rolled-back deploy is reported in the same turn.
- **iPhone PWA.** Mobile keyboard, safe-area and viewport changes are held to one real-device iPhone PWA check before the release bump; Chromium emulation is not evidence.
- **Merge gate.** Read the implementer's evidence README; resolve or name any skipped item; the `Reviewed-by:` line in the PR description must state the actual review result, or no release is cut.
- **Release sha rule.** `release.json` 的 `git_sha` 必须等于 `main` 实际部署的 commit：用 squash 或 fast-forward 合并，或让 deploy workflow 在构建时写入 sha；不一致即为部署检查失败。

