# OMNITRON voice commands. Drop this + omnitron_voice.py into ~/.talon/user/omnitron/.
# Context: active anywhere. Scope later if you want it only in the browser tab.
-
align: user.omnitron_align()
speak <user.text>$: user.omnitron_speak(text)
snapshot: user.omnitron_snapshot()
