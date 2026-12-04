# v2.2 browser artifacts

No PNG screenshots captured. Both Chromium runs stopped on the first local navigation with `ERR_BLOCKED_BY_ADMINISTRATOR`.

- `test-artifacts/390x844-dark-failure.zip`: actual Playwright trace of the failed catalogue browser run.
- `test-artifacts/catalogue-run.json`: exact catalogue runner result.
- `RUN_SCREENSHOTS.txt`: actual screenshot runner output.
- `RUN_CATALOGUE_BROWSER.txt`: actual catalogue E2E output.

The browser failure is a blocker, not a successful UI test. Axe-core and performance checks remain unimplemented.
