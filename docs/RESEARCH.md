# Research and naming

[AgentScope](https://github.com/agentscope-ai/agentscope) already names an active agent framework. Exact-name [GitHub repository search](https://github.com/search?q=runloom-audit&type=repositories) returned zero results and the [PyPI JSON endpoint](https://pypi.org/pypi/runloom-audit/json) returned 404 during planning. Runloom Audit is provisional. Recheck names and trademarks before publication. These checks do not reserve a name.

The comparison uses upstream documentation. Setup effort is a qualitative estimate based on required components, without head-to-head testing.

| Project | Design and strengths | Setup and scope tradeoff |
|---|---|---|
| [ccusage](https://github.com/ccusage/ccusage) | CLI parses agent usage records | Low, package runner and existing logs. Focus on spend rather than filesystem attribution. |
| [Langfuse](https://github.com/langfuse/langfuse) | Instrumented traces, prompt workflows and evaluations | Medium to high, SDK plus service or self-hosting. Outside processes need separate collection. |
| [Invariant](https://github.com/invariantlabs-ai/invariant) | Policies over message and tool traces, including prompt injection checks | Medium, Python integration and trace access. Requires visibility into agent content. |
| [Anthropic sandbox runtime](https://github.com/anthropics/sandbox-runtime) | OS filesystem and network restrictions | Platform prerequisites and policy setup. Enforcement is a distinct goal from retrospective review. |
| [osquery](https://github.com/osquery/osquery) | SQL tables for processes, connections and file metadata | Low for a shell query, higher for ongoing scheduled collection. Session grouping is custom work. |
| [Wazuh](https://github.com/wazuh/wazuh) | Endpoint agents, integrity monitoring and central analysis | Higher, endpoint and server setup. Fleet operations exceed a single laptop workflow. |

Three design decisions follow from these differences. A wrapper gives one session boundary across multiple vendors without requiring transcript access. Pairing an event stream with a final snapshot distinguishes temporary writes from lasting edits. Keeping redacted evidence and detection limits together lets reviewers question each inference without uploading a repository. This leaves semantic prompt injection analysis out of scope.

The [CLI integration table](../README.md#what-can-i-record) links to the vendor references consulted for invocation. No agent-specific event contract is assumed.
