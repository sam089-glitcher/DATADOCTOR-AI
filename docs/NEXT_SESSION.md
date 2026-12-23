# Release handoff

Start from the tip of codex/private-beta-audit. Confirm git status, current branch and local services. The implementation commit is 6d0d50e. The audited baseline was c2bca86. Read [the final report](FINAL_RELEASE_REPORT.md), [actual failures and results](RELEASE_TEST_EVIDENCE.md) and [gates](RELEASE_BLOCKERS.md). Use [the changelog](RELEASE_CHANGELOG.md) for the delta. Do not rerun migrations over existing customer storage.

The separate ddrc2301 test project was stopped after recovery. Its volumes and the restored copy were preserved. Disposable environment and test files remain in the ignored backend pytest cache. This cache is not a suitable backup destination for customers. The pre-existing dd-private-beta containers belong to a separate earlier build. For a clean demonstration use the disposable startup procedure in [the deployment guide](DEPLOYMENT_GUIDE.md) with unused paths and ports.

Next executable gate is a supervised pilot with the [demo script](PRIVATE_BETA_DEMO_SCRIPT.md), followed by a separately authorized private staging rehearsal with TLS, controlled identity, two tenants and encrypted off-host recovery. Obtain approved data lifecycle and notification destinations before handling real records. Never initiate public deployment, external mail or financial processing from this handoff.
