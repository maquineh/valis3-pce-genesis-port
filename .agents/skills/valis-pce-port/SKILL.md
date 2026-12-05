---
name: valis-pce-port
description: Continue o port de Valis III PC Engine CD para Mega Drive/Mega CD, retome do checkpoint e faça fork da conversa no Codex aos 75% de contexto.
---

# Valis III port

Use this skill while continuing the Valis III PC Engine CD port in this repository. The active checkpoint is [`docs/port-checkpoint-2026-12-01.md`](../../../docs/port-checkpoint-2026-12-01.md); treat the current checkout and working tree as authoritative.

## Resume the port

- Inspect the current Git branch, `git status`, and the checkpoint before changing files. Preserve existing modified and untracked files. Do not reset, clean, or overwrite local work to make a build or branch switch easier.
- Resume from the most recent dated checkpoint update and its exact next action. Use **De onde retomar** only if no later update supersedes it. Check current artifacts and commands before repeating work; record new evidence, failures, and the exact next action in the checkpoint.
- Keep generated test artifacts in a clearly named subdirectory under `build/`. Do not replace the validated release disc in `dist/` while working on experimental builds.

## Fork at 75% context

- Check the Codex context meter at the start of a substantial work segment and after unusually large tool output. When the client reports 75% or more, prepare the handoff at the first safe point in the current operation.
- Before the handoff, update the checkpoint with the current branch and commit, dirty-file summary, completed work, key command results, unresolved issues, and the next concrete action. Keep local modifications in place; a same-directory fork carries the working tree.
- Create a **conversation branch** by forking the current Codex task with `mcp__codex_app__fork_thread` and `environment: { type: "same-directory" }`. Omit `threadId` to fork the calling task. This is the context handoff; do not create a Git branch or a separate worktree for it.
- After a successful fork, send the child a concise continuation prompt with `mcp__codex_app__send_message_to_thread`. Include the checkpoint path, the next unfinished item, relevant commands and artifacts, current Git state, and any tests or captures that need review. The user has asked for the work to continue in the new branch.
- Once the continuation prompt is delivered, stop editing from the parent conversation so both chats do not change the same working tree. Tell the user the handoff is ready and identify the new conversation.
- If context is below 75%, continue the port in the current conversation. If the context meter is unavailable, do not invent a percentage; use the client's explicit near-limit signal and checkpoint before handing off.
