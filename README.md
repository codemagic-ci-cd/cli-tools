<p align="center">
  <img alt="Codemagic" src="https://raw.githubusercontent.com/codemagic-ci-cd/cli-tools/master/assets/codemagic-logo-blue.svg" width="260">
</p>

<h1 align="center">Codemagic CLI Tools</h1>

<p align="center">
  Command-line utilities and a Python API for mobile CI/CD:<br>
  app builds, code signing and store deployment for iOS and Android.
</p>

<p align="center">
  <a href="https://pypi.org/project/codemagic-cli-tools/"><img alt="PyPI" src="https://img.shields.io/pypi/v/codemagic-cli-tools?color=0031ea"></a>
  <a href="https://pypi.org/project/codemagic-cli-tools/"><img alt="Python versions" src="https://img.shields.io/pypi/pyversions/codemagic-cli-tools"></a>
  <a href="https://github.com/codemagic-ci-cd/cli-tools/actions/workflows/run-checks.yml"><img alt="Checks" src="https://github.com/codemagic-ci-cd/cli-tools/actions/workflows/run-checks.yml/badge.svg"></a>
  <a href="https://github.com/codemagic-ci-cd/cli-tools/blob/master/LICENSE"><img alt="License" src="https://img.shields.io/pypi/l/codemagic-cli-tools"></a>
</p>

---

The tools power mobile app builds at [codemagic.io](https://codemagic.io), and work just as well on your
laptop or in any other CI environment.

- **Scriptable**: every tool is a plain executable with predictable output, `--json` output for listing and lookup actions, and secrets
  accepted from environment variables or files (`@env:NAME`, `@file:path`).
- **Importable**: the same actions are available from Python through the [`codemagic.tools`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/src/codemagic/tools/__init__.py) package.
- **Cross-platform**: most tools run on Linux, macOS and Windows. Only `keychain`, `xcode-project` and `app-store-connect publish`
  need macOS.

## Installation

The recommended way to install is with [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs the tools
into an isolated environment and puts the executables on your `PATH`:

```shell
uv tool install codemagic-cli-tools
```

Update or remove them later with `uv tool upgrade codemagic-cli-tools` and `uv tool uninstall codemagic-cli-tools`.

Without uv, use [pipx](https://pipx.pypa.io/) or pip:

```shell
pipx install codemagic-cli-tools  # or: python -m pip install codemagic-cli-tools
```

Try a tool without installing anything:

```shell
uvx --from codemagic-cli-tools git-changelog --help
```

To use the Python API in your own project, add the package as a dependency:

```shell
uv add codemagic-cli-tools      # or: pip install codemagic-cli-tools
```

Python 3.8 or newer is required. Some tools also need external software, such as a Java runtime for
Android tools or Xcode command line tools for `xcode-project`. The requirements are listed in each tool's documentation.

## Quick start

Get the latest TestFlight build number of your app and increment it for the next build:

```shell
export APP_STORE_CONNECT_ISSUER_ID=...
export APP_STORE_CONNECT_KEY_IDENTIFIER=...
export APP_STORE_CONNECT_PRIVATE_KEY="$(cat AuthKey_XXXXXXXXXX.p8)"

APP_ID=1234567890  # Apple ID of your app in App Store Connect
LATEST_BUILD_NUMBER=$(app-store-connect get-latest-testflight-build-number "$APP_ID")
echo "Next build number: $((LATEST_BUILD_NUMBER + 1))"
```

Generate a changelog from git history:

```shell
git-changelog --previous-commit "$LAST_RELEASE_SHA" generate
```

## Tools

| Tool | What it does |
| :--- | :--- |
| [`app-store-connect`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/docs/app-store-connect/README.md) | Publish to the App Store and TestFlight, and manage builds, signing files, beta groups and review submissions |
| [`google-play`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/docs/google-play/README.md) | Publish App Bundles and APKs, promote releases between tracks, and get the latest build numbers |
| [`firebase-app-distribution`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/docs/firebase-app-distribution/README.md) | List releases and get the latest build version from Firebase App Distribution |
| [`xcode-project`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/docs/xcode-project/README.md) | Apply code signing settings, build IPAs and run tests in Xcode projects |
| [`keychain`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/docs/keychain/README.md) | Manage macOS keychains and certificates |
| [`android-app-bundle`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/docs/android-app-bundle/README.md) | Build, inspect and sign Android App Bundles with Bundletool |
| [`android-keystore`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/docs/android-keystore/README.md) | Create and verify Android code signing keystores |
| [`git-changelog`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/docs/git-changelog/README.md) | Generate a changelog from git history |
| [`codemagic-cli-tools`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/docs/codemagic-cli-tools/README.md) | Show information about the installed tools |
| [`universal-apk`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/docs/universal-apk/README.md) | Deprecated, use `android-app-bundle` instead |
| [ReMynd](https://remyndai.com) | Desktop app that gives your computer local photographic memory for you and your AI agents; works with Claude Code, Codex, or any MCP agent on the free plan. |

Full reference for every action and argument lives in the [documentation](https://github.com/codemagic-ci-cd/cli-tools/tree/master/docs#cli-tools).
You can also get it from the terminal with `<tool> --help` and `<tool> <action> --help`:

```shell
keychain create --help
```

## Usage from Python

All CLI tools are classes in [`codemagic.tools`](https://github.com/codemagic-ci-cd/cli-tools/blob/master/src/codemagic/tools/__init__.py),
and the CLI actions are their methods. They return values instead of only printing them:

```python
import os

from codemagic.apple.app_store_connect import IssuerId
from codemagic.apple.app_store_connect import KeyIdentifier
from codemagic.apple.resources import ResourceId
from codemagic.tools import AppStoreConnect

app_store_connect = AppStoreConnect(
    key_identifier=KeyIdentifier(os.environ["APP_STORE_CONNECT_KEY_IDENTIFIER"]),
    issuer_id=IssuerId(os.environ["APP_STORE_CONNECT_ISSUER_ID"]),
    private_key=os.environ["APP_STORE_CONNECT_PRIVATE_KEY"],
)
build_number = app_store_connect.get_latest_testflight_build_number(ResourceId("1234567890"))
```

## Development

This project uses [uv](https://docs.astral.sh/uv/) to manage dependencies. Before starting development, please ensure that your
machine has `uv` available. Installation instructions can be found in their
[docs](https://docs.astral.sh/uv/getting-started/installation/).

Assuming you've already cloned the [repository](https://github.com/codemagic-ci-cd/cli-tools/)
itself, or a fork of it, you can get started by running

```shell
uv sync
```

This will install all required dependencies specified in the `uv.lock` file.

The source code of the project lives inside the `src` directory and tests are
implemented in the `tests` directory.

### Code formatting and linting rules

Automatic code formatting is done with the [Ruff Formatter](https://docs.astral.sh/ruff/formatter/).
Invoke formatting checks from repository root directory with

```shell
uv run ruff format --check .
```

Linting rules are enforced using the [Ruff Linter](https://docs.astral.sh/ruff/linter/).
Checks can be started from repository root with

```shell
uv run ruff check .
```

### Static type checks

A huge portion of the Python source code has type hints, and all public methods or functions
are expected to have type hints. Static type checks of the source code are performed using
[Mypy](http://mypy-lang.org/) from the repository root by running

```shell
uv run mypy .
```

### Running tests

[Pytest](https://docs.pytest.org/en/stable/) is used as the framework. As mentioned above,
tests are stored in the `tests` directory, separated from package source code. Test code layout
mirrors the structure of the `codemagic` package in the source directory.

Tests can be started by running the following command from the repository root:

```shell
uv run pytest
```

Tests that call the live [App Store Connect API](https://developer.apple.com/documentation/appstoreconnectapi),
[Google Play Developer API](https://developers.google.com/android-publisher) or
[Firebase App Distribution API](https://firebase.google.com/docs/reference/app-distribution/rest) endpoints
are skipped by default. To run them, set the environment variable `RUN_LIVE_API_TESTS` to any non-empty value.

The live tests also need the following environment variables:
- For App Store Connect:
    ```shell
    export TEST_APPLE_KEY_IDENTIFIER=...  # Key ID
    export TEST_APPLE_ISSUER_ID=...  # Issuer ID
    ```
    And either of the two:
    ```bash
    export TEST_APPLE_PRIVATE_KEY_PATH=...  # Path to private key in .p8 format
    export TEST_APPLE_PRIVATE_KEY_CONTENT=...  # Content of .p8 private key
    ```
  Those can be obtained from [App Store Connect -> Users and Access -> Keys](https://appstoreconnect.apple.com/access/api).
  For more information follow Apple's official documentation about [Creating API Keys for App Store Connect API](https://developer.apple.com/documentation/appstoreconnectapi/creating_api_keys_for_app_store_connect_api).

- For Google Play:
    ```shell
    export TEST_GCLOUD_PACKAGE_NAME=... # Package name (Ex: com.google.example)'
    ```
    And either of the two:
    ```shell
    export TEST_GCLOUD_SERVICE_ACCOUNT_CREDENTIALS_PATH=... # Path to gcloud service account credentials with `JSON` key type
    export TEST_GCLOUD_SERVICE_ACCOUNT_CREDENTIALS_CONTENT=... # Content of gcloud service account credentials with `JSON` key type
    ```

- For Firebase:
    Either of the two:
    ```shell
    export TEST_FIREBASE_SERVICE_ACCOUNT_CREDENTIALS_PATH=... # Path to gcloud service account credentials with `JSON` key type
    export TEST_FIREBASE_SERVICE_ACCOUNT_CREDENTIALS_CONTENT=... # Content of gcloud service account credentials with `JSON` key type
    ```

### Pre-commit hooks

Optionally, the [pre-commit](https://pre-commit.com/) framework can be used to ensure that
the source code updates are compliant with all the rules mentioned above.

Installation instructions are available in their [docs](https://pre-commit.com/#installation).

The repository already contains pre-configured `.pre-commit-config.yaml`, so to enable
the hooks, just run

```shell
pre-commit install
```

---

<p align="center">
  Made with ❤️ by <a href="https://codemagic.io">Codemagic</a>. Licensed under GPL-3.0-or-later.
</p>
