# copier-dotnet-desktop

Generate a .NET 10 Windows desktop application with native WinUI 3 or WPF, a UI-independent core, and MSTest. The generated project builds in place. A failed attempt never selects another output directory.

## Generate

Install Copier 9.19.1 or newer. From PowerShell, select one of these commands.

```powershell
copier copy --defaults -d project_name=Orbit -d framework=winui gh:RuchirChawdhry/copier-dotnet-desktop Orbit
copier copy --defaults -d project_name=Beacon -d framework=wpf gh:RuchirChawdhry/copier-dotnet-desktop Beacon
```

Use a PascalCase identifier. No Copier tasks or unsafe template execution are required. Commit .copier-answers.yml for future updates.

## Template structure

Both WinUI 3 and WPF use the same [template directory](template/). Copier renders the `.jinja` files for your chosen framework, strips the suffix, and writes your answers to `.copier-answers.yml`.

```text
template/
├── .codex/
│   ├── hooks/
│   │   └── session.ps1
│   └── hooks.json
├── docs/
│   ├── adr/
│   │   └── .gitkeep
│   └── checkpoints/
│       └── .gitkeep
├── scripts/
│   ├── desktop.ps1.jinja
│   └── smoke.ps1
├── src/
│   ├── Core/
│   │   ├── Core.csproj
│   │   └── Greeting.cs.jinja
│   └── Desktop/
│       ├── App.xaml.cs.jinja
│       ├── App.xaml.jinja
│       ├── Desktop.csproj.jinja
│       ├── MainWindow.xaml.cs.jinja
│       └── MainWindow.xaml.jinja
├── tests/
│   └── Core.Tests/
│       ├── Core.Tests.csproj
│       └── GreetingTests.cs.jinja
├── .gitignore
├── {{ _copier_conf.answers_file }}.jinja
├── AGENTS.md
├── Desktop.slnx
├── Directory.Build.props
├── Directory.Build.targets
├── Directory.Packages.props.jinja
├── global.json
├── README.md.jinja
├── RESOURCES.md
└── Taskfile.yml
```

## Windows development

Use Windows 11 x64, Git, PowerShell 7, Go Task and WinApp CLI. Install .NET SDK **10.0.405** x64 plus .NET Runtime and Windows Desktop Runtime **10.0.16** x64. SDK and runtime roll-forward are disabled. Run `task restore` to resolve Windows SDK BuildTools **10.0.28000.3231**. The desktop project targets `net10.0-windows10.0.28000.0` with Windows SDK .NET references `10.0.28000.87`. WinUI projects pin Microsoft.WindowsAppSDK **2.7.2** and require its [x64 Windows App Runtime](https://learn.microsoft.com/windows/apps/windows-app-sdk/downloads). Start in the generated directory.

```powershell
git init
task doctor
task restore
task build
task test
task smoke
task run
```

Commit all three NuGet lockfiles after the first restore. Use one Windows runner per checkout. The runner acquires an exclusive file handle, checks known output slots and refuses concurrent operations. Close the running app before compiling again. Run tests against the last successful Debug build only after verifying the source is current.

| Command | Effect |
|---|---|
| doctor | Check local prerequisites without compiling |
| restore | Resolve packages once, then use locked restore |
| build | Incremental Debug build without restore |
| test | Run MSTest with Microsoft.Testing.Platform without building |
| smoke | Launch the compiled app, invoke a button through Windows UI Automation, check the greeting and close that process |
| run | Start the Debug executable |
| audit | Validate output slots and report file sizes in bytes |
| release | Build Release once and publish locally without rebuilding |

## Output policy

The [SDK artifacts layout](https://learn.microsoft.com/dotnet/core/sdk/artifacts-output) puts binaries and intermediates in .artifacts/{bin,obj}/PROJECT/CONFIGURATION. Desktop uses the win-x64 suffix. Release publication uses .artifacts/publish. Test results use .artifacts/results. The shared NuGet cache stays in its standard location.

Task targets accept no forwarded compiler arguments. Directory.Build.targets checks the runner marker and output paths before ordinary compilation. This also affects direct IDE builds. Editors can still use design-time evaluation. A user with shell or repository write access can bypass these conventions. For strict isolation, restrict the agent to source edits and delegate execution to a separate runner. The audit checks project and configuration folders, not arbitrary files inside them.

## Codex

Initialize Git at the generated root. Review .codex/hooks.json and the PowerShell script with [Codex /hooks](https://developers.openai.com/codex/hooks/). Trust the project and hook. SessionStart returns AGENTS.md as context on startup, resume, clear, fork and immediately after compaction. The hook does no compilation or cleanup. Store checkpoints in docs/checkpoints and decisions in docs/adr.

## Weekly updates

Every Monday at 03:47 UTC (09:17 IST), GitHub Actions checks the latest stable Copier release on PyPI, .NET **10.0** SDK and matching .NET and Windows Desktop runtimes, Windows App SDK, Windows SDK BuildTools, Windows SDK .NET references and MSTest.Sdk. It excludes prereleases, refuses downgrades, renders both variants when pins change and maintains one review PR on `automation/stable-desktop`. Merging is manual. Generated repositories do not inherit this workflow.

Use Actions → Weekly stable versions → Run workflow on main for an on-demand check. Enable **Allow GitHub Actions to create and approve pull requests** under Settings → Actions → General. The job only requests repository contents and pull request write access. Rendering on Linux does not validate Windows compilation.
