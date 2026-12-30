# Steps and gates, by name

"Gate", "step", "approve" and "check" each mean more than one thing around mill. So the first time you mention one in a task, a pull request or a reply, give its name, its type and where it's defined:

> `merge-decision` (mill gate step, brinestead's `gated-quick-fix`)

After that, the name alone is enough. Don't write "the merge gate" on its own, because mill has one called `merge` that works differently.

## Types

| Type | What it is | Defined by |
|---|---|---|
| skift gate | A node assigned to a person. What it blocks can't start until a person completes it. | skift |
| mill step | One unit of a workflow: a skill, check, gate or preparatory step. | mill, [Step](https://github.com/steading-ai/mill/blob/main/docs/domain-model.md#step) |
| mill gate step | A mill step of kind `gate`. If its `auto` policy doesn't approve it, mill files a skift gate and waits. | mill, [Gate](https://github.com/steading-ai/mill/blob/main/docs/domain-model.md#gate) |
| script | Ours. It runs on the Mac, outside mill's workflow. | `scripts/` here |
| GitHub review or status | An approval or a status on a pull request. It doesn't answer a gate. | GitHub, and the repository's own rules |

## Gates that stop a run

All of these are skift gates labelled `mill-gate`. Only a person can complete one.

| Name | Label in skift | Filed by | Defined in | Completing it means |
|---|---|---|---|---|
| `merge-decision` | `mill-step-merge-decision` | Our workflows' last step, a mill gate step | `mill/workflows/gated-quick-fix` and `mill/workflows/dependency-alerts` here | The run can end. It merges nothing. For ordinary work, `scripts/mill-finish` completes it after the merge. |
| parked run | `mill-step-<step>-park` | mill's circuit breaker, when a step runs out of retries. It isn't a step. | mill, `internal/run/breaker.go` | The run tries that step again. |
| blocked node | `mill-blocked` | mill, when it can't go on with a node at all. It isn't a step. | mill, `internal/run/run.go` | mill may take the node again. Fix the cause first. |

mill's own workflows have two more gate steps. Ours have neither:

- **`merge`** ends mill's `quick-fix` and `feature`. Its policy can approve it, and then mill merges the pull request.
- **`plan-approval`** comes before `implement` in mill's `feature`.

## Easy to mistake for one of those

| Name | Type | Defined in |
|---|---|---|
| Approving a pull request | GitHub review. Where `merge_on_approval` is on, `scripts/mill-land` acts on it. | GitHub |
| `owner-approved` | GitHub status that a locked branch requires | `.github/owner-approved` here |
| `review` | mill skill step. A second model session judges the change before the pull request opens. | `mill/workflows/gated-quick-fix` here, with the skill from mill's `feature` |
| `validate` node | skift node, not a gate. It blocks the work after the merge until the check is done. | Filed by `scripts/mill-finish`, worked by `scripts/mill-validate` |
| "Merged but broken", or a step only Josh can do | skift gate that blocks the `validate` node. mill didn't file it. | `scripts/mill-validate` |
| Task labelled `mill-land` | skift task for Josh that blocks nothing. It says why an approved pull request can't land. | `scripts/mill-land` |
