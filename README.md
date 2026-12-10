# agentkern

agentkern is the core of a local agent for long sessions with a language model. It keeps the agent's context as an append-only event log. When the context window fills up, it folds, evicts or summarizes parts of the session as reversible overlays on that log. The original turns stay stored, so you can see where each token in the prompt came from and bring back anything that was reduced.

agentkern has no user interface of its own; a host program adds one. It talks to a local model server, so your data stays on your machine.

## What it contains

- **Event log and assembler:** the session is stored as an append-only log of events in SQLite; the assembler builds the prompt from it and counts its tokens in one place
- **Reversible reductions:** fold, evict, drop and segmented summaries with nested roll-ups
- **Tool registry with one gate:** writes, deletes, shell commands and skill installs wait for approval there
- **Sandbox:** writes limited to configured folders, tool output scanned and secrets redacted before storage
- **Skills:** behaviours written as `SKILL.md` recipes, each with its own write permissions
- **Findings store:** the agent condenses raw material into findings it can search and expand again
- **Snapshots:** a saved point in the chat together with its git commit
- **Eval harness:** runs a model with and without these mechanisms and reports the difference, with committed baselines

## Install

```
pip install agentkern
```

Requires Python 3.11 or newer and a model server with an OpenAI-compatible API, such as `llama-server` from llama.cpp.

## Where it keeps data

- `.agentkern/` in the project: the session database, logs, skills, hooks and the ignore list
- a folder per user for settings, models and tokenizers: `~/.config/agentkern` on Linux, `~/Library/Application Support/agentkern` on macOS, `%APPDATA%\agentkern` on Windows

`AGENTKERN_PROJECT_ROOT` names the project, and `AGENTKERN_DB_PATH` moves the session database elsewhere.

## Status

agentkern was extracted from craftwerk. Its interface may still change before version 1.0. It is developed and tested on Linux; macOS and Windows are untested.

## Used by

- [craftwerk](https://github.com/zPirx/craftwerk), a Qt desktop app for working with a local coding agent
- [rldeck](https://github.com/zPirx/rldeck), which uses agentkern for its training autopilot

## License

MIT, see [LICENSE](LICENSE).

## AI policy

The code here is drafted by AI and directed and verified by me, with no autonomous agents or agent swarms. The full policy is in [AI_POLICY.md](AI_POLICY.md); how to contribute is in [CONTRIBUTING.md](CONTRIBUTING.md).
