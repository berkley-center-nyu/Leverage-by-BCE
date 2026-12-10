# Handing the check to a new chat

Read only in a builder chat that wrote code for this build (it ran /build-make or changed `product/`), when the tool has no sub-agents: this chat never grades.

If Check isn't already waiting on a new chat, save `steps.check` `"running"`, `check.checker` `"new chat"` and `waiting_on_student` "Open a new chat in this folder and type /build-check. That chat checks the build afresh." and rebuild; the card's title is the one that save printed. If Check already waits on a new chat, make no save: the title is "Check: a fresh check, in its own chat". Card: that title, "Ready for a fresh check. This chat built the code, so it can't grade it.", "Your call: nothing to decide here", "When you're ready: open a new chat in this same folder and type /build-check". Stop.
