
upload
======


**Upload App Bundle at given path to Google Play and commit the app edit right away**
### Usage
```bash
google-play bundles upload [-h] [--log-stream STREAM] [--no-color] [--version] [-s] [-v]
    [--credentials GOOGLE_PLAY_SERVICE_ACCOUNT_CREDENTIALS]
    [--json]
    [--changes-not-sent-for-review]
    [--cancel-in-review]
    --bundle BUNDLE_PATH
```
### Required arguments for action `upload`

##### `--bundle, -b=BUNDLE_PATH`


Path to App Bundle file (\*.aab)
### Optional arguments for action `upload`

##### `--changes-not-sent-for-review`


Do not send changes for review. Indicates that the changes in this edit will not be reviewed until they are explicitly sent for review from the Google Play Console UI
##### `--cancel-in-review`


Cancel any changes currently in review and submit the edit together with them. By default, the commit fails if changes are already in review
### Optional arguments for command `google-play`

##### `--credentials=GOOGLE_PLAY_SERVICE_ACCOUNT_CREDENTIALS`


Google Play service account credentials with JSON key type to access Google Play API. If not given, the value will be checked from the environment variable `GOOGLE_PLAY_SERVICE_ACCOUNT_CREDENTIALS`. Alternatively to entering CREDENTIALS in plaintext, it may also be specified using the `@env:` prefix followed by an environment variable name, or the `@file:` prefix followed by a path to the file containing the value. Example: `@env:<variable>` uses the value in the environment variable named `<variable>`, and `@file:<file_path>` uses the value from the file at `<file_path>`.
##### `--json, -j`


Whether to show the request response in JSON format
### Common options

##### `-h, --help`


show this help message and exit
##### `--log-stream=stderr | stdout`


Log output stream. Default `stderr`
##### `--no-color`


Do not use ANSI colors to format terminal output
##### `--version`


Show tool version and exit
##### `-s, --silent`


Disable log output for commands
##### `-v, --verbose`


Enable verbose logging for commands
