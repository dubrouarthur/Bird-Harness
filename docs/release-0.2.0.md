# Bird 0.2.0 · H166 project controller

Run the [installer](../install.sh) again to update. It verifies the SHA-256 of the [source archive](https://github.com/dubrouarthur/Bird-Harness/tree/6962963fecea5fe7359e14e587906683098665fe). The required Python version is 3.12–3.14. Run `bird --version`, then `bird demo` for an offline check. Real project commands still use Docker.

Bird uses the H166 OpenHands SDK 1.62.0 controller to classify model output, order tool actions and match observations to the right calls. The host retains control over model transport, approvals and the execution sandbox. An unmatched observation cannot count as a successful check. [OpenHands license](../birds/harness/h166/LICENSE.OpenHands).

Validation before publication included 3,168 passing tests, four skips, a fresh install, a repeat install and the offline demo. The [research results](../README.md#h166-research-snapshot--qwen4-35b-a3b--high-effort) use the separate benchmark runner. Inference totals exclude hosting and trials without a verdict. Docker with live model credentials was not exercised in the installer check.
