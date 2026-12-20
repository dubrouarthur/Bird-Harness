# Bird community recipe

This directory prepares a submission for the [Harness Leaderboard](https://huggingface.co/spaces/harness-hub/harness-leaderboard). Its output is a declarative install and run recipe. It does not submit a pull request, spend credits or execute a benchmark.

## Prepare a final release

Build the exact public asset `bird-harness-<version>.tar.gz` from the reviewed checkout before generating the manifest. The generator reads the final version from `pyproject.toml`, checks that the CLI reports the same version constant, and compares the packaged CLI byte for byte with this checkout. The tarball must be installable as a Python project and contain `pyproject.toml` and `birds/` at its root. Keep the generated manifest outside the archive to avoid a circular checksum. Use the same immutable bytes for the release and the checker. A GitHub-generated source archive with an extra top-level directory is unsuitable.

Run these commands from the Bird-Harness project root. The default source repository is [dubrouarthur/Bird-Harness](https://github.com/dubrouarthur/Bird-Harness). Substitute the actual local paths and stable release URL. Python 3.11+ can generate the manifest. The optional official validator requires Python 3.12+ and PyYAML.

```bash
python -B -m unittest discover -s bench/community -v
version=$(python -IB -c 'import tomllib; print(tomllib.load(open("pyproject.toml","rb"))["project"]["version"])')
python -IB bench/community/build_manifest.py "dist/bird-harness-$version.tar.gz" \
  --homepage https://github.com/dubrouarthur/Bird-Harness \
  --release-url "$BIRD_IMMUTABLE_ASSET_URL" \
  --validate-with "$HLB_CHECKOUT"
```

The optional release URL overrides the default GitHub release URL. For a public Hugging Face repository use a revision-pinned HTTPS link to the asset under `resolve/<commit>/`. The generator rejects URLs that embed credentials, query strings or fragments. Verify the SHA-256 after downloading the public asset independently. The digest covers the project archive only. Transitive Python dependencies are resolved by uv during installation according to the package metadata.

## Validate and review

Set `HLB_CHECKOUT` to a trusted local checkout of the [upstream Space at c331c58f](https://huggingface.co/spaces/harness-hub/harness-leaderboard/tree/c331c58f2a3852711c2bd3d901e3d295bda7014f). The validator checks hashes of the relevant upstream files, invokes the official schema and cross-model conformity checks, and renders plans for every released model and effort. The upstream registry also contains deprecated and additional configurations. Each rendered plan is a dry run. Verify actual installation, a noninteractive task and ATIF output in a fresh disposable sandbox before requesting external evaluation.

For a reviewed contribution, propose only `bench/community/bird/manifest.json` and `bench/community/bird/logo.svg` under `community/bird/` through their announced channel. Do not send the generator, tests, credentials, task logs or local checkout. The worker passes its own sandbox key through `BIRD_API_KEY` and supplies the metered route, model, effort, context window and output limit. The `--isolated` switch signals that the caller already provided a disposable environment. It does not create an OS security boundary.

The board maintainers review the release. If accepted, a [community evaluation](https://harness-hub-harness-leaderboard.hf.space/community) is a separate, billable action. Check the current process and obtain approval before scheduling it.

### What the community run measures

The [frozen light evaluation](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/data/community_light.json) dated 2026-12-18b runs one attempt on 87 Terminal-Bench 2.1 tasks and 50 DeepSWE tasks for each of three setups.

| Setup | Effort | Attempts |
|---|---|---:|
| GLM-5.3-Flash | Low | 137 |
| DeepSeek-V4.1-Flash | Low | 137 |
| Inkling 2 Mini via DeepInfra | Max | 137 |

The 411 attempts have a combined router estimate of about USD 35. Check the current plan and caps before launching. The initial evaluation excludes Qwen4. The [promotion code](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/community_eval.py) requires a complete run in the first statistical group to advance. A local diagnostic, a valid recipe and a light evaluation are all distinct from a full leaderboard result. The full Qwen4 panel uses 87 + 108 tasks and three attempts per task.

### Reproduce the 0.1.9 installation

The [public source archive](https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/158f76c60fcad43e3d7876bc80676cb27ed47e5f/bird-harness-0.1.9.tar.gz) contains the unmodified package and documentation from [the tagged source revision](https://github.com/dubrouarthur/Bird-Harness/tree/243b59c6598337077eb16a4111a25bfc1a8b13ca). The release page lacked the required flat tarball. For this exact digest the generator now defaults to a commit-pinned download. Omit the release URL override for this build.

```bash
asset=bird-harness-0.1.9.tar.gz
curl -fsSL "https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/158f76c60fcad43e3d7876bc80676cb27ed47e5f/$asset" -o "$asset"
echo "9f378446bc0a85496151ca86b8c9214e750ef3cce5f36734f4553a4f25a7e8bd  $asset" | sha256sum -c -
git archive --format=tar 243b59c6598337077eb16a4111a25bfc1a8b13ca -- LICENSE README.md pyproject.toml birds | gzip -n -9 | cmp - "$asset"
python -IB bench/community/build_manifest.py "$asset" --validate-with "$HLB_CHECKOUT"
```

We downloaded and compared the bytes, installed the package in a clean Python 3.12 environment and checked the pinned schema, cross-model conformity and ten rendered routes. Two noninteractive tasks with a scripted loopback endpoint exercised file reading and a local Git change. Both ended successfully. Harbor 0.24 parsed the two ATIF traces with 3 and 9 steps. The Git case used shell commands. These installation checks do not establish parity with the research launcher or measure model quality. Bird has no official result in this report.

## Which limits apply

The manifest uses `--external-limits` in a disposable, independently timed and metered Harbor sandbox. The benchmark supplies the task deadline and the route's actual context window and per-reply limit. The agent still respects remaining context, checks for repetitions, detects nonprogress, and times out individual shell operations. The option requires an isolated task, a task file and a trajectory destination. The ordinary Docker launcher retains its finite trial limits. The earlier, capped pilots were conducted before this change. A successful dry run validates wiring only.

The 200-character board caption uses symbolic names for the supervisor's meter, model limits and trajectory destination. The executable command is the manifest's `run` field, rendered from actual plan values by the leaderboard worker.

## Update the release results

Before packaging, register each new iteration in `bench/campaign/random20/versions.csv` with its exact code revision. Store the corresponding independent grades in `random20/trials<SERIES>.csv` with the same header as `trials35.csv`. Keep all failures. Give infrastructure errors their own status and omit pending slots. Keep synthetic tests out of these files. All 20 tasks and 60 attempts are required for an overall score.

From the repository root, run the following commands. The first refreshes the six result pages, both README charts and their source CSV. The second runs the same consistency check enforced by the community release builder. The builder refuses stale results. A candidate missing any of the three historical tasks cannot extend that historical curve.

```sh
python3 -B bench/campaign/publish_results.py
python3 -B bench/campaign/release_check.py
```
