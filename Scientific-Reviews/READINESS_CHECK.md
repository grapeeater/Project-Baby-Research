# Research campaign readiness check

Checked November 27, 2026, around 7:36 p.m. Eastern. This is a point-in-time readiness record, not a scientific research result.

## Decision: do not launch yet

The requested no-spending and worker-readiness conditions have not been verified. The supervising session has not dispatched any research or director agent. No model API calls, cloud purchases, model training, scientific experiments, downloads of datasets or weights, or changes to existing projects were made for this readiness check.

## Models and login

- The installed Orchestrate Studio model catalog reads the local Codex model cache, where `gpt-6.2-astra` and `gpt-6.2-sol` both appear as selectable models. The installed Codex CLI reported version `0.171.0-alpha.13.2` and `Logged in using ChatGPT`.
- Catalog presence and login are not proof that an Astra worker can complete this campaign or that the worker identity is independently verified. No new model-call probe was performed: the user requested one assignment per researcher and no extra agents or paid usage.
- The existing Studio window was inspected read-only. Its existing Architecture Lab project displayed uncommitted changes; those files and the Studio configuration were left untouched.

## Usage and spending boundary

- At the check, the account's usage screen displayed about **31% of the weekly included allowance remaining** and approximately **6 credits** in its balance. Automatic reload was off. Both values can change as other work uses the shared account.
- [OpenAI's credit documentation](https://help.openai.com/en/articles/12642688-using-credits-for-flexible-usage-in-chatgpt-personal-plans) states that eligible Codex usage can automatically draw from existing credits after the included allowance is exhausted. Turning off automatic reload only prevents automatic purchases; it does not establish that the existing credit balance cannot be consumed. The account screen did not display a control to disable use of existing credits for Codex itself. The separate control for other connected apps was off and does not establish Codex's behavior.
- Studio can bound task count, wall-clock duration, output size, concurrency, and failure count. Its displayed dollar allocations are estimates and are **not** an enforced provider billing cap; Codex workers report dollar cost as unknown. Those controls do not guarantee that four research assignments will stay within the remaining included allowance. Therefore the user-specified no-spending condition is not established.

## Worker execution and research access

- `codex doctor --summary` reported that the configured **elevated Windows sandbox provisioning is incomplete or outdated**. A prior Studio session in this conversation had a Codex worker report that its execution runtime could not be provisioned. That prior failure does not prove every current invocation will fail, but a successful current worker read/write operation has not been established.
- Repairing that sandbox was not attempted. OpenAI's [Windows sandbox guide](https://learn.chatgpt.com/docs/windows/windows-sandbox) describes administrator-approved setup and potential changes to Windows users and firewall rules. This research-only request does not authorize changing the existing environment.
- The supervising session could access an arXiv paper on the web. OpenAI's [Codex web-search documentation](https://learn.chatgpt.com/docs/web-search) describes cached search as the default for local Codex tasks, but actual web access inside a Studio researcher has not been verified. A successful supervisor lookup alone is not evidence that the three isolated researchers can independently search.
- The optional Baby Research skill referenced by the installed token-economist skill was not found in the local skill catalogs searched. The user's explicit preservation and research-only restrictions were retained. No consequential scientific research has been started.

## What must be resolved before dispatch

1. Establish a verifiable way for these Studio/Codex workers to stop at the included allowance without consuming the existing credit balance. Do not rely on a prompt, an estimated Studio allocation, or disabled automatic reload as a hard cap. If no such control exists, obtain a user decision consistent with the no-spending restriction before starting.
2. Restore or verify the configured Codex worker sandbox using an authorized, supported setup, without weakening protections or modifying the existing projects. Then verify workers can access the intended research tools and their own workspace. Do not silently switch models or providers.
3. Recheck current model availability, usage, and limits. Only after readiness is established should Studio launch exactly three independent Sol research assignments followed by one Astra synthesis and assessment; no additional agents, retries, or experiments.

The requested eight final research documents remain outstanding; no blank placeholders have been presented as completed deliverables.
