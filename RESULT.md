Implemented `ghost.py` with status, wipe, dry-run, event-log clearing, PowerShell history/transcript cleanup, recent/prefetch/temp/browser file-list targets, Windows `SetFileTime` timestomping, and an isolated synthetic self-test. Added the requested `## ghost` README section.

Verify with `python ghost.py --self-test` and inspect status with `python ghost.py sweep`. The self-test passes without touching real system paths; live cleanup and timestomping require authorized Windows execution.

Open: none.
