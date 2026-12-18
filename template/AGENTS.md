# Desktop workflow

- Check git status and the current ticket. After compaction, continue from the latest docs/checkpoints entry and actual diff. Never repeat a build just to recover context.
- Use native Microsoft controls. Run `winapp find-ui <control>` before designing UI. Verify framework compatibility.
- Implement one scoped change. Leave execution to the external Windows runner unless the user delegates it. Report unverified results honestly.
- Only the runner invokes Taskfile targets. Use task restore for dependency changes, task build for incremental Debug, task test or task smoke for existing binaries. Build once after changing inputs before trusting results.
- Reuse .artifacts slots. Never invoke raw compilers, override output paths, make scratch builds, clone test projects, isolate caches, clean, or change configuration to escape a failure.
- Busy runner? Wait. Locked file? Report path and PID. Failure? Preserve the first diagnostic and stop. Never kill unrelated processes. Release requires an explicit request.
- Keep work checkpoints in docs/checkpoints and record architectural decisions in docs/adr. Use conventional commits.
