---
name: git-commit
description: "Use this skill whenever the user asks to commit code, submit changes, push code, or write a commit message. Triggers include: 'commit code', 'commit this', '提交代码', '帮我commit', 'push changes', 'generate commit message', '提交这次改动', '提交并更新日志'. Do NOT use for general git operations like branching, merging, rebasing, or repo setup."
---

# Git Commit

The commit is the record of the change, and the project's log is written from it.
The format and what the body must hold are in `constitution/coding.md` Rule 3;
this file only says how to get there.

1. **Look at what really changed**: `git status`, `git diff`. Unrelated changes in
   the tree: ask whether they belong. Conflicts: resolve them first.
2. **Split** unrelated changes into separate commits.
3. **Stage by name**: `git add <file1> <file2>`. Never `git add -A` unasked.
4. **Write the message** from the diff, the task and the tests you ran. Don't
   guess a reason or a test result: ask, or write 「没验证：…」. Example:

   ```
   fix(alerts): stop sending the same alert twice

   原因：重试时没查上一封有没有发出去，超时后会再发一封。
   改法：发送前先按 alert_id 查发送记录，有就跳过。
   验证：新增 2 项测试，全部 48 项通过；没验证：真实邮件服务器。
   遗留：旧的重复记录没有清理。
   ```
5. **Commit** with `git commit -F <file>`, or the way the project's `CLAUDE.md`
   prescribes. Report the hash, branch and files.
6. **Leave the project's log alone.** The CTO writes it (`agents/cto.md` → Daily
   log). Asked for 「提交并更新日志」, commit and say so.

Don't push, amend, force-push, rebase or delete branches unless asked.
