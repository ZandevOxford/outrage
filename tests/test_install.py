"""Tests for installing the hook into a project's settings.

Two risks, and almost everything below guards one of them. The first is damage
to a file outrage does not own: the settings hold the user's model, permissions
and their own hooks, and losing any of those to an installer is far worse than
the installer refusing to run. The second is the marker failing to identify our
own entry, which does not look like a failure at all - it looks like a hook
that quietly becomes two, then three.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import tomllib
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from conftest import raises_rendered
from outrage import config as config_module
from outrage import install as install_module
from outrage.config import ConfigError
from outrage.eventlog import DEFAULT as LOG_BESIDE_STORE
from outrage.install import (
    CLAUDE_DIR,
    CLAUDE_HOOK,
    CODEX_DIR,
    CODEX_HOOK,
    COPILOT_HOOK,
    CURSOR_DIR,
    CURSOR_HOOK,
    GITHUB_DIR,
    HOOK_TARGETS,
    MARKER,
    SESSIONSTART_MARKER,
    FileChange,
    InstallError,
    asset_sources,
    codex_asset_sources,
    copilot_asset_sources,
    init,
    install,
    is_ours,
    plan,
    plan_assets,
    plan_codex_assets,
    plan_copilot_assets,
    sessionstart_command,
    sessionstart_payload,
    settings_path,
    template_entry,
)

# Almost everything here is about the Claude Code hook, which was the only one
# until Copilot CLI arrived. Named locally so those tests read as they did.
HOOK_EVENT = CLAUDE_HOOK.event
TEMPLATE = CLAUDE_HOOK.fragment


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def entries(path: Path) -> list:
    return read_json(path)["hooks"][HOOK_EVENT]


def marked(text: str, version: int = 1) -> dict:
    """An entry carrying our marker, as an older release would have written it."""
    return {"hooks": [{"type": "command", "command": f"echo {text!r}  # {MARKER}:v{version}"}]}


FOREIGN = {"hooks": [{"type": "command", "command": "echo 'the user own hook'"}]}


def marked_by_a_former_name(text: str, name: str, version: int = 2) -> dict:
    """An entry as a release under a *different* product name would have written it.

    ``rage`` is the one that actually shipped: 0.1.1 wrote it, and the rename is
    what made recognising it a problem. Any other name is another product's.
    """
    comment = f"{name}-managed:session-start:v{version}"
    return {"hooks": [{"type": "command", "command": f"echo {text!r}  # {comment}"}]}


# -- the packaged template -----------------------------------------------


def test_template_ships_and_carries_the_marker():
    assert TEMPLATE.is_file(), "the template must travel with the package"
    entry = template_entry()
    assert is_ours(entry)


def test_template_is_a_fragment_holding_one_entry():
    loaded = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    assert list(loaded) == ["hooks"], "the template must claim only the key it owns"
    assert len(loaded["hooks"][HOOK_EVENT]) == 1


@pytest.mark.parametrize("shell", ["sh", "bash", "zsh"])
def test_the_installed_command_emits_valid_json_and_hides_the_marker(shell):
    """The whole premise: the CLI builds JSON and its marker never reaches it.

    Run for real rather than reasoned about, because the failure mode is a hook
    that exits 0 while emitting something unparseable - which looks exactly
    like a hook that was never configured.
    """
    binary = shutil.which(shell)
    if binary is None:
        pytest.skip(f"{shell} is not installed")
    command = template_entry()["hooks"][0]["command"]
    result = subprocess.run([binary, "-c", command], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["hookSpecificOutput"]["hookEventName"] == HOOK_EVENT
    assert MARKER not in result.stdout


def test_the_shared_hook_command_names_the_running_python_environment():
    expected = [
        str(Path(sys.executable).absolute()),
        "-m",
        "outrage",
        "sessionstart",
        SESSIONSTART_MARKER,
    ]
    command = sessionstart_command()

    if os.name == "nt":
        assert command == subprocess.list2cmdline(expected)
    else:
        assert shlex.split(command) == expected


@pytest.mark.skipif(os.name == "nt", reason="a venv there copies the interpreter")
def test_the_hook_names_a_venv_interpreter_not_the_one_it_links_to(tmp_path):
    """A venv's `bin/python` is a symlink to the base interpreter.

    The base interpreter does not have outrage installed, so a hook naming it
    fails every session with `No module named outrage`. Resolving the link
    is what did that, and only the installed-wheel test caught it: a venv
    built from an interpreter that *does* have outrage installed passes either
    way.
    """
    (tmp_path / "venv" / "bin").mkdir(parents=True)
    linked = tmp_path / "venv" / "bin" / "python"
    linked.symlink_to(sys.executable)

    command = sessionstart_command(linked)

    assert shlex.split(command)[0] == str(linked)


@pytest.mark.parametrize(
    ("target", "flag"), [(COPILOT_HOOK, "--copilot"), (CURSOR_HOOK, "--cursor")]
)
def test_a_flat_harness_command_selects_its_own_payload(target, flag):
    """The flag is how the hook asks for the key its harness reads back."""
    expected = [
        str(Path(sys.executable).absolute()),
        "-m",
        "outrage",
        "sessionstart",
        flag,
        SESSIONSTART_MARKER,
    ]
    command = sessionstart_command(target=target)

    assert target.payload_flag == flag
    if os.name == "nt":
        assert command == subprocess.list2cmdline(expected)
    else:
        assert shlex.split(command) == expected


def test_the_replaced_copilot_argument_is_gone_from_both_entry_points():
    """0.15.0 replaced `copilot=<bool>` with `target=<HookTarget>`.

    A fourth harness made the boolean untenable: it had come to mean "the flat
    payload shape", which is two harnesses reading two different keys. The
    absence is asserted rather than assumed because the changelog calls the
    change breaking for library callers, and 0.9.0 is the release that claimed
    a removal the replacing import quietly undid; `reference/distribution`
    carries that rule. Neither signature takes `**kwargs`, so a caller passing
    the old argument is told so.
    """
    for entry_point in (sessionstart_command, sessionstart_payload):
        with pytest.raises(TypeError):
            entry_point(copilot=True)


def test_claude_uses_powershell_and_forward_slashes_on_windows(monkeypatch):
    monkeypatch.setattr(install_module.sys, "platform", "win32")
    monkeypatch.setattr(install_module.sys, "executable", r"C:\Users\John\env\python.exe")

    handler = template_entry()["hooks"][0]

    assert handler["shell"] == "powershell"
    assert handler["command"].startswith("& '")
    assert "C:/Users/John/env/python.exe" in handler["command"]
    assert "\\" not in handler["command"]


def test_copilot_keeps_only_powershell_on_windows(monkeypatch):
    monkeypatch.setattr(install_module.sys, "platform", "win32")
    monkeypatch.setattr(install_module.sys, "executable", r"C:\env\python.exe")

    entry = template_entry(COPILOT_HOOK)

    assert "bash" not in entry
    assert entry["powershell"].startswith("& '")
    assert "C:/env/python.exe" in entry["powershell"]
    assert "\\" not in entry["powershell"]
    assert shlex.split(entry["powershell"])[-1] == SESSIONSTART_MARKER


def test_the_sessionstart_payload_is_read_from_the_shipped_document():
    payload = sessionstart_payload()
    prompt = Path(install_module.__file__).parent / "documents" / "hooks" / "sessionstart.md"

    assert payload["hookSpecificOutput"]["additionalContext"] == (
        prompt.read_text(encoding="utf-8").removesuffix("\n")
    )
    context = prompt.read_text(encoding="utf-8").removesuffix("\n")
    assert sessionstart_payload(target=COPILOT_HOOK) == {"additionalContext": context}
    # One character of difference from Copilot's, and nothing reports it wrong:
    # the session just starts without the context.
    assert sessionstart_payload(target=CURSOR_HOOK) == {"additional_context": context}


def test_the_sessionstart_prompt_is_read_at_command_time(tmp_path, monkeypatch):
    prompt = tmp_path / "sessionstart.md"
    monkeypatch.setattr(install_module, "_SESSIONSTART_PROMPT", prompt)

    prompt.write_text("first", encoding="utf-8")
    assert sessionstart_payload()["hookSpecificOutput"]["additionalContext"] == "first"

    prompt.write_text("changed after init", encoding="utf-8")
    assert sessionstart_payload()["hookSpecificOutput"]["additionalContext"] == (
        "changed after init"
    )


def test_a_crlf_prompt_file_hands_a_session_no_carriage_returns(tmp_path, monkeypatch):
    """Rule (c) of `plans/line-endings`, at the one place the audit doubted it.

    `plans/line-endings/coping` read ``removesuffix("\\n")`` here and expected a
    trailing carriage return to survive it. It does not: this read *is* a
    format conversion in the sense of rule (b) -- a shipped file becoming a
    prompt string -- and universal newlines is what performs it. Written down
    as a test rather than left as a conclusion, because what a session is
    handed is not a thing to be wrong about, and `.gitattributes` means the
    shipped file is LF in this repository and cannot fail this by accident.
    """
    prompt = tmp_path / "sessionstart.md"
    monkeypatch.setattr(install_module, "_SESSIONSTART_PROMPT", prompt)
    prompt.write_bytes(b"instructions\r\nsecond line\r\n")

    assert sessionstart_payload() == {
        "hookSpecificOutput": {
            "hookEventName": install_module.CLAUDE_HOOK.event,
            "additionalContext": "instructions\nsecond line",
        }
    }


# -- recognising our own entry -------------------------------------------


@pytest.mark.parametrize("version", [1, 2, 17])
def test_is_ours_matches_across_versions(version):
    """The version is informational; a matcher including it grows duplicates."""
    assert is_ours(marked("x", version=version))


@pytest.mark.parametrize(
    "entry",
    [
        FOREIGN,
        {},
        {"hooks": "not a list"},
        {"hooks": [{"type": "command"}]},
        "not an object",
        None,
    ],
)
def test_is_ours_rejects_everything_else(entry):
    assert not is_ours(entry)


# -- installing ----------------------------------------------------------


def test_creates_the_file_in_an_empty_project(tmp_path):
    change = install(tmp_path)
    assert change.action == "created"
    assert entries(settings_path(tmp_path)) == [template_entry()]


def test_a_second_run_changes_nothing(tmp_path):
    install(tmp_path)
    before = settings_path(tmp_path).read_text()
    change = install(tmp_path)
    assert change.action == "unchanged"
    assert settings_path(tmp_path).read_text() == before


def test_replaces_our_older_entry_in_place(tmp_path):
    path = settings_path(tmp_path)
    write_json(path, {"hooks": {HOOK_EVENT: [FOREIGN, marked("old text")]}})

    change = install(tmp_path)

    assert change.action == "updated"
    assert change.previous == marked("old text")
    # Position matters: somebody may have ordered these deliberately.
    assert entries(path) == [FOREIGN, template_entry()]


def test_replaces_an_entry_written_under_a_former_product_name(tmp_path):
    # The rename to `outrage` moved the marker, so an upgrade stopped
    # recognising what the previous release wrote and appended a second hook.
    path = settings_path(tmp_path)
    previous = marked_by_a_former_name("old text", "rage")
    write_json(path, {"hooks": {HOOK_EVENT: [FOREIGN, previous]}})

    change = install(tmp_path)

    assert change.action == "updated", "a renamed marker must not append a second hook"
    assert change.previous == previous
    assert entries(path) == [FOREIGN, template_entry()]


@pytest.mark.parametrize("name", ["divinatory", "storage", "x-outrage"])
def test_leaves_another_products_marked_entry_alone(tmp_path, name):
    # Another tool using the same marker scheme, or one whose name merely ends
    # in ours, shares the settings file without its hook being claimed.
    path = settings_path(tmp_path)
    theirs = marked_by_a_former_name("their text", name)
    write_json(path, {"hooks": {HOOK_EVENT: [theirs]}})

    assert not is_ours(theirs)
    change = install(tmp_path)

    assert change.action == "created"
    assert entries(path) == [theirs, template_entry()]


def test_removes_duplicates_left_by_a_run_that_could_not_identify_them(tmp_path):
    path = settings_path(tmp_path)
    write_json(path, {"hooks": {HOOK_EVENT: [marked("a"), FOREIGN, marked("b"), marked("c")]}})

    change = install(tmp_path)

    assert change.duplicates == 2
    assert entries(path) == [template_entry(), FOREIGN]
    assert "removed 2 duplicate entries" in change.describe()


def test_leaves_the_rest_of_the_settings_alone(tmp_path):
    path = settings_path(tmp_path)
    original = {
        "model": "opus",
        "permissions": {"allow": ["Bash(git *)"]},
        "hooks": {
            HOOK_EVENT: [FOREIGN],
            "PostToolUse": [{"hooks": [{"type": "command", "command": "echo untouched"}]}],
        },
    }
    write_json(path, original)

    install(tmp_path)
    after = read_json(path)

    assert after["model"] == original["model"]
    assert after["permissions"] == original["permissions"]
    assert after["hooks"]["PostToolUse"] == original["hooks"]["PostToolUse"]
    assert after["hooks"][HOOK_EVENT] == [FOREIGN, template_entry()]


# -- refusing rather than damaging ---------------------------------------


def test_refuses_a_settings_file_that_does_not_parse(tmp_path):
    path = settings_path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(ConfigError):
        install(tmp_path)
    assert path.read_text(encoding="utf-8") == "{not json", "the file must be left alone"


@pytest.mark.parametrize(
    "settings",
    [
        {"hooks": "not an object"},
        {"hooks": {HOOK_EVENT: "not a list"}},
    ],
)
def test_refuses_settings_shaped_wrongly(tmp_path, settings):
    path = settings_path(tmp_path)
    write_json(path, settings)
    before = path.read_text(encoding="utf-8")

    with pytest.raises(InstallError):
        install(tmp_path)
    assert path.read_text(encoding="utf-8") == before


def test_a_broken_template_is_refused_rather_than_installed(tmp_path):
    """A template without the marker would install an entry no run can find again."""
    broken = tmp_path / "broken.json"
    write_json(broken, {"hooks": {HOOK_EVENT: [FOREIGN]}})

    with raises_rendered(InstallError, "marker"):
        template_entry(replace(CLAUDE_HOOK, template=broken))


# -- previewing ----------------------------------------------------------


def test_dry_run_writes_nothing_and_reports_the_same_action(tmp_path):
    change = install(tmp_path, dry_run=True)
    assert change.action == "created"
    assert not settings_path(tmp_path).exists()
    assert install(tmp_path).action == "created", "the real run agrees with the preview"


def test_plan_does_not_touch_the_file(tmp_path):
    path = settings_path(tmp_path)
    write_json(path, {"hooks": {HOOK_EVENT: [FOREIGN]}})
    before = path.read_text(encoding="utf-8")

    plan(path)

    assert path.read_text(encoding="utf-8") == before


# -- keeping the file as it was found ------------------------------------


def test_existing_indentation_is_kept(tmp_path):
    path = settings_path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"model": "opus"}, indent=4) + "\n", encoding="utf-8")

    install(tmp_path)

    assert '\n    "model"' in path.read_text(encoding="utf-8")


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permissions")
def test_existing_permissions_are_kept(tmp_path):
    path = settings_path(tmp_path)
    write_json(path, {"model": "opus"})
    os.chmod(path, 0o640)

    install(tmp_path)

    assert path.stat().st_mode & 0o777 == 0o640


# -- the packaged skill and agents ---------------------------------------


def actions(changes: list[FileChange]) -> set[str]:
    return {change.action for change in changes}


def installed(project: Path, relative: str) -> Path:
    return project / CLAUDE_DIR / relative


def codex_installed(project: Path, relative: str) -> Path:
    return project / CODEX_DIR / relative


def copilot_installed(project: Path, relative: str) -> Path:
    return project / GITHUB_DIR / relative


def test_the_package_ships_a_skill_and_three_agents():
    """The copy is only as good as what is packaged, so check it is there."""
    relative = {str(r) for _, r in asset_sources()}

    assert "skills/outrage/SKILL.md" in relative
    assert {r for r in relative if r.startswith("agents/")} >= {
        "agents/outrage-annotate.md",
        "agents/outrage-backfill.md",
        "agents/outrage-search.md",
    }


def test_the_package_ships_a_codex_skill_with_agent_workflows():
    relative = {str(r) for _, r in codex_asset_sources()}

    assert "skills/outrage/SKILL.md" in relative
    assert {
        "skills/outrage/references/annotate.md",
        "skills/outrage/references/backfill.md",
        "skills/outrage/references/search.md",
    } <= relative


def test_the_package_ships_three_copilot_agents():
    relative = {str(r) for _, r in copilot_asset_sources()}

    assert relative == {
        "agents/outrage-annotate.agent.md",
        "agents/outrage-backfill.agent.md",
        "agents/outrage-search.agent.md",
    }


@pytest.mark.parametrize(
    ("name", "tools"),
    [
        ("outrage-annotate", {"outrage-read_document", "outrage-store_document"}),
        (
            "outrage-backfill",
            {"outrage-keys_missing_meta", "outrage-read_document", "task"},
        ),
        (
            "outrage-search",
            {
                "outrage-get_documents",
                "outrage-read_document",
                "outrage-keys_missing_meta",
            },
        ),
    ],
)
def test_copilot_agents_use_its_profile_shape_and_shared_procedures(name, tools):
    root = Path(install_module.__file__).parent / "copilot" / "agents"
    text = (root / f"{name}.agent.md").read_text(encoding="utf-8")
    _, block, body = text.split("---", 2)
    fields = yaml.safe_load(block)

    assert fields["name"] == name
    assert set(fields["tools"]) == tools
    procedure = name.removeprefix("outrage-")
    assert f"`outrage/agents/{procedure}`" in body
    assert "stop and report the failure" in body


def test_an_empty_project_gets_every_packaged_file(tmp_path):
    done = init(tmp_path)
    changes = done.assets

    assert actions(changes) == {"created"}
    for change in changes:
        assert change.path.read_bytes() == change.source.read_bytes()
    assert actions(list(done.codex_assets)) == {"created"}
    for change in done.codex_assets:
        assert change.path.read_bytes() == change.source.read_bytes()
    assert actions(list(done.copilot_assets)) == {"created"}
    for change in done.copilot_assets:
        assert change.path.read_bytes() == change.source.read_bytes()


def test_a_second_run_copies_nothing(tmp_path):
    init(tmp_path)
    skill = installed(tmp_path, "skills/outrage/SKILL.md")
    before = skill.stat().st_mtime_ns

    assert actions(init(tmp_path).assets) == {"unchanged"}
    assert skill.stat().st_mtime_ns == before, "an unchanged file is not rewritten"
    assert actions(init(tmp_path).codex_assets) == {"unchanged"}
    assert actions(init(tmp_path).copilot_assets) == {"unchanged"}


def test_an_edited_copy_is_refused_rather_than_replaced(tmp_path):
    """The receipt makes this an edit rather than an old copy, so it is somebody's.

    The rule the whole pair follows: neither command destroys what outrage did
    not write. Before there was a receipt this file was overwritten, because
    nothing here could tell an edit from an earlier release's copy.
    """
    init(tmp_path)
    skill = installed(tmp_path, "skills/outrage/SKILL.md")
    skill.write_text("mine now", encoding="utf-8")

    done = init(tmp_path)

    assert [c.action for c in done.assets if c.path == skill] == ["edited"]
    assert [r.code for r in done.refusals] == ["asset-edited"]
    assert skill.read_text(encoding="utf-8") == "mine now", "refusing means writing nothing"


def test_force_replaces_an_edited_copy(tmp_path):
    """The override exists because the packaged file is still outrage's output."""
    init(tmp_path)
    skill = installed(tmp_path, "skills/outrage/SKILL.md")
    skill.write_text("mine now", encoding="utf-8")

    done = init(tmp_path, force=True)

    assert not done.refusals
    packaged = [c for c in done.assets if c.path == skill][0].source
    assert skill.read_bytes() == packaged.read_bytes()


def test_an_earlier_releases_copy_is_replaced_in_silence(tmp_path):
    """The case a refusal must not fire on, which is every upgrade.

    The file differs from what this build packages and matches what the receipt
    says outrage wrote, so nobody touched it: it is simply old.
    """
    init(tmp_path)
    skill = installed(tmp_path, "skills/outrage/SKILL.md")
    older = b"what the last release shipped\n"
    skill.write_bytes(older)
    record = install_module.InstallRecord.read(tmp_path / CLAUDE_DIR)
    install_module.InstallRecord(
        files={**record.files, "skills/outrage/SKILL.md": install_module._digest(older)}
    ).write(tmp_path / CLAUDE_DIR)

    done = init(tmp_path)

    assert [c.action for c in done.assets if c.path == skill] == ["updated"]
    assert not done.refusals
    assert skill.read_bytes() != older


def test_a_file_no_receipt_covers_is_adopted_rather_than_refused(tmp_path):
    """Every project predates the receipt, so the first run must not refuse.

    It does what it did before receipts existed -- overwrite -- and records
    what it wrote, so the check starts working one run later.
    """
    init(tmp_path)
    skill = installed(tmp_path, "skills/outrage/SKILL.md")
    skill.write_text("mine now", encoding="utf-8")
    install_module.InstallRecord.path_for(tmp_path / CLAUDE_DIR).unlink()

    done = init(tmp_path)

    assert [c.action for c in done.assets if c.path == skill] == ["unrecorded"]
    assert not done.refusals
    assert skill.read_bytes() == [c for c in done.assets if c.path == skill][0].source.read_bytes()
    assert install_module.InstallRecord.read(tmp_path / CLAUDE_DIR) is not None


def test_the_receipt_is_not_rewritten_when_nothing_changed(tmp_path):
    """One harness directory is committed, so a re-run must leave no diff."""
    init(tmp_path)
    receipt = install_module.InstallRecord.path_for(tmp_path / GITHUB_DIR)
    before = receipt.stat().st_mtime_ns

    init(tmp_path)

    assert receipt.stat().st_mtime_ns == before


def test_an_unreadable_receipt_makes_no_claim(tmp_path):
    """It degrades to not making the check, never to making it wrongly."""
    init(tmp_path)
    install_module.InstallRecord.path_for(tmp_path / CLAUDE_DIR).write_text("{ nope")

    assert install_module.InstallRecord.read(tmp_path / CLAUDE_DIR) is None


def test_a_symlinked_file_is_left_alone(tmp_path):
    """Reported rather than silently skipped, and never written through."""
    elsewhere = tmp_path / "source" / "outrage-search.md"
    elsewhere.parent.mkdir(parents=True)
    elsewhere.write_text("the linked agent", encoding="utf-8")
    link = installed(tmp_path, "agents/outrage-search.md")
    link.parent.mkdir(parents=True)
    link.symlink_to(elsewhere)

    changes = init(tmp_path).assets

    linked = [c for c in changes if c.path == link]
    assert [c.action for c in linked] == ["linked"]
    assert elsewhere.read_text(encoding="utf-8") == "the linked agent"


def test_a_symlinked_directory_is_left_alone(tmp_path):
    """This repository links .claude/skills/outrage at its own source tree."""
    elsewhere = tmp_path / "source" / "outrage"
    elsewhere.mkdir(parents=True)
    (elsewhere / "SKILL.md").write_text("the linked skill", encoding="utf-8")
    link = installed(tmp_path, "skills/outrage")
    link.parent.mkdir(parents=True)
    link.symlink_to(elsewhere, target_is_directory=True)

    changes = init(tmp_path).assets

    assert [c.action for c in changes if "skills" in str(c.path)] == ["linked"]
    assert (elsewhere / "SKILL.md").read_text(encoding="utf-8") == "the linked skill"


def test_a_symlinked_codex_skill_is_left_alone(tmp_path):
    elsewhere = tmp_path / "source" / "outrage"
    elsewhere.mkdir(parents=True)
    (elsewhere / "SKILL.md").write_text("the linked Codex skill", encoding="utf-8")
    link = codex_installed(tmp_path, "skills/outrage")
    link.parent.mkdir(parents=True)
    link.symlink_to(elsewhere, target_is_directory=True)

    changes = plan_codex_assets(tmp_path)

    assert {change.action for change in changes} == {"linked"}
    assert (elsewhere / "SKILL.md").read_text(encoding="utf-8") == "the linked Codex skill"


def test_planning_the_copy_writes_nothing(tmp_path):
    plan_assets(tmp_path)
    plan_codex_assets(tmp_path)
    plan_copilot_assets(tmp_path)

    assert not (tmp_path / CLAUDE_DIR).exists()
    assert not (tmp_path / CODEX_DIR).exists()
    assert not (tmp_path / GITHUB_DIR).exists()


# -- setting a whole project up ------------------------------------------


def servers(path: Path) -> dict:
    return read_json(path)["mcpServers"]


def test_init_writes_the_three_things(tmp_path):
    done = init(tmp_path)

    entry = servers(tmp_path / ".mcp.json")["outrage"]
    assert Path(entry["command"]).is_absolute()
    assert entry["args"][-1] == str(tmp_path / ".outrage"), "the store defaults beside the project"
    assert is_ours(entries(settings_path(tmp_path))[-1])
    assert installed(tmp_path, "skills/outrage/SKILL.md").is_file()
    assert codex_installed(tmp_path, "skills/outrage/SKILL.md").is_file()
    assert copilot_installed(tmp_path, "agents/outrage-search.agent.md").is_file()
    assert cursor_servers(tmp_path)["outrage"]["command"] == entry["command"]
    assert done.writes


def test_init_writes_the_server_for_codex_too_and_marks_it(tmp_path):
    """Codex reads no .mcp.json, so without this its hook names tools it lacks."""
    done = init(tmp_path, log=Path(tmp_path / "events.jsonl"))

    codex = tomllib.loads((tmp_path / ".codex" / "config.toml").read_text())
    entry = codex["mcp_servers"]["outrage"]
    assert entry == done.codex_server.entry
    assert entry["args"][0] == config_module.SERVER_MARKER
    assert entry["args"][1:] == servers(tmp_path / ".mcp.json")["outrage"]["args"]


def cursor_servers(project: Path) -> dict:
    return servers(project / ".cursor" / "mcp.json")


def test_init_writes_the_server_for_cursor_too(tmp_path):
    """Cursor reads no .mcp.json either, and its file is that file's shape."""
    done = init(tmp_path, log=Path(tmp_path / "events.jsonl"))

    entry = cursor_servers(tmp_path)["outrage"]
    assert entry == done.cursor_server.entry
    assert entry["args"] == servers(tmp_path / ".mcp.json")["outrage"]["args"]
    assert entry["command"] == servers(tmp_path / ".mcp.json")["outrage"]["command"]


def test_the_cursor_entry_declares_the_transport(tmp_path):
    """Cursor documents `type` as required, and a server it will not launch
    leaves nothing behind to diagnose. The Claude Code entry does not carry it,
    so this is the one field that is not the same entry at another path."""
    init(tmp_path)

    entry = cursor_servers(tmp_path)["outrage"]
    assert entry["type"] == config_module.CURSOR_SERVER_TYPE == "stdio"
    assert "type" not in servers(tmp_path / ".mcp.json")["outrage"]


def test_the_cursor_entry_carries_no_marker(tmp_path):
    """`mcpServers` is an object, so the name finds the entry. Only Codex's
    TOML, which cannot hold two tables of one name, needed recognising."""
    init(tmp_path)

    args = cursor_servers(tmp_path)["outrage"]["args"]
    assert not any(config_module.is_server_marker(arg) for arg in args)


def test_a_second_cursor_run_keeps_what_the_user_added(tmp_path):
    """The rule every entry follows: an option this run does not mention is
    inherited, and a server that is not ours is not touched."""
    init(tmp_path, log=Path(tmp_path / "events.jsonl"))
    path = tmp_path / ".cursor" / "mcp.json"
    config = read_json(path)
    config["mcpServers"]["something-else"] = {"command": "theirs", "args": []}
    path.write_text(json.dumps(config), encoding="utf-8")

    done = init(tmp_path)

    after = cursor_servers(tmp_path)
    assert after["something-else"] == {"command": "theirs", "args": []}
    assert "--log" in after["outrage"]["args"], "logging is inherited, not switched off"
    assert after["outrage"]["type"] == "stdio"
    assert not done.cursor_server.writes


def test_a_cursor_file_that_does_not_parse_stops_the_run(tmp_path):
    """The whole run is planned before any of it is written, so a project is
    never left with a hook and no server entry."""
    path = tmp_path / ".cursor" / "mcp.json"
    path.parent.mkdir(parents=True)
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(ConfigError):
        init(tmp_path)

    assert not (tmp_path / ".mcp.json").exists()
    assert not (tmp_path / CODEX_DIR / "config.toml").exists()


def test_cursor_gets_the_entry_and_the_hook_and_no_assets(tmp_path):
    """`.cursor/` holds exactly the two files outrage owns.

    Cursor's project instructions are `.cursor/rules` and `.cursor/commands`
    and outrage ships neither, so anything else here would be somebody's own.
    """
    init(tmp_path)

    assert sorted(p.name for p in (tmp_path / CURSOR_DIR).iterdir()) == [
        "hooks.json",
        "mcp.json",
    ]
    assert CURSOR_HOOK.relative == Path(CURSOR_DIR) / "hooks.json"


def test_init_records_the_store_directory_it_is_given(tmp_path):
    done = init(tmp_path, tmp_path / "elsewhere")

    assert done.server.entry["args"][-1] == str(tmp_path / "elsewhere")


def test_init_passes_logging_through_to_the_entry(tmp_path):
    """Without this, a re-run of init would switch off logging config turned on."""
    done = init(tmp_path, log=Path(tmp_path / "events.jsonl"), log_content="excerpt")

    assert "--log" in done.server.entry["args"]
    assert "excerpt" in done.server.entry["args"]


def test_init_writes_the_mounts_to_the_table_and_not_to_the_entry(tmp_path):
    """The table is a file in the store directory, and the entry carries --dir.

    Which is the payoff of the file existing: registering a server stops being
    "write the whole table into a client's JSON, correctly, from a command" and
    becomes "point at a directory".
    """
    from outrage import mountfile, mounts

    done = init(
        tmp_path,
        root_mount="main.sqlite",
        mounts=["lib=lib.sqlite"],
        read_only_mounts=["ref=reference.sqlite"],
    )

    assert done.server.entry["args"] == ["--dir", str(tmp_path / ".outrage")]
    written = mountfile.read(tmp_path / ".outrage" / mountfile.DEFAULT_NAME)
    assert written.root == mounts.Spec(Path("main.sqlite"))
    assert written.mounts == (("lib", mounts.Spec(Path("lib.sqlite"))),)
    assert written.read_only == (("ref", mounts.Spec(Path("reference.sqlite"))),)


def test_init_never_rewrites_a_table_that_is_already_there(tmp_path):
    """A file whose reason for existing is comments is written once.

    So a second init naming a different mount reports the lines to add rather
    than writing them under somebody's comments.
    """
    from outrage import mountfile

    init(tmp_path, mounts=["lib=lib.sqlite"])
    table = tmp_path / ".outrage" / mountfile.DEFAULT_NAME
    before = table.read_text()

    done = init(tmp_path, mounts=["other=other.sqlite"])

    assert table.read_text() == before
    assert not done.table.writes
    assert 'other = "other.sqlite"' in done.table.missing


def test_a_second_init_changes_nothing_anywhere(tmp_path):
    init(tmp_path)

    done = init(tmp_path)

    assert not done.writes
    assert done.server.action == "unchanged"
    assert done.codex_server.action == "unchanged"
    assert done.cursor_server.action == "unchanged"
    assert [h.action for h in done.hooks] == ["unchanged"] * len(HOOK_TARGETS)
    assert actions(list(done.assets)) == {"unchanged"}
    assert actions(list(done.codex_assets)) == {"unchanged"}
    assert actions(list(done.copilot_assets)) == {"unchanged"}


def test_init_dry_run_writes_nothing_and_agrees_with_the_real_run(tmp_path):
    preview = init(tmp_path, dry_run=True)

    assert not (tmp_path / ".mcp.json").exists()
    assert not (tmp_path / CLAUDE_DIR).exists()
    assert not (tmp_path / CODEX_DIR).exists()
    assert not (tmp_path / GITHUB_DIR).exists()
    assert not (tmp_path / ".cursor").exists()

    done = init(tmp_path)
    assert preview.server.action == done.server.action
    assert preview.codex_server.action == done.codex_server.action
    assert preview.cursor_server.action == done.cursor_server.action
    assert [h.action for h in preview.hooks] == [h.action for h in done.hooks]
    assert actions(list(preview.assets)) == actions(list(done.assets))
    assert actions(list(preview.codex_assets)) == actions(list(done.codex_assets))
    assert actions(list(preview.copilot_assets)) == actions(list(done.copilot_assets))


def test_a_refusal_stops_the_whole_run(tmp_path):
    """Planned before written, so a project is never left half arranged."""
    path = settings_path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(ConfigError):
        init(tmp_path)

    assert not (tmp_path / ".mcp.json").exists(), "the server entry was not written either"
    assert not (tmp_path / ".codex" / "config.toml").exists()
    assert not (tmp_path / ".cursor" / "mcp.json").exists()
    assert not installed(tmp_path, "skills/outrage/SKILL.md").exists()
    assert not codex_installed(tmp_path, "skills/outrage/SKILL.md").exists()
    assert not copilot_installed(tmp_path, "agents/outrage-search.agent.md").exists()


# -- the second harness: Copilot CLI -------------------------------------
#
# Copilot CLI reads Claude-compatible skills but its preferred repository
# agents live in `.github/agents`. Its hook is also a different shape:
# its own file rather than a merge into the user's, `sessionStart` rather than
# `SessionStart`, a `version` stamp the file is ignored without, and the command
# selected for the current platform.


def copilot_path(project: Path) -> Path:
    return COPILOT_HOOK.path(project)


def copilot_entries(path: Path) -> list:
    return read_json(path)["hooks"][COPILOT_HOOK.event]


def test_the_copilot_template_ships_and_carries_the_marker():
    assert COPILOT_HOOK.fragment.is_file(), "the template must travel with the package"
    assert is_ours(template_entry(COPILOT_HOOK))


def test_the_copilot_template_is_a_whole_file_with_its_version_stamp():
    loaded = json.loads(COPILOT_HOOK.fragment.read_text(encoding="utf-8"))
    # Unlike the Claude fragment this is a complete file, so it carries the
    # version. The source carries both platform forms; rendering selects one.
    assert loaded["version"] == 1
    assert len(loaded["hooks"][COPILOT_HOOK.event]) == 1
    assert {"bash", "powershell"} <= set(loaded["hooks"][COPILOT_HOOK.event][0])


def test_the_copilot_entry_keeps_only_bash_off_windows():
    entry = template_entry(COPILOT_HOOK)
    assert entry["type"] == "command"
    assert "powershell" not in entry
    assert entry["bash"] == install_module._sessionstart_command(target=COPILOT_HOOK, shell="bash")


def test_the_copilot_marker_is_an_argument_and_the_old_field_is_gone():
    entry = template_entry(COPILOT_HOOK)

    assert "comment" not in entry
    assert shlex.split(entry["bash"])[-1] == SESSIONSTART_MARKER


@pytest.mark.parametrize("shell", ["sh", "bash", "zsh"])
def test_the_copilot_command_emits_the_context_and_hides_the_marker(shell):
    """Same premise as the Claude one, and the same failure if it is wrong.

    Copilot's payload is flatter - `additionalContext` at the top level rather
    than under `hookSpecificOutput` - so this is not the same assertion twice.
    """
    binary = shutil.which(shell)
    if binary is None:
        pytest.skip(f"{shell} is not installed")
    result = subprocess.run(
        [binary, "-c", template_entry(COPILOT_HOOK)["bash"]], capture_output=True, text=True
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert "read_document" in payload["additionalContext"]
    assert "readme" in payload["additionalContext"]
    assert MARKER not in result.stdout


def test_both_harnesses_deliver_the_same_sentence():
    """One store, one instruction. Two wordings would drift, and silently."""
    claude = json.loads(
        subprocess.run(
            ["sh", "-c", template_entry()["hooks"][0]["command"]],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )
    copilot = json.loads(
        subprocess.run(
            ["sh", "-c", template_entry(COPILOT_HOOK)["bash"]],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )
    assert copilot["additionalContext"] == claude["hookSpecificOutput"]["additionalContext"]


def test_a_v2_copilot_entry_is_recognised_and_upgraded(tmp_path):
    old = {
        "type": "command",
        "bash": 'echo \'{"additionalContext":"old"}\'',
        "powershell": 'Write-Output \'{"additionalContext":"old"}\'',
        "comment": f"{MARKER}:v2",
    }
    path = copilot_path(tmp_path)
    write_json(path, {"version": 1, "hooks": {COPILOT_HOOK.event: [old]}})

    change = install(tmp_path, target=COPILOT_HOOK)

    assert change.action == "updated"
    assert copilot_entries(path) == [template_entry(COPILOT_HOOK)]


def test_init_writes_the_copilot_hook_with_its_version(tmp_path):
    init(tmp_path)
    written = read_json(copilot_path(tmp_path))

    assert written["version"] == 1
    assert written["hooks"][COPILOT_HOOK.event] == [template_entry(COPILOT_HOOK)]


def test_a_second_run_leaves_the_copilot_file_alone(tmp_path):
    install(tmp_path, target=COPILOT_HOOK)
    before = copilot_path(tmp_path).read_text()

    change = install(tmp_path, target=COPILOT_HOOK)

    assert change.action == "unchanged"
    assert copilot_path(tmp_path).read_text() == before


def test_the_copilot_file_is_merged_not_claimed(tmp_path):
    """The file is named for outrage, but that is not a reason to own it.

    Somebody may put their own sessionStart hook beside ours, or another event
    in the same file. Both survive, the same way the Claude settings do.
    """
    path = copilot_path(tmp_path)
    theirs = {"type": "command", "bash": "echo 'mine'"}
    write_json(
        path,
        {
            "version": 1,
            "hooks": {COPILOT_HOOK.event: [theirs], "preToolUse": [{"type": "command"}]},
        },
    )

    install(tmp_path, target=COPILOT_HOOK)
    after = read_json(path)

    assert after["hooks"][COPILOT_HOOK.event] == [theirs, template_entry(COPILOT_HOOK)]
    assert after["hooks"]["preToolUse"] == [{"type": "command"}]
    assert after["version"] == 1


def test_an_existing_copilot_file_keeps_its_own_version(tmp_path):
    """`base` fills a file in, it does not correct one. A version outrage does
    not understand is the user's business, and overwriting it would be the one
    place this installer damaged what it found."""
    path = copilot_path(tmp_path)
    write_json(path, {"version": 2, "hooks": {}})

    install(tmp_path, target=COPILOT_HOOK)

    assert read_json(path)["version"] == 2


def test_is_ours_recognises_a_copilot_entry_and_not_a_neighbour():
    assert is_ours(template_entry(COPILOT_HOOK))
    assert not is_ours({"type": "command", "bash": "echo 'mine'"})


def test_init_reports_one_change_per_harness(tmp_path):
    done = init(tmp_path, dry_run=True)

    assert [h.target for h in done.hooks] == list(HOOK_TARGETS)
    assert [h.path for h in done.hooks] == [t.path(done.project_dir) for t in HOOK_TARGETS]


# -- the third harness: Codex ---------------------------------------------
#
# Codex reads `.codex/hooks.json`, its own file the way Copilot's is, but the
# entry inside is Claude Code's shape: `SessionStart`, a nested `hooks` list,
# and `hookSpecificOutput` around the context. So the interesting assertions
# are the two ends - that it lands in the right file, and that it says the same
# sentence as the other two - plus the `matcher`, which is Codex's alone.


def codex_hook_path(project: Path) -> Path:
    return CODEX_HOOK.path(project)


def codex_entries(path: Path) -> list:
    return read_json(path)["hooks"][CODEX_HOOK.event]


def test_the_codex_template_ships_and_carries_the_marker():
    assert CODEX_HOOK.fragment.is_file(), "the template must travel with the package"
    assert is_ours(template_entry(CODEX_HOOK))


def test_the_codex_hook_goes_beside_the_codex_skills():
    """`.codex/hooks.json`, not `.codex/skills/` and not `.github/`.

    The two Codex halves are installed by different code - skills by
    `plan_codex_assets`, this by `plan` - and nothing but this ties them to the
    same directory.
    """
    assert CODEX_HOOK.relative == Path(".codex") / "hooks.json"


def test_the_codex_entry_is_the_claude_shape_with_a_matcher():
    entry = template_entry(CODEX_HOOK)

    assert entry["matcher"] == "startup|resume"
    assert entry["hooks"][0]["type"] == "command"
    # Claude's shape, with the marker as the CLI's final argument.
    assert MARKER in entry["hooks"][0]["command"]


@pytest.mark.skipif(os.name != "posix", reason="this test invokes a POSIX shell")
def test_the_codex_command_emits_the_context_and_hides_the_marker():
    result = subprocess.run(
        ["sh", "-c", template_entry(CODEX_HOOK)["hooks"][0]["command"]],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["hookSpecificOutput"]["hookEventName"] == CODEX_HOOK.event
    assert "read_document" in payload["hookSpecificOutput"]["additionalContext"]
    assert MARKER not in result.stdout


def test_every_harness_delivers_the_same_sentence():
    """One store, one instruction. Three wordings would drift, and silently.

    `test_both_harnesses_deliver_the_same_sentence` above covers the first two
    and is left as it is; this one is over `HOOK_TARGETS`, so a fourth harness
    is caught without a fourth test. Cursor was that fourth harness and this
    test did catch it: its payload key is `additional_context`, so reading
    `additionalContext` out of it raised rather than quietly comparing None.
    """

    def context(target) -> str:
        entry = template_entry(target)
        if "bash" in entry:  # Copilot CLI picks a shell per platform
            command = entry["bash"]
        elif "command" in entry:  # Cursor: one string, like Copilot's but flat
            command = entry["command"]
        else:  # Claude Code and Codex nest the handler
            command = entry["hooks"][0]["command"]
        payload = json.loads(
            subprocess.run(["sh", "-c", command], capture_output=True, text=True, check=True).stdout
        )
        if target.context_field:
            return payload[target.context_field]
        return payload["hookSpecificOutput"]["additionalContext"]

    assert len({context(t) for t in HOOK_TARGETS}) == 1


def test_init_writes_the_codex_hook(tmp_path):
    init(tmp_path)

    assert codex_entries(codex_hook_path(tmp_path)) == [template_entry(CODEX_HOOK)]


def test_a_second_run_leaves_the_codex_file_alone(tmp_path):
    install(tmp_path, target=CODEX_HOOK)
    before = codex_hook_path(tmp_path).read_text()

    change = install(tmp_path, target=CODEX_HOOK)

    assert change.action == "unchanged"
    assert codex_hook_path(tmp_path).read_text() == before


def test_the_codex_file_is_merged_not_claimed(tmp_path):
    """Somebody else's Codex hooks survive, including their own SessionStart."""
    path = codex_hook_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    theirs = {"matcher": "startup", "hooks": [{"type": "command", "command": "echo hi"}]}
    write_json(
        path,
        {
            "description": "mine",
            "hooks": {CODEX_HOOK.event: [theirs], "PreToolUse": [theirs]},
        },
    )

    install(tmp_path, target=CODEX_HOOK)
    written = read_json(path)

    assert written["description"] == "mine"
    assert written["hooks"]["PreToolUse"] == [theirs]
    assert written["hooks"][CODEX_HOOK.event] == [theirs, template_entry(CODEX_HOOK)]


def test_a_codex_config_that_does_not_parse_stops_the_whole_run(tmp_path):
    path = tmp_path / ".codex" / "config.toml"
    path.parent.mkdir(parents=True)
    path.write_text("[broken\n", encoding="utf-8")

    with raises_rendered(ConfigError, "not valid TOML"):
        init(tmp_path)

    assert path.read_text() == "[broken\n"
    assert not (tmp_path / ".mcp.json").exists()


# -- taking a project apart again ----------------------------------------
#
# The rule everything below guards: a removal destroys nothing outrage did not
# write, and when it will not proceed it says *every* reason rather than the
# first. The second is what makes the refusals values and the run two passes.


def uninstalled(tmp_path: Path, force: bool = False):
    return install_module.uninit(tmp_path, force=force)


def test_uninit_takes_out_every_trigger(tmp_path):
    init(tmp_path)

    done = uninstalled(tmp_path)

    assert not done.refusals
    assert read_json(tmp_path / ".mcp.json")["mcpServers"] == {}
    assert read_json(tmp_path / CURSOR_DIR / "mcp.json")["mcpServers"] == {}
    assert tomllib.loads((tmp_path / CODEX_DIR / "config.toml").read_text()) == {}
    for target in HOOK_TARGETS:
        held = read_json(target.path(tmp_path))
        assert held["hooks"][target.event] == [], f"{target.name} still fires"
    for _, relative in asset_sources():
        assert not (tmp_path / CLAUDE_DIR / relative).exists(), relative


def test_uninit_leaves_every_file_and_directory_standing(tmp_path):
    """An empty container triggers nothing, and removing a client's key is not ours.

    The point of the command is that outrage stops being invoked, not that the
    project looks as though it never was.
    """
    init(tmp_path)

    uninstalled(tmp_path)

    for path in (
        tmp_path / ".mcp.json",
        tmp_path / CLAUDE_DIR / "settings.json",
        tmp_path / CODEX_DIR / "hooks.json",
        tmp_path / CURSOR_DIR / "hooks.json",
        tmp_path / GITHUB_DIR / "hooks" / "outrage.json",
    ):
        assert path.is_file(), path
    assert (tmp_path / CLAUDE_DIR / "skills" / "outrage").is_dir()


def test_uninit_never_touches_the_store_directory(tmp_path):
    """It removes an integration, not anybody's documents."""
    init(tmp_path)
    store_dir = tmp_path / ".outrage"
    store_dir.mkdir(exist_ok=True)
    (store_dir / "store.sqlite").write_bytes(b"not really a database")
    (store_dir / "mounts.toml").write_text("# hand maintained\n")

    uninstalled(tmp_path)

    assert (store_dir / "store.sqlite").read_bytes() == b"not really a database"
    assert (store_dir / "mounts.toml").read_text() == "# hand maintained\n"


def test_uninit_leaves_what_it_did_not_write(tmp_path):
    write_json(settings_path(tmp_path), {"model": "opus", "hooks": {HOOK_EVENT: [FOREIGN]}})
    write_json(tmp_path / ".mcp.json", {"mcpServers": {"other": {"command": "theirs"}}})
    init(tmp_path)

    uninstalled(tmp_path)

    settings = read_json(settings_path(tmp_path))
    assert settings["model"] == "opus"
    assert settings["hooks"][HOOK_EVENT] == [FOREIGN]
    assert read_json(tmp_path / ".mcp.json")["mcpServers"] == {"other": {"command": "theirs"}}


def test_uninit_takes_every_duplicate_of_our_hook(tmp_path):
    """One entry left behind is a hook that still fires."""
    init(tmp_path)
    held = read_json(settings_path(tmp_path))
    ours = held["hooks"][HOOK_EVENT][0]
    older = marked_by_a_former_name("older", "rage")
    held["hooks"][HOOK_EVENT] = [marked("old"), ours, FOREIGN, older]
    write_json(settings_path(tmp_path), held)

    done = uninstalled(tmp_path)

    assert entries(settings_path(tmp_path)) == [FOREIGN]
    assert done.hooks[0].duplicates == 2


def test_a_hand_added_field_refuses_and_writes_nothing(tmp_path):
    """Deleting the entry would take the field with it, and nothing could get it back."""
    init(tmp_path)
    held = read_json(tmp_path / ".mcp.json")
    held["mcpServers"]["outrage"]["env"] = {"OUTRAGE_X": "1"}
    write_json(tmp_path / ".mcp.json", held)

    done = uninstalled(tmp_path)

    assert [r.code for r in done.server.refusals] == ["entry-unknown-field"]
    assert done.server.action == "refused"
    assert read_json(tmp_path / ".mcp.json")["mcpServers"]["outrage"]["env"] == {"OUTRAGE_X": "1"}
    assert read_json(settings_path(tmp_path))["hooks"][HOOK_EVENT], "the run is all or nothing"


def test_an_option_no_release_writes_refuses(tmp_path):
    """A mount names a store outrage never chose, and the entry is its only record.

    It is not special-cased. ``server_entry`` simply has no code path that
    emits one any more, so it falls out of the derived whitelist -- which is
    the direction that whitelist is meant to err in.
    """
    init(tmp_path)
    held = read_json(tmp_path / ".mcp.json")
    held["mcpServers"]["outrage"]["args"] += ["--mount", "ref=reference.sqlite"]
    write_json(tmp_path / ".mcp.json", held)

    done = uninstalled(tmp_path)

    assert [r.code for r in done.server.refusals] == ["entry-unknown-option"]
    assert dict(done.server.refusals[0].details)["option"] == "--mount"


def test_an_option_outrage_does_write_does_not_refuse(tmp_path):
    """Whoever asked for it. The entry is still the only record, so it is printed."""
    init(tmp_path, log=LOG_BESIDE_STORE)

    done = uninstalled(tmp_path)

    assert not done.refusals
    assert "--log" in done.server.previous["args"]


def test_every_reason_is_reported_not_the_first(tmp_path):
    """The whole shape of the feature. One at a time sends somebody round a loop."""
    init(tmp_path)
    held = read_json(tmp_path / ".mcp.json")
    held["mcpServers"]["outrage"]["env"] = {"X": "1"}
    held["mcpServers"]["outrage"]["cwd"] = "/somewhere"
    held["mcpServers"]["outrage"]["args"] += ["--mount", "ref=r.sqlite"]
    write_json(tmp_path / ".mcp.json", held)
    installed(tmp_path, "skills/outrage/SKILL.md").write_text("mine", encoding="utf-8")

    done = uninstalled(tmp_path)

    assert sorted(r.code for r in done.refusals) == [
        "asset-edited",
        "entry-unknown-field",
        "entry-unknown-field",
        "entry-unknown-option",
    ]


def test_force_clears_what_a_flag_can_clear(tmp_path):
    init(tmp_path)
    held = read_json(tmp_path / ".mcp.json")
    held["mcpServers"]["outrage"]["env"] = {"X": "1"}
    write_json(tmp_path / ".mcp.json", held)

    done = uninstalled(tmp_path, force=True)

    # The reasons stay on the plan, so the report can say what was overridden.
    assert done.refusals
    assert not done.blocking
    assert read_json(tmp_path / ".mcp.json")["mcpServers"] == {}


def test_a_file_that_cannot_be_read_is_not_overridable(tmp_path):
    """No flag makes rewriting one key of an unreadable file safe."""
    init(tmp_path)
    (tmp_path / CURSOR_DIR / "mcp.json").write_text("not json at all", encoding="utf-8")

    done = uninstalled(tmp_path, force=True)

    assert [r.code for r in done.blocking] == ["config-not-json"]
    assert not any(r.overridable for r in done.blocking)
    assert read_json(tmp_path / ".mcp.json")["mcpServers"], "all or nothing, force or no force"


def test_a_codex_table_holding_more_than_the_launch_refuses(tmp_path):
    """Codex writes its own keys there, and they are not ours to delete."""
    init(tmp_path)
    path = tmp_path / CODEX_DIR / "config.toml"
    path.write_text(path.read_text() + '\napproval_mode = "on-request"\n', encoding="utf-8")

    done = uninstalled(tmp_path)

    assert [r.code for r in done.codex_server.refusals] == ["codex-table-extra-key"]


def test_a_packaged_file_nothing_records_refuses_a_removal(tmp_path):
    """Where init adopts, a removal will not: deleting is not reversible.

    The receipt is the only thing that could say whether this is an earlier
    release's copy or somebody's work, and there is none.
    """
    init(tmp_path)
    installed(tmp_path, "skills/outrage/SKILL.md").write_text("who knows", encoding="utf-8")
    install_module.InstallRecord.path_for(tmp_path / CLAUDE_DIR).unlink()

    done = uninstalled(tmp_path)

    assert "asset-unrecorded" in {r.code for r in done.refusals}


def test_an_earlier_releases_copy_is_removed_without_complaint(tmp_path):
    """It is still outrage's file; it is just old."""
    init(tmp_path)
    skill = installed(tmp_path, "skills/outrage/SKILL.md")
    older = b"what the last release shipped\n"
    skill.write_bytes(older)
    record = install_module.InstallRecord.read(tmp_path / CLAUDE_DIR)
    install_module.InstallRecord(
        files={**record.files, "skills/outrage/SKILL.md": install_module._digest(older)}
    ).write(tmp_path / CLAUDE_DIR)

    done = uninstalled(tmp_path)

    assert not done.refusals
    assert not skill.exists()


def test_the_receipts_go_too(tmp_path):
    """One left behind would claim files that are gone, and mislead a later init."""
    init(tmp_path)

    uninstalled(tmp_path)

    for directory in (CLAUDE_DIR, CODEX_DIR, GITHUB_DIR):
        assert not install_module.InstallRecord.path_for(tmp_path / directory).exists()


def test_a_symlinked_file_survives_a_removal(tmp_path):
    """Deleting through the link would delete the package it points at."""
    elsewhere = tmp_path / "source" / "outrage-search.md"
    elsewhere.parent.mkdir(parents=True)
    elsewhere.write_text("the linked agent", encoding="utf-8")
    link = installed(tmp_path, "agents/outrage-search.md")
    link.parent.mkdir(parents=True)
    link.symlink_to(elsewhere)
    init(tmp_path)

    uninstalled(tmp_path)

    assert link.is_symlink()
    assert elsewhere.read_text(encoding="utf-8") == "the linked agent"


def test_a_dry_run_writes_nothing_and_previews_what_a_run_would_do(tmp_path):
    init(tmp_path)

    preview = install_module.uninit(tmp_path, dry_run=True)
    done = install_module.uninit(tmp_path)

    assert [e.path for e in preview.edits] == [e.path for e in done.edits]
    assert read_json(tmp_path / ".mcp.json")["mcpServers"] == {}


def test_planning_never_writes_and_never_raises(tmp_path):
    """Both halves of what makes the report complete."""
    init(tmp_path)
    (tmp_path / ".mcp.json").write_text("{ broken", encoding="utf-8")
    (tmp_path / CURSOR_DIR / "mcp.json").write_text("{ broken too", encoding="utf-8")

    plan = install_module.plan_uninit(tmp_path)

    assert [r.code for r in plan.blocking] == ["config-not-json", "config-not-json"]
    assert (tmp_path / ".mcp.json").read_text(encoding="utf-8") == "{ broken"


def test_applying_takes_the_plan_and_not_the_project(tmp_path):
    """So there is no second derivation that could disagree with the report.

    Asserted by applying a plan made before the project changed underneath it:
    what happens is what the plan said, not what a fresh look would find.
    """
    init(tmp_path)
    plan = install_module.plan_uninit(tmp_path)
    # A change a fresh look would answer differently: planning now would refuse
    # over the field. Applying the plan does what the plan said.
    held = read_json(tmp_path / ".mcp.json")
    held["mcpServers"]["outrage"]["env"] = {"X": "1"}
    write_json(tmp_path / ".mcp.json", held)
    assert install_module.plan_uninit(tmp_path).blocking, "a fresh plan would refuse"

    install_module.apply_uninit(plan)

    assert read_json(tmp_path / ".mcp.json")["mcpServers"] == {}


def test_the_option_whitelist_is_derived_rather_than_copied():
    """A list kept beside the function that emits them is a list that goes wrong.

    Asserted against ``server_entry`` itself, so an option added there tomorrow
    joins the whitelist without anybody remembering to, and one that stops
    being written falls out of it -- which is what makes a mount refuse.
    """
    every = config_module.server_entry(
        Path("."),
        command=["python", "-m", "outrage"],
        log=LOG_BESIDE_STORE,
        log_content="all",
        no_info=True,
        no_remount=True,
        no_versioning=True,
        smart_search=True,
    )
    emitted = {flag for flag, _ in config_module.split_args(every["args"]) if flag}

    assert config_module.known_options() == emitted
    assert not {"--mount", "--mount-ro", "--root-mount"} & config_module.known_options()
    assert config_module.known_fields() == {"command", "args", "type"}


def test_the_marker_match_is_kept_and_names_only_this_product():
    """The constant stays public under 1.0, narrowed rather than removed."""
    assert install_module.MARKER_MATCH == "outrage-managed:session-start"
    assert install_module.MARKER_MATCH in install_module.SESSIONSTART_MARKER
    assert install_module.MARKER_PATTERN.search(install_module.MARKER_MATCH)
