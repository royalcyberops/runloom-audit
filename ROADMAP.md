# Roadmap

## Before public preview

- Verify packaged install, terminal interruption, junction handling, npm launcher behavior and socket permissions on Windows. Run macOS and Linux CI.
- Profile a large repository, a burst of generated files and multiple sessions. Bound export memory and paginate historical events.
- Improve incomplete-run recovery, retention and filesystem race resistance. Seek independent review of data minimization.

## Next experiments

| Idea | Decision and success condition |
|---|---|
| Replay, credential indicators and process relationships | Already in MVP. Add a collapsible tree with process lifetime identifiers before presenting ancestry as definitive. |
| Agent behavior comparison | Compare two runs with matching workspace and coverage metadata. Highlight missing evidence. |
| Git reports and CI | Add machine-readable change summaries and opt-in CI annotations after report schema versioning. Never publish raw recordings as CI artifacts by default. |
| Community rules | Start with data-only packs and safe positive/negative fixtures. Reject executable plugins by default. |
| Permissions visualization | Require documented consent and permission events. Current process evidence cannot describe grants. |
| Risk score | Defer until repeated observations can be deduplicated and a score calibrated. Keep per-event explanations. |
| Local AI explanations | Defer pending an offline privacy review and memory benchmarks. Deterministic explanations already work without a model. |
