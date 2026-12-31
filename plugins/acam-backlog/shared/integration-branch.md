# Integration branch

Read by `acam-backlog:deliver-story` (Plan), `acam-backlog:fix-bugs`, `acam-backlog:review-story`, and `shared/inputs.md` to find `<base>`: the remote-tracking ref of the branch a project's work starts from and merges back into. Run it after `git fetch --prune origin`.

1. The project's root `CLAUDE.md` names the branch work integrates on (``Branches: work integrates on `develop` ``): `<base>` is `origin/<that branch>`. It names none: `<base>` is the remote's default branch:
   ```bash
   git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null || { git show-ref -q refs/remotes/origin/main && echo origin/main || echo origin/master; }
   ```
2. Check: `git rev-parse --verify -q "<base>"` prints a sha. Nothing printed: stop and report that `<base>` is missing on `origin`.
