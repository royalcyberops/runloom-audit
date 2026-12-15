# Runloom Audit

**A security camera for your AI coding agents.**

Did that coding session touch a credential file, start an installer or change a workflow? Launch the CLI through Runloom, replay the observed activity and review what actually changed on disk. Everything stays local. No account, cloud collector or paid API is required by Runloom.

[Download the wheel and checksums](https://github.com/royalcyberops/runloom-audit/releases/tag/v0.1.0). Install the wheel with Python 3.11+ in a virtual environment. Run the monitor from the workspace you want to observe.

```sh
python -m pip install runloom_audit-0.1.0-py3-none-any.whl
runloom monitor -- codex
runloom dashboard
```

Open the private URL printed in the terminal. For live activity, start the dashboard in a second terminal before the run. Try **runloom demo** to add a clearly labelled synthetic recording without launching an agent. This is a public preview. [Windows, macOS and Ubuntu CI passed for v0.1.0](https://github.com/royalcyberops/runloom-audit/actions/runs/49483627819).

![Dashboard with a synthetic credential warning](docs/overview.png)

## Review a run in three steps

1. Open **Live Activity**. Search for a path, process ID or rule. Use the scrubber or play one event per second. Times are local.
2. Open **Security Findings**. Each flagged event includes evidence, why it matters, a suggested response and limits. A command match cannot prove that the operation completed.
3. Open **File Changes** to separate final changes from temporary writes. Check **Reports** to download JSON, HTML or Markdown. Inspect before sharing.

![Recorded replay of the synthetic session](docs/replay.gif)

## Install on Windows

In PowerShell, from the folder containing the wheel, create an isolated environment. Activation is optional.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .\runloom_audit-0.1.0-py3-none-any.whl
$recorder = (Resolve-Path .\.venv\Scripts\runloom.exe).Path
& $recorder doctor
& $recorder monitor -- python -c "print('hello')"
& $recorder dashboard
```

Use a native agent executable on PATH. Batch shims (.cmd and .bat) are intentionally rejected. With npm-based agents, pass node.exe and the absolute, trusted JavaScript entry point directly. The session will be labelled Terminal. Windows CI is configured. Manual Windows verification is pending.

## Build from source

Use Node 24, npm and Python 3.11+. From a clean checkout with an active virtual environment, build the UI before installing. A plain source install without that step omits the dashboard.

```sh
npm --prefix web ci
npm --prefix web run build
python -m pip install .
runloom doctor
runloom monitor -- python -c "print('hello')"
runloom sessions
runloom report --format json
```

For Linux or macOS, create the environment with `python3 -m venv .venv` and activate with `source .venv/bin/activate`. For wheel packaging run `python -m pip install build` then `python -m build --wheel`. See [contributing](CONTRIBUTING.md) for tests.

## What can I record?

| Invocation | Evidence |
|---|---|
| `runloom monitor -- codex` | [Codex CLI](https://developers.openai.com/codex/cli/) executable and observable children |
| `runloom monitor -- claude` | [Claude Code](https://code.claude.com/docs/en/cli-reference) through the same subprocess wrapper |
| `runloom monitor -- gemini` | [Gemini CLI](https://geminicli.com/docs/cli/cli-reference/) through the same subprocess wrapper |
| `runloom monitor -- python script.py` | Generic executable, sampled descendants and peers |
| `runloom monitor --watch ../shared -- codex` | Also watch a directory you have permission to observe. External paths get a separate warning. |
| `runloom scan .` | One inventory with sensitive path and credential indicators |
| `runloom report SESSION_ID --format html` | Selected session to stdout. Omit ID for the latest run. |

These wrappers do not read agent chats or use undocumented hooks. Terminal input, output, prompts and full command lines are excluded from recordings. Use the normal authentication required by your own agent. Runloom has no enforcement or sandbox capability.

## Policy

Run `runloom init` to create the [default YAML](docs/policy.yaml) if absent. State lives in ~/.runloom or RUNLOOM_HOME. Keep it outside monitored roots in a private directory. Reload by restarting the dashboard and launching a new recording. The UI shows current settings. Events retain their original findings.

- Patterns are case-insensitive shell globs. Use forward slashes for relative paths. A star can cross directory boundaries. Sensitive patterns also check basenames.
- `allowed` defines expected paths in the primary workspace. `protected` adds watch patterns. Neither setting excludes files from observation.
- `commands` matches transient joined arguments. `destinations` matches numeric IP:port strings, for example `192.0.2.*:443`. No reverse DNS or traffic inspection.
- `threshold` sets the minimum for CLI warnings at session end. All findings remain inspectable. Levels are Informational, Low, Medium, High and Critical.
- `retention_days` defaults to 30. Opening the store prunes expired completed sessions. Exports are separate.

## Choosing a tool

| Need | Start with |
|---|---|
| Local process and file evidence during one agent run | Runloom Audit |
| Token costs from existing logs | ccusage |
| Instrumented model traces and evaluations | Langfuse |
| Endpoint integrity monitoring across a fleet | Wazuh |
| Enforced execution restrictions | An OS sandbox suited to your platform |

See [research and tradeoffs](docs/RESEARCH.md), [architecture](docs/ARCHITECTURE.md), [security assessment and known limits](docs/SECURITY.md), [test results](docs/VALIDATION.md) and [roadmap](ROADMAP.md).

## Container CLI

The optional image monitors processes launched inside the container. For a Linux x86-64 build on Python 3.12 with the wheel in dist, prepare a clean wheelhouse matching the target architecture.

```sh
python -m pip download --only-binary=:all: dist/runloom_audit-0.1.0-py3-none-any.whl -d wheelhouse
docker build --network=none -t runloom-audit:wheel .
docker run --rm --network none runloom-audit:wheel monitor -- python -c "print('ok')"
```

The example discards container state at exit. Use native installation for the dashboard and host monitoring.

MIT · Maintained under **@royalcyberops** · [Report a security concern](SECURITY.md)
