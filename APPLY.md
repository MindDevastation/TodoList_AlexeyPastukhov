# Apply the source candidate to a separate branch

The archive is a full source overlay, not a binary Git bundle: it deliberately contains no legacy Git history, database or old secret. Exact source base is ffcc3a99749a284320e8afbf4370dffbaea381fd.

In a clean checkout of the owner's repository, verify that commit before creating the separate dev/portfolio-todo-hardening branch. If a branch of that name already exists, choose a new suffixed branch. Overlay the archive's files into that checkout, preserving the original .git directory. Remove the legacy database from the branch index only with git rm --cached -- db.sqlite3; do not delete or migrate the local original. The default app database is the new todo-local.sqlite3. Verify git status; stage source only and run the commands in README. No push, merge or public release is authorized by this instruction. The source candidate has no newly granted license.
