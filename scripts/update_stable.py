"""Refresh desktop pins from Microsoft's release metadata, PyPI and NuGet."""
import json
import os
import re
import time
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "template"
FEED = "https://builds.dotnet.microsoft.com/dotnet/release-metadata"
PACKAGES = {
    "Microsoft.WindowsAppSDK": "Directory.Packages.props.jinja",
    "Microsoft.Windows.SDK.BuildTools": "Directory.Packages.props.jinja",
    "Microsoft.Windows.SDK.NET.Ref": "src/Desktop/Desktop.csproj.jinja",
    "MSTest.Sdk": "tests/Core.Tests/Core.Tests.csproj",
}


def fetch(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                return json.load(response)
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def numeric(version):
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}", version):
        raise ValueError(f"Expected stable numeric version, got {version!r}")
    return tuple(map(int, version.split(".")))


def latest_package(name):
    url = f"https://api.nuget.org/v3-flatcontainer/{name.lower()}/index.json"
    versions = fetch(url)["versions"]
    return max((v for v in versions if "-" not in v and "+" not in v), key=numeric)


def latest_dotnet():
    channel = "10.0"
    data = fetch(f"{FEED}/{channel}/releases.json")
    sdk = data["latest-sdk"]
    runtime = data["latest-runtime"]
    release = next(r for r in data["releases"] if r.get("runtime", {}).get("version") == runtime)
    if release["windowsdesktop"]["version"] != runtime:
        raise ValueError("Desktop and base runtime releases differ. Review their shared pin.")
    if not all(numeric(v)[:2] == numeric(channel) for v in (sdk, runtime)):
        raise ValueError("Inconsistent .NET release channel")
    return sdk, runtime


def main():
    files = {ROOT / "copier.yml", ROOT / "README.md", T / "README.md.jinja", T / "global.json",
             T / "Directory.Build.props", T / "scripts/desktop.ps1.jinja",
             *(T / path for path in PACKAGES.values())}
    source = {p: p.read_text(encoding="utf-8") for p in files}

    def pin(path, pattern):
        value, = re.findall(pattern, source[T / path])
        numeric(value)
        return value

    old_sdk = json.loads(source[T / "global.json"])["sdk"]["version"]
    old_runtime = pin("Directory.Build.props", r"<PinnedDotNetRuntimeVersion>([^<]+)")
    old = {}
    for name, path in PACKAGES.items():
        if name == "MSTest.Sdk":
            pattern = r'MSTest\.Sdk/([^"]+)'
        elif name.endswith(".Ref"):
            pattern = r"<WindowsSdkPackageVersion>([^<]+)"
        else:
            pattern = re.escape(name) + r'" Version="\[([^\]]+)\]'
        old[name] = pin(path, pattern)

    old_copier, = re.findall(r'^_min_copier_version: "([^"]+)"', source[ROOT / "copier.yml"], re.M)
    releases = fetch("https://pypi.org/pypi/copier/json")["releases"]
    copier = max((v for v, files in releases.items()
                  if re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", v)
                  and any(not f["yanked"] for f in files)), key=numeric)
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"copier={copier}", file=output)
    sdk, runtime = latest_dotnet()
    if numeric(old_sdk)[:2] != (10, 0) or numeric(old_runtime)[:2] != (10, 0):
        raise ValueError("Only .NET 10 templates are supported")
    new = {name: latest_package(name) for name in PACKAGES}
    rows = [("Copier", old_copier, copier), (".NET SDK", old_sdk, sdk), (".NET + Desktop runtimes", old_runtime, runtime)]
    rows.extend((name, old[name], new[name]) for name in PACKAGES)
    changes = {}
    summary = ["| Component | Current | Stable |", "|---|---|---|"]
    for label, current, latest in rows:
        if numeric(latest) < numeric(current):
            raise ValueError(f"Refusing downgrade of {label} from {current} to {latest}")
        summary.append(f"| {label} | {current} | {latest} |")
        if current != latest:
            if label == "MSTest.Sdk":
                changes[f"MSTest.Sdk/{current}"] = f"MSTest.Sdk/{latest}"
            else:
                changes[current] = latest

    def api_version(packages):
        return packages["Microsoft.Windows.SDK.NET.Ref"].rsplit(".", 1)[0] + ".0"

    changes[api_version(old)] = api_version(new)
    app = "Microsoft.WindowsAppSDK"
    prefix = "Microsoft.WindowsAppRuntime."
    changes[prefix + old[app].split(".")[0]] = prefix + new[app].split(".")[0]
    # One pass prevents replacements from matching text inserted earlier.
    pattern = re.compile("|".join(map(re.escape, sorted(changes, key=len, reverse=True))))
    for path, text in source.items():
        updated = pattern.sub(lambda match: changes[match[0]], text)
        if updated != text:
            path.write_text(updated, encoding="utf-8")
    report = "\n".join(summary) + "\n"
    print(report)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as output:
            output.write(report)
    if os.getenv("RUNNER_TEMP"):
        (Path(os.environ["RUNNER_TEMP"]) / "stable-report.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
