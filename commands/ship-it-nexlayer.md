---
description: Ship this project to Nexlayer — build, validate, deploy, verify, return the live URL.
argument-hint: "[path or app description]"
---

Invoke the `ship-it-nexlayer` skill for $ARGUMENTS.

If no argument was given, use the current working directory. Follow the skill's six steps in order: `nexlayer_validate_yaml` must pass, and the checks it misses must be done, before `nexlayer_deploy`. Finish only after opening the live URL and a real route, and confirming they serve what you deployed.
