# outrage.install
0 0 1

## Four harnesses, one hook each
1152 1152 22

## The matcher outrage does not know the vocabulary of
4135 4135 72

## Why the marker exists
4801 4801 84

## The bridge this is
7719 7721 137

## The packaged files have no identity, so there is a receipt
8619 8621 153

### outrage.install.ASSET_DIRS *= ('skills', 'agents')*
10626 10628 186

### outrage.install.CLAUDE_DIR *= '.claude'*
10908 10910 192

### outrage.install.CODEX_DIR *= '.codex'*
11169 11171 198

### outrage.install.CURSOR_DIR *= '.cursor'*
11364 11366 203

### outrage.install.GITHUB_DIR *= '.github'*
11592 11594 208

### outrage.install.CLAUDE_HOOK *= HookTarget(name='Claude Code', template=PosixPath('settings.json'), relative=PosixPath('.claude/settings.json'), event='SessionStart', base={}, context_field=None, payload_flag=None)*
11716 11718 212

### outrage.install.CODEX_HOOK *= HookTarget(name='Codex', template=PosixPath('codex.json'), relative=PosixPath('.codex/hooks.json'), event='SessionStart', base={}, context_field=None, payload_flag=None)*
11992 11994 216

### outrage.install.COPILOT_HOOK *= HookTarget(name='Copilot CLI', template=PosixPath('copilot.json'), relative=PosixPath('.github/hooks/outrage.json'), event='sessionStart', base={'version': 1}, context_field='additionalContext', payload_flag='--copilot')*
12499 12501 224

### outrage.install.CURSOR_HOOK *= HookTarget(name='Cursor', template=PosixPath('cursor.json'), relative=PosixPath('.cursor/hooks.json'), event='sessionStart', base={'version': 1}, context_field='additional_context', payload_flag='--cursor')*
12942 12944 230

### outrage.install.HOOKS_FIELD *= 'hooks'*
13492 13494 238

### outrage.install.HOOK_TARGETS *= (HookTarget(name='Claude Code', template=PosixPath('settings.json'), relative=PosixPath('.claude/settings.json'), event='SessionStart', base={}, context_field=None, payload_flag=None), HookTarget(name='Copilot CLI', template=PosixPath('copilot.json'), relative=PosixPath('.github/hooks/outrage.json'), event='sessionStart', base={'version': 1}, context_field='additionalContext', payload_flag='--copilot'), HookTarget(name='Codex', template=PosixPath('codex.json'), relative=PosixPath('.codex/hooks.json'), event='SessionStart', base={}, context_field=None, payload_flag=None), HookTarget(name='Cursor', template=PosixPath('cursor.json'), relative=PosixPath('.cursor/hooks.json'), event='sessionStart', base={'version': 1}, context_field='additional_context', payload_flag='--cursor'))*
13662 13664 243

### outrage.install.MARKER *= 'outrage-managed:session-start'*
14551 14553 247

### outrage.install.MARKER_MATCH *= 'outrage-managed:session-start'*
14751 14753 252

### outrage.install.MARKER_PATTERN *= re.compile('(?<![\\\\w-])(?:out)?rage-managed:session-start')*
15097 15099 258

### outrage.install.SESSIONSTART_MARKER *= 'outrage-managed:session-start:v3'*
15461 15463 265

### outrage.install.SETTINGS_NAME *= 'settings.json'*
15707 15709 270

### *class* outrage.install.Edit(path: Path, document: Any | None = None, original: str | None = None, toml: bool = False, delete: bool = False)
15862 15864 274

#### path *: Path*
16715 16717 283

#### document *: Any | None*
16798 16800 285

#### original *: str | None*
17017 17019 289

#### toml *: bool*
17226 17228 293

#### delete *: bool*
17304 17306 295

### *class* outrage.install.FileChange(path: Path, source: Path, action: str, relative: str = '')
17384 17386 297

#### path *: Path*
17863 17865 303

#### source *: Path*
17946 17948 305

#### action *: str*
18031 18033 307

#### relative *: str*
18841 18843 334

#### *property* writes *: bool*
19020 19022 339

#### *property* refuses *: bool*
19165 19167 343

#### describe() → str
19308 19310 347

### *class* outrage.install.HookChange(path: Path, action: str, entry: dict[str, Any], previous: dict[str, Any] | None, duplicates: int = 0, target: HookTarget = HookTarget(name='Claude Code', template=PosixPath('settings.json'), relative=PosixPath('.claude/settings.json'), event='SessionStart', base={}, context_field=None, payload_flag=None), refusals: tuple[Refusal, ...] = ())
19387 19391 349

#### path *: Path*
20608 20612 355

#### action *: str*
20691 20695 357

#### entry *: dict[str, Any]*
20904 20908 363

#### previous *: dict[str, Any] | None*
21108 21112 365

#### duplicates *: int*
21438 21442 369

#### target *: HookTarget*
21593 21597 373

#### refusals *: tuple[Refusal, ...]*
21723 21727 377

#### *property* writes *: bool*
22196 22200 386

#### describe() → str
22287 22291 388

### *class* outrage.install.HookTarget(name: str, template: Path, relative: Path, event: str, base: dict[str, ~typing.Any]=<factory>, context_field: str | None = None, payload_flag: str | None = None)
22366 22372 390

#### name *: str*
23473 23479 401

#### template *: Path*
23595 23601 405

#### relative *: Path*
24297 24303 417

#### event *: str*
24436 24442 421

#### base *: dict[str, Any]*
24572 24578 425

#### context_field *: str | None*
25074 25080 434

#### payload_flag *: str | None*
25627 25633 444

#### *property* fragment *: Path*
26170 26176 453

#### path(project_dir: str | Path) → Path
26466 26472 460

### *exception* outrage.install.InstallError(code: str, \*\*details: Any)
26762 26770 464

### *class* outrage.install.InstallRecord(files: dict[str, str], version: int = 1)
27056 27064 470

#### files *: dict[str, str]*
27765 27773 480

#### version *: int*
28182 28190 486

#### *static* path_for(root: str | Path) → Path
28261 28269 488

#### *classmethod* read(root: str | Path) → InstallRecord | None
28548 28558 492

#### *classmethod* of(changes: Sequence[FileChange]) → InstallRecord
29146 29158 501

#### matches(relative: str, content: bytes) → bool
29688 29702 510

#### write(root: str | Path) → bool
29965 29981 514

### *class* outrage.install.Installation(project_dir: Path, server: Change, codex_server: Change, cursor_server: Change, hooks: tuple[HookChange, ...], assets: tuple[FileChange, ...], codex_assets: tuple[FileChange, ...], copilot_assets: tuple[FileChange, ...], table: Starter, refusals: tuple[Refusal, ...] = ())
30375 30393 521

#### project_dir *: Path*
31486 31504 527

#### server *: Change*
31576 31594 529

#### codex_server *: Change*
31635 31653 531

#### cursor_server *: Change*
31773 31791 535

#### hooks *: tuple[HookChange, ...]*
32014 32032 540

#### assets *: tuple[FileChange, ...]*
32215 32233 544

#### codex_assets *: tuple[FileChange, ...]*
32376 32394 548

#### copilot_assets *: tuple[FileChange, ...]*
32526 32544 552

#### table *: Starter*
32684 32702 556

#### refusals *: tuple[Refusal, ...]*
32823 32841 560

#### *property* writes *: bool*
33255 33273 569

### outrage.install.RECORD_NAME *= '.outrage.json'*
33346 33364 571

### outrage.install.RECORD_VERSION *= 1*
33618 33636 577

### *class* outrage.install.Uninstallation(project_dir: Path, forced: bool, server: Change, codex_server: Change, cursor_server: Change, hooks: tuple[HookChange, ...], assets: tuple[FileChange, ...], codex_assets: tuple[FileChange, ...], copilot_assets: tuple[FileChange, ...], receipts: tuple[Path, ...], file_refusals: tuple[Refusal, ...] = (), edits: tuple[Edit, ...] = ())
33807 33825 582

#### project_dir *: Path*
35339 35357 591

#### forced *: bool*
35429 35447 593

#### server *: Change*
35509 35527 595

#### codex_server *: Change*
35568 35586 597

#### cursor_server *: Change*
35633 35651 599

#### hooks *: tuple[HookChange, ...]*
35699 35717 601

#### assets *: tuple[FileChange, ...]*
35827 35845 603

#### codex_assets *: tuple[FileChange, ...]*
35956 35974 605

#### copilot_assets *: tuple[FileChange, ...]*
36091 36109 607

#### receipts *: tuple[Path, ...]*
36228 36246 609

#### file_refusals *: tuple[Refusal, ...]*
36524 36542 614

#### edits *: tuple[Edit, ...]*
36662 36680 616

#### *property* refusals *: tuple[Refusal, ...]*
36778 36796 618

#### *property* blocking *: tuple[Refusal, ...]*
36990 37008 622

#### *property* writes *: bool*
37210 37228 626

### outrage.install.apply_uninit(plan: Uninstallation) → None
37301 37319 628

### outrage.install.asset_refusals(changes: Sequence[FileChange]) → list[Refusal]
38018 38038 641

### outrage.install.asset_sources() → list[tuple[Path, Path]]
38446 38468 647

### outrage.install.codex_asset_sources() → list[tuple[Path, Path]]
38823 38847 651

### outrage.install.copilot_asset_sources() → list[tuple[Path, Path]]
39199 39225 655

### outrage.install.init(project_dir: str | Path, directory: str | Path | None = None, \*, log: Any = None, log_content: str | None = None, no_info: bool = False, no_remount: bool = False, no_versioning: bool = False, smart_search: bool = False, root_mount: str | None = None, mounts: Sequence[str] = (), read_only_mounts: Sequence[str] = (), dry_run: bool = False, force: bool = False) → Installation
39580 39608 659

### outrage.install.install(project_dir: str | Path, dry_run: bool = False, \*, target: HookTarget = CLAUDE_HOOK) → HookChange
43552 43582 697

### outrage.install.is_ours(entry: Any) → bool
44116 44148 704

### outrage.install.plan(path: Path, entry: dict[str, Any] | None = None, \*, target: HookTarget = CLAUDE_HOOK) → tuple[HookChange, dict[str, Any], str | None]
44913 44947 719

### outrage.install.plan_assets(project_dir: str | Path) → list[FileChange]
46069 46105 728

### outrage.install.plan_hook_removal(path: Path, \*, target: HookTarget = CLAUDE_HOOK) → tuple[HookChange, dict[str, Any] | None, str | None]
46430 46468 732

### outrage.install.plan_codex_assets(project_dir: str | Path) → list[FileChange]
47840 47880 750

### outrage.install.plan_copilot_assets(project_dir: str | Path) → list[FileChange]
48205 48247 754

### outrage.install.plan_uninit(project_dir: str | Path, \*, force: bool = False) → Uninstallation
48574 48618 758

### outrage.install.removal_action(change: FileChange, \*, forced: bool = False) → str
49538 49584 773

### outrage.install.removal_refusals(changes: Sequence[FileChange]) → list[Refusal]
50092 50140 782

### outrage.install.settings_path(project_dir: str | Path) → Path
50806 50856 792

### outrage.install.uninit(project_dir: str | Path, \*, dry_run: bool = False, force: bool = False) → Uninstallation
51121 51173 796

### outrage.install.sessionstart_command(executable: str | PathLike[str] | None = None, \*, target: HookTarget = CLAUDE_HOOK) → str
52476 52530 815

### outrage.install.sessionstart_payload(\*, target: HookTarget = CLAUDE_HOOK) → dict[str, Any]
53674 53730 831

### outrage.install.template_entry(target: HookTarget = CLAUDE_HOOK) → dict[str, Any]
54335 54393 840

### outrage.install.write_assets(changes: list[FileChange], \*, force: bool = False) → None
55017 55077 850
