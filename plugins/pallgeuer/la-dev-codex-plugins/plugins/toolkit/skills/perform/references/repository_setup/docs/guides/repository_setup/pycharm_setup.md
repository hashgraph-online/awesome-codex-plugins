# PyCharm setup

Use this guide to install and configure PyCharm on Ubuntu or macOS, then connect it to an existing development project. PyCharm is optional for the repository workflows in this documentation. The settings below are recommendations to select deliberately, not requirements to impose on a project's existing conventions.

## Install the IDE

### Check prerequisites

- Check the current [PyCharm system requirements](https://www.jetbrains.com/help/pycharm/installation-guide.html#requirements) and [Toolbox requirements](https://www.jetbrains.com/help/toolbox-app/installation.html) for the actual OS release, desktop and CPU architecture. This repository's support for older Ubuntu/macOS releases does not imply that current JetBrains products support them.
- Use a current stable PyCharm release. The configuration paths below follow the 2026.3 interface; older versions can have different names or lack features such as native Pydantic support.
- Use the IDE's bundled JetBrains Runtime. Do not install an external Java runtime or copy old AppImage/FUSE workarounds without a current vendor requirement.
- Install the project's Git, Python environment manager and build tools separately. Installing the IDE or a language plugin does not install every executable a project needs. For Python projects, see [Python project setup](project_setup_python.md).
- Unified PyCharm includes free core functionality and a Pro trial. Continuing with paid features requires an appropriate license; ordinary core use does not require purchasing Pro. Account activation and AI-provider sign-in are separate choices.

### Install through JetBrains Toolbox

[Toolbox](https://www.jetbrains.com/toolbox-app/) is the recommended installation and update manager. Reuse an existing managed installation rather than adding a second Snap, standalone archive or application bundle.

**Ubuntu:**

1. Download the official stable Linux Toolbox archive for the machine's architecture and its published SHA256 checksum. Compare the archive's `sha256sum` output with the vendor value before extraction.
2. Check the current native-library prerequisites in the Toolbox installation guide; install only missing packages. Do not reuse a historical dependency list without checking it.
3. Extract the archive into a deliberately chosen user-owned application directory and run the supplied `bin/jetbrains-toolbox` executable. Keep its extracted files together; follow the current archive layout if it changes.
4. Complete native first-run setup, then select stable **PyCharm -> Install** in Toolbox. Retain the Toolbox-generated application entry and managed IDE location.

**macOS:**

1. Download the official Toolbox disk image matching Apple Silicon or Intel.
2. Mount it, drag JetBrains Toolbox to Applications, then launch it normally and complete first-run setup.
3. Select stable **PyCharm -> Install** in Toolbox. Use its managed application entry rather than maintaining a second manually installed copy.

For both platforms:

- Prefer the stable channel. For deliberate upgrades, disable automatic Toolbox and IDE upgrades while retaining update notifications. Disable Toolbox's run-at-login option unless wanted. Plugin updates have their own policy in PyCharm; review it separately.
- Use the generated launcher and bundled runtime. Set a desktop launch shortcut only after checking conflicts; do not copy another machine's launcher ID, binary path or shortcut.
- Keep document/file associations as a separate preference. Installing PyCharm need not make it the default handler for all source or text files.
- Verify a normal launch before proceeding. Use native dialogs for terms, licenses and sign-in; keep credentials in their native stores.

## Recommended IDE settings

Open **Settings** (`Ctrl+Alt+S` on Linux, `Cmd+,` on macOS). Apply the project-scoped settings to existing projects as needed, and use **File -> New Projects Setup -> Settings for New Projects** for future projects. New-project defaults do not retroactively change every existing project.

### Git and commits

| Settings page             | Setting                                | Recommended value |
|---------------------------|----------------------------------------|-------------------|
| Version Control -> Commit | Clear initial commit message           | Enabled           |
| Version Control -> Git    | Enable staging area                    | Enabled           |
| Version Control -> Git    | Warn when committing files larger than | Enabled, 10 MB    |
| Version Control -> Git    | Combine stashes and shelves in one tab | Enabled           |

- The staging area makes the Commit tool window show the actual Git index as **Staged** and **Unstaged**, including changes staged outside the IDE. Selecting files in the changelist interface is a different workflow. See [Git staging in PyCharm](https://www.jetbrains.com/help/pycharm/commit-and-push-changes.html#use-git-staging-area-to-commit-changes).
- Review existing changelist organization before switching modes. Preserve working files, index contents and useful changelist metadata; do not use staging-mode setup to reorganize real changes.
- Staging and combined stash/shelf presentation are IDE-wide preferences. Clearing the initial message and the large-file warning are project preferences; set them in relevant existing projects and new-project defaults.
- Keep the non-modal Commit tool window for staging. Retain the normal commit warnings and checks unless a project establishes a specific alternative.
- The warning is an IDE check, not a GitHub file-size limit or a replacement for `.gitignore`, Git LFS policy, or secret detection. PyCharm's current MB threshold uses 1024 squared bytes per displayed MB.

### Editor and indentation

- Enable line numbers and indentation guides. Choose a readable native UI theme and matching editor scheme; a native dark theme is a useful starting point.
- Retain native automatic saving and Local History. Enable formatting-on-save only when a project's formatter and workflow call for it.
- Under **Editor -> Code Style**, configure the IDE-level Default scheme as follows. Also check the scheme used by new projects.

| Language         | Indentation                     | Tab display width |
|------------------|---------------------------------|-------------------|
| Python           | Literal tabs, one tab per level | 4                 |
| TOML             | Literal tabs, one tab per level | 4                 |
| Shell Script     | Literal tabs, one tab per level | 4                 |
| Markdown         | 2 spaces                        | 2                 |
| YAML             | 2 spaces                        | 2                 |
| JSON             | 2 spaces                        | 2                 |
| Other File Types | Literal tabs, one tab per level | 4                 |

- Enable **Use tab character** for Python, TOML, Shell Script and Other File Types. For them, set both **Indent** and **Tab size** to 4. Other File Types supplies the fallback for plain text and unrecognized file types; it does not replace explicit settings for named languages. Retain unrelated wrapping, continuation-indent and other named-language settings.
- These are personal fallback defaults. Python's conventional PEP 8 style uses spaces, and many repositories enforce spaces. Respect `.editorconfig`, project code-style schemes and formatter configuration rather than converting an existing codebase to these defaults. The [language-agnostic setup](project_setup_agnostic.md#establish-editor-and-source-file-hygiene) includes an explicit space-based `.editorconfig` example, which takes precedence where adopted.
- Automatic indentation detection can follow the existing file instead of the configured fallback. Test with a new file without repository overrides as well as a file with an explicit project rule. Changing a default does not reindent existing content.
- Makefile recipe lines require literal tabs independently of shell-file preferences. Do not replace recipe tabs with spaces.

### Recommended plugins

Install compatible stable releases from **Settings -> Plugins -> Marketplace**, checking the plugin identity and publisher. Restart when prompted.

| Plugin                                                                           | Publisher     | Plugin ID                               | Purpose                                                    |
|----------------------------------------------------------------------------------|---------------|-----------------------------------------|------------------------------------------------------------|
| [Makefile Language](https://plugins.jetbrains.com/plugin/9333-makefile-language) | JetBrains     | `name.kropp.intellij.makefile`          | Makefile editing, target navigation and run configurations |
| [.ignore](https://plugins.jetbrains.com/plugin/7495--ignore)                     | JetBrains     | `mobi.hsz.idea.gitignore`               | Ignore-file editing, templates and rule inspections        |
| [CSV Editor](https://plugins.jetbrains.com/plugin/10037-csv-editor)              | Martin Sommer | `net.seesharpsoft.intellij.plugins.csv` | CSV/TSV/PSV text and table editing                         |

For repeatable installation, quit the IDE and use its [supported plugin-install command](https://www.jetbrains.com/help/pycharm/managing-plugins.html#install_plugin_cmd) with those IDs. On Linux, run `bin/pycharm.sh installPlugins <PluginID>...` from the actual managed installation, or use Toolbox's generated shell launcher. On macOS, use `open -na "PyCharm.app" --args installPlugins <PluginID>...`, substituting the actual managed application if its name/location differs. Let the installer select compatible versions and dependencies; do not copy another release's plugin directory.

After installation, check each selected plugin's **Additional Info -> Updates from** source. If PyCharm cannot identify where the plugins came from, choose **JetBrains Marketplace** for these official Marketplace installations. A successful command-line install does not by itself establish the saved update source. Preserve existing sources for unrelated plugins.

Preserve the selected UI theme and editor color scheme before command-line setup and verify them on normal reopen. Headless IDE commands can lack GUI-provided color schemes and persist a fallback when they use the ordinary profile.

Current PyCharm provides [native Pydantic support](https://www.jetbrains.com/help/pycharm/pydantic-support.html). Use that support rather than adding an overlapping Pydantic plugin by default.

## Configure a project

- Open the actual repository root as the project. Choose a project-parent directory deliberately; keep project sources and reproducible environment definitions backed up independently of IDE caches and Local History.
- Select the project's existing interpreter, not an unrelated environment inherited from another project:
  - For uv or venv, select the environment's actual Python executable, such as `.venv/bin/python` or `.venv-dev/bin/python` on these platforms.
  - For conda, select the intended environment's Python and the installed conda executable. A shell initialization hook alone does not select a graphical IDE interpreter.
  - Expand shell variables to literal absolute paths in UI fields unless the field explicitly supports the relevant IDE macro.
- On first opening a project, review **Settings -> Project Structure**: mark actual Python import roots (often `src`) as **Sources Roots** and dedicated test trees as **Test Sources Roots**. Keep mixed script/test folders and ordinary documentation/configuration folders ordinary. Use resource or web-template markings only for those application roles; a directory of Markdown document templates is not a web-template root.
- Check automatic handling before adding exclusions. PyCharm 2026.3's built-in ignored-name list already includes `__pycache__`, `.pytest_cache`, `.ruff_cache`, `.mypy_cache`, compiled Python files and `.git`; confirm the installed version's **Editor -> File Types -> Ignored Files and Folders** list. Interpreter setup may also exclude its environment automatically. Add project exclusions for remaining generated output such as `build`, `dist`, `*.egg-info`, custom caches or evidence trees; do not duplicate rules already handled globally.
- Configure project-content exclusions for local `.venv*` directories where needed while keeping the selected interpreter's separate library indexing available. Prefer a stable parent exclusion for a wholly generated tree when excluding its future children is also intended.
- Keep `.run` available so shared run configurations are discovered. Review ignore-file suggestions individually: a Git ignore rule controls versioning, while an analysis exclusion controls IDE visibility/indexing. Ignored libraries or resources may still need analysis. Do not automatically exclude everything matching every ignore file.
- A banner that some ignored directories are not excluded from analysis is an indexing suggestion, not an installation error. Review the actual ignored paths before accepting it; generated output and caches are good candidates, while ignored dependencies, resources or maintained files can still be useful.
- Keep private machine-specific project metadata out of version control according to the repository's policy. Share only deliberately portable settings and run configurations.

### Makefile run configurations

With Makefile Language installed, use the Make tool window, gutter actions, or **Run -> Edit Configurations -> Add -> Makefile Target**:

| Field             | Value                                                          |
|-------------------|----------------------------------------------------------------|
| Name              | The target or a short descriptive action                       |
| Makefile          | `$PROJECT_DIR$/Makefile`                                       |
| Targets           | Existing target names, with required target-specific arguments |
| Arguments         | `--no-print-directory`                                         |
| Working directory | `$PROJECT_DIR$`                                                |

Use **Store as project file** in `.run` for configurations that are portable and intended for sharing. Keep absolute user paths, secrets and local interpreter details out of shared configurations. Add only targets the repository actually provides; common examples include `help`, `code-check`, `code-fix`, `test`, `docs-serve` and `build`.

## Optional additions

[AWK Support](https://plugins.jetbrains.com/plugin/17037-awk-support) and [Git Codeowners](https://plugins.jetbrains.com/plugin/26491-git-codeowners) are also available if dedicated AWK or `CODEOWNERS` editing is useful.

[JetBrains Air](https://www.jetbrains.com/help/air/air-in-ides-overview.html) is an optional agent workspace integrated into recent IDEs. Retain an existing working installation; use its current provider/account controls when choosing an agent. [AI Assistant](https://www.jetbrains.com/help/ai-assistant/about-ai-assistant.html) is an optional addition for AI chat, completion and IDE actions. Neither is required to use external AI tools or this guide's Git/editor setup. Installation, provider activation, subscription and API billing are separate choices; confirm the current supported authentication method before activating anything.

## Verify and maintain

- Open an isolated sample repository with one file containing both staged and unstaged content. Compare **Commit -> Staged/Unstaged** with `git diff --cached` and `git diff`, then exercise stage/unstage on the sample. Preserve the index and working contents of real repositories.
- Verify all four Git/commit preferences in both an existing project and new-project defaults where applicable.
- Check the language and Other File Types indentation settings on new files without overrides; separately verify that an explicit repository style still wins. Avoid reformatting real source files just to test preferences.
- Run headless formatting/inspection checks in an explicitly isolated configuration/system/log location, with only the required settings and no copied account stores. Use a temporary properties file with `idea.config.path`, `idea.system.path` and `idea.log.path`, selected through the launcher's `PYCHARM_PROPERTIES` support; supply the chosen code-style file explicitly to the formatter. Verify the isolated paths before starting. Do not run these verification commands against the ordinary profile merely because the GUI is closed. Borrow installed plugin binaries in place only for read-only checks, not plugin installation or updates.
- Check Makefile highlighting and a harmless runnable target, ignore-file inspections, and a small CSV/TSV in text and table views.
- Run a small program with the selected project interpreter. Modify an open sample file externally and check that PyCharm refreshes it.
- Close normally, reopen, and check that settings/plugins persist. If startup reports an incompatible plugin, use the native plugin manager to disable or replace that specific plugin rather than deleting the profile.
- Keep Toolbox, IDE and plugin update policies distinct. After an upgrade, check compatible plugin loading, the selected interpreter and launcher behavior.
- On Linux, inspect inotify limits only when file watching produces an actual warning or fails with a representative workload. Do not increase limits merely because an old recipe did so.
- Keep credentials in native stores and back up real source/environment definitions. Remove temporary projects or recovery snapshots only after acceptance and the applicable cleanup approval.
