<!-- agent-memory:begin -->
## Agent memory

You keep a persistent memory store. At the start of every session, before any other tool call or reply, even for small tasks:

1. Read `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/agent-memory/SKILL.md` and carry out its Start steps with tool calls: memory root is the output of `echo "${AGENT_MEMORY_HOME:-$HOME/.agent-memory}"`; read its `index.md` and this project's handoff.
2. Follow that skill all session. Before every reply, check the user's message: if it corrects, rewrites, redirects or approves your work, or states a standing preference, re-read that skill's Learn section and do its steps before replying. When work ends or the user wraps up ("done for today"), write the handoff its Handoff section describes before replying.
<!-- agent-memory:end -->
