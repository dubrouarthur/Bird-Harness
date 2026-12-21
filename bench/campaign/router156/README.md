# A tiny CPU model for Bird’s next action

**Adding relevant Git examples helped more than increasing the size of this network.** A lookup table using the previous two actions was stronger on this sample. The model stays offline. No decision, test result or Git operation is delegated to it.

The target is the first action category in the next model response. Predicting what Bird did and deciding what Bird should do are different questions. This experiment addresses the first one. It does not measure task success, call savings or ranking gains.

| CPU network | Local projects, held out in turn | Git, trained without Git | Git, trained with other projects | FP32 bytes | Median CPU µs |
|---|---:|---:|---:|---:|---:|
| 16 → 12 → 4 · 256 parameters | 68.23% | 39.37% | 60.28% | 1,024 | 16.49 |
| 16 → 128 → 64 → 4 · 10,692 | 70.05% | 42.10% | 63.71% | 42,768 | 25.53 |
| 16 → 384 → 240 → 4 · 99,892 | 67.97% | 37.97% | 60.98% | 399,568 | 37.19 |

Rates pool the decisions in each fold and average five initialization seeds (156, 347, 598, 791 and 911). The five seeds repeat the same cases. The 99,892-parameter model ranges from 31.82% to 45.10% on Git without Git training. Each size uses tanh, full-batch gradient descent for 450 updates, step size 0.22 and weight penalty 0.002. Initialization scaling differs with width. Results apply to these configurations.

### How much can a table learn?

On Git, a table trained on the local tasks using the last action and whether an edit had occurred gets 182/286 (63.64%). Training the table on successful Git runs from other projects gives 187/286. Adding one preceding category and backing off to the shorter state gives **213/286 (74.48%)**, or 73.7% giving each project equal weight. This last comparison is exploratory. It was proposed after observing poor transfer. The networks in the mixed experiment retain the entire local set while the best table uses only the Git examples. Comparing architectures directly would require another matched data experiment.

### Inputs and safeguards

The [local data](actions.json) covers 60 trials of H154 and H155 on ten development projects, three repetitions each. There are 384 next-response observations after excluding each opening request. The [Git transfer set](transfer.json) has 286 observations from 25 graded H154 and H155 trials on eight other internal projects, across two inference profiles. A trial with missing logs or no verdict is absent. The sample includes both failed and successful trials. No Harness Hub task, competitor trace, benchmark answer, user project or conversation text was used for training.

Each record holds a project key for grouping, a version, the repetition or Git profile, and a sequence of action categories. Spaces separate model requests. Within a request, r denotes read, w edit, x a shell command with zero exit, e nonzero, u uncertain, f tool refusal or error, o other, and a dash no recorded action. The target has four categories, read, edit, run or other. The last includes an empty response, which must never be interpreted as a successful finish. A successful shell exit does not establish that a test passed.

Only action categories strictly preceding the target enter the 16 inputs. They summarize recent action types, edits, failures, request count and shell activity. Project names, version, scores, future actions, prompts, commands and file contents are excluded. A held-out project is excluded across all versions, repetitions and profiles. The mixed experiment adds only [13 successful Git demonstrations](demonstrations.json) from six project families, omitting all demonstrations from the project currently evaluated. It was run after the initial transfer result. These are action prefixes, not independent samples, and a successful trace may include unnecessary actions.

### Reproduce on a CPU

Run in `bench/campaign` with Python 3.12 and NumPy 2.3.5. No provider, credential or GPU is needed. The commands write experiment results and weights in this directory. The saved models use seed 156 trained on the ten local projects. The mixed evaluation refits per project and does not supply a deployed model.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m router156.train
python -m router156.scale
python -m router156.scale --git
python -m router156.scale100
python -m router156.mixed
python -m router156.compare
python -m router156.timing32
python -m pytest -q router156
```

The models [256](weights.json), [10,692](weights_10k.json) and [99,892](weights_100k.npz) are supplied with the [FP32 loader](timing32.py). The NPZ contains numeric arrays loaded with pickle disabled. Byte counts refer to FP32 arrays in memory. Timing uses one example at a time, feature extraction and argmax included, with preloaded weights and a single BLAS thread. The figures are medians of eleven batches of 500 predictions on the development CPU. They exclude startup, provider latency and tool execution.

The [integrated recovery graph](../../../birds/canvas/recovery_graph.py) is separate and deterministic. To judge a learned recommendation in the future, freeze the network and the stronger table before a fresh project draw, compare both against the unmodified agent, and require an independent final outcome alongside the call and cost deltas. Neither predictor has been used to bypass verification or shorten a real trial.
