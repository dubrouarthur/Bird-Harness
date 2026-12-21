# Does a forecast help Bird choose a shorter first edit?

This optional experiment leaves the installed agent unchanged. Real task outcomes belong in the [development ledger](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh157). The forecast below measures imitation of the next action. It cannot certify progress, success, a test or a delivery.

## What runs

1. The host groups executed actions and refusals by request. The predictor receives only the preceding groups as short codes. A file read, an edit, a command and other activity form four classes. A missing action belongs to the last class. It never signals permission to stop.
2. Count the next action after the last two classes and whether an edit has occurred. Back off to the most recent class and edit flag, then to the overall distribution. Fit counts on successful demonstrations from other Git projects. Tied counts use first occurrence.
3. On CPU a 16 → 384 → 240 → 4 network with 99,892 parameters estimates four probabilities from the same prefix. For each class add twice that probability to its count. The first seed (156) is fixed for the live experiment. One held-out checkpoint per project excludes all its attempts. The full model is reserved for previously unseen projects.
4. Only in an eligible externally checked Git task, after two distinct file reads and before a change, a predicted edit may trigger one suggestion to take a small complete step. The evidence graph checks for conflicting instructions, errors, incomplete receipts and revision changes first. During an existing retry after a truncated response, evidence determines the recovery message regardless of the prediction. The graph never invokes an operation or adds model turns. Other workflows retain their previous behavior.
5. The host verifies the fixed text in the outgoing message after context fitting. The pilot also checks it at the transport boundary. An outgoing message is distinct from an action taken or a correct result. No prompt, code, task text or model thought enters this classifier.

## Project-disjoint forecast

Each seed sees the same 286 decisions from 25 earlier runs on eight Git projects. The ten other training projects and the successful Git demonstrations from outside each fold train the network. The development cases were already known when this research started. Repeating seeds does not produce new observations.

| Seed | Table | Network | Hybrid | Decisions changed vs table | Hybrid macro across projects |
|---|---:|---:|---:|---:|---:|
| 156 | 213 | 174 | 213 | 0 | 73.72% |
| 347 | 213 | 173 | 214 | 1 | 73.96% |
| 598 | 213 | 176 | 213 | 0 | 73.72% |
| 791 | 213 | 175 | 214 | 1 | 73.96% |
| 911 | 213 | 174 | 214 | 1 | 73.96% |

The live seed made exactly the table's choices during replay. The most any other seed added was one correct forecast. Prefer the table alone for this purpose until the network shows a task-level gain. There is no evidence here of a gain on DeepSWE.

## Reproduction

From `bench/campaign` with NumPy 2.3.5. The weights and recorded predictions are included so the comparison requires no training.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m hybrid157.compare
python -m pytest -q hybrid157
# Optional retraining, replaces local checkpoints and predictions.
python -m hybrid157.fit
```

Pass `hybrid_router=make_router(exclude=project)` from `hybrid157.router` and `record_decisions=True` to `birds.standalone.session` for the evaluation profile. Leave out the router to disable forecasting. The dependency is confined to the experiment.
