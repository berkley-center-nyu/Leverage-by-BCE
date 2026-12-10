# When a step stops: two failed fixes, or a cut

Read only when a step (or a fix) has failed its second fix in this chat, or can't pass its check as written, or won't fit the time left.

## Two failed fixes

`git stash push --include-untracked -m "failed attempt, step <n>"` in `product/` (the attempt is kept, the branch is back at the last commit). Save `state: "stopped"`, `check_result: "failed"`, `back_to` (the last done step's or fix's commit, or `repo.first_commit`), `make.restart_needed: true`, and `waiting_on_student` "Open a new chat in this folder and type /build-make, so a fresh session tries this step again." Rebuild. Card: the printed title (it says Make stopped), "Your call: nothing to decide here", "When you're ready: open a new chat in this same folder and type /build-make". This chat never clears `restart_needed`.

## The stop: a cut to the later list

Only the student cuts. If a step can't be built in the time left, or its check can't pass as written, save `waiting_on_student` naming it, and ask:

```
Step <n>, "<change>", <can't pass its check as written | won't fit in the time left>. What do you want to do? 1) Keep going on it, 2) Cut it to the later list for now.
```

On 2: `state: "cut"`, its later entry (`data-make.md`), and the next step. Its check stays; /build-check still tests every criterion.
