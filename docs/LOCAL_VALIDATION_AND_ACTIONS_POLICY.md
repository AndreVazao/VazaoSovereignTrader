# Local Validation & GitHub Actions Policy

Last reviewed: 2026-12-01.

## Objective

Use local validation when the owner's Windows PC is available, and use GitHub Actions for reproducible hosted checks, platform-specific packaging, and security-sensitive validation. The workflows are path-filtered: a push or pull request only starts a workflow when at least one changed path matches its configured filters (or the workflow file itself changes).

## Local-first rule

From the repository root on Windows:

- `powershell -ExecutionPolicy Bypass -File .\\scripts\\run_local_validation.ps1` — Python test suite.
- Add `-Scope shared-learning` for Node tests and build.
- Add `-Scope windows` for Windows installer validation/build.
- Add `-Scope all` for all locally supported checks.
- Android remains environment-dependent and is not silently attempted on a normal Windows host.

A local pass is development evidence, not a substitute for hosted verification when packaging, platform-specific behavior, or a security-sensitive change warrants an independent environment.

## GitHub Actions triggers on main

The following workflow definitions were inspected on 2026-12-01. Their path filters are part of the trigger contract; changes outside those paths do not necessarily start the workflow.

| Workflow | Pull requests | Push to main | Manual |
|---|---|---|---|
| Python tests | Yes, matching `PC_ENGINE/**`, `tests/**`, `requirements-pc.txt`, or its workflow file | Same path filters | `workflow_dispatch` |
| Windows EXE | Yes, matching engine, scripts, installer, tests, requirements, public market-data doc, or its workflow file | Same path filters | `workflow_dispatch` |
| Trading engine PAPER smoke | Yes, matching its explicitly enumerated engine, exchange, storage, PAPER/recovery/safety test, benchmark, requirements, or workflow paths | Same path filters | `workflow_dispatch` |
| Connector sandbox Linux | Yes, matching its enumerated sandbox/runtime source, tests, build script, sandbox docs, or workflow file | Same path filters | `workflow_dispatch` |

Additional Windows EXE release trigger: push tags matching `pc-v*`.

The Windows workflow includes EXE build/smoke checks and installer-related validation. The PAPER workflow is a focused lifecycle and safety suite, not a complete certification of trading readiness. The Linux workflow validates Bubblewrap and packaged-runtime enforcement in CI; passing it does not mean the sandbox is integrated into the production supervisor or that third-party connectors are enabled.

Other workflows (including Android, Shared Learning, scheduled artifact maintenance, and security scanning) have their own trigger definitions. Inspect the corresponding YAML before assuming they are manual-only or automatically triggered.

## Hosted validation interpretation

1. A workflow is expected to run only when its configured event and path filters match.
2. A green check applies to the exact commit and jobs shown by GitHub Actions; record the tested HEAD in the PR.
3. A workflow not triggered because no path matched is **not applicable**, not a pass.
4. A Vercel preview is a deployment preview, not code validation.
5. CI packaging artifacts are not formal GitHub Releases and do not prove installation or endurance on the owner's physical PC.
6. Physical acceptance remains outstanding until the target Windows machine is tested.

Use hosted Actions when:
- a clean Ubuntu or Windows environment materially improves confidence;
- EXE/installer packaging needs independent verification;
- a security-sensitive change needs platform-specific checks;
- local hardware or software cannot reproduce the issue.

## Workflow dispatch

The GitHub connector available to this workflow may inspect workflow runs and jobs but does not necessarily expose a workflow-dispatch operation. Do not claim that a hosted run was manually triggered by ChatGPT unless the action is confirmed by the service response or the run itself.

## Relationship with Desktop Commander

When the PC is available, Desktop Commander can run the repository's local validation scripts without consuming GitHub Actions minutes. The local runner is explicit and fail-closed: a missing tool or failed command stops validation rather than being treated as a pass.

## Safety boundary

Local or hosted validation never authorizes REAL trading, transfers, or bypasses. PAPER/read-only operation and all independent execution gates remain unchanged.
