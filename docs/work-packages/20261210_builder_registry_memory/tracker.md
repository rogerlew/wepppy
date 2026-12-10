# Builder registry memory

The Forest contract checkpoint is `7e04d716a`. The master-based checkpoint is `6472c8740`. Section 7.2 of the project-owned config contract records the operator’s decision. The implementation shares the shipped registry across all callers in the process. Alternate-root tests exercise independent inventories.

All 104 targeted tests passed on the Forest runtime image. A copy of the Palouse project rendered 375,332 characters of HTML on each of two requests. The first render took 4.915 seconds including one 2.680-second registry build. The second took 0.655 seconds with zero builds. The earlier replay built the registry ten times per render.

The initial broad suite stopped at the native extension startup check with 509 passes because the validation image used an older WEPPpyo3 release. The corrected Forest replay was interrupted after 377 passing tests when validation moved to the master-based PR. Its receipt is `.wctl-test-runs/8fc8844ae70940c5a33017f3dd3bbb36/receipt.json`. The focused receipt is `.wctl-test-runs/ea52bf1650044b2b95b7ef6d6e3fa457/receipt.json`.
