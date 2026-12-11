---
name: valis-pce-port
description: Continue the Valis III PC Engine CD to SGDK/Sega CD port, verify assets and behavior from local media, and hand the ongoing work to a fresh Codex chat at 60 percent context usage.
---

# Valis III port

Read the current checkout's README and its linked parity findings. Check the Git diff and existing captures before regenerating files. Resolve the source disc revision, CUE track, INDEX 01, 2048-byte user offset, and the active HuC6280 bank for each new extraction. Use a Mednafen frame or recorded execution to establish visual IDs and behavior. Keep the source coordinates in RomProvenance and document conversion losses or unknown identities. For changes to the target, test the SGDK module inside the Sega CD image when a compatible emulator and BIOS are available.

The campaign checkpoint is [docs/port-checkpoint-2026-12-01.md](../../../docs/port-checkpoint-2026-12-01.md). Check the latest dated entry before resuming and record evidence and outstanding work there. Keep experimental artifacts under build/ and preserve the validated disc in dist/.

## Continue in a fresh chat

For ongoing work under the user's 60% handoff request, check usage at the start, after substantial tool output or milestones, and before finishing. Run `python <skill-directory>/scripts/context_usage.py` from the **owning chat**, once per check. The helper reads the latest usage event for the current chat and prints only the last request's token usage, window and decision. If telemetry is unavailable, use the current chat's context meter when available and report any measurement gap.

When the helper reports `handoff` and work remains, finish or stop active writers and record the working tree, verified results, blockers and next executable step. Use the Codex desktop project list to select the current checkout and create one fresh local chat in that project. Put the user's goal, limits, verification commands, file paths and outstanding work in its prompt. Carry forward the 60% rule. Confirm the returned chat ID, link it in the old chat and let the successor own the work. If creation has an uncertain outcome, check existing project chats before retrying. A successor starts with its own context measurement.
