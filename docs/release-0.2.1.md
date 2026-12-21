# Bird 0.2.1 · shared controller

The CLI and the hosted app load the H166 action controller through one registry. The [parity test](../tests/test_controller_parity.py) pins the eight shared files. A new controller requires a coordinated update in both hosts. Never import private service adapters into the public repository.

The [installer](../install.sh) verifies the source archive at [01f9058a](https://github.com/dubrouarthur/Bird-Harness/tree/01f9058a59e8dc7a8b9429b91bc5217e38941e11). Run it again to upgrade. Python 3.12–3.14 is supported. Verify with `bird --version` and `bird demo`. Docker remains necessary for local project execution.

The source suite passed 3,168 tests with four skips. The archive was also checked against the controller manifest and installed twice on Linux. These checks do not measure model performance. The research worker and the product still use different transports. See the [previous release](release-0.2.0.md) for the execution model.
