# outrage.config
0 0 1

## Codex reads TOML, and its entry carries a marker
1005 1005 19

## Cursor reads the same JSON somewhere else
2427 2427 43

## Claude Desktop is the user's, not a project's
3838 3838 67

### outrage.config.CLI_SCRIPT_NAME *= 'outrage'*
5656 5656 96

### outrage.config.CODEX_CONFIG_NAME *= PosixPath('.codex/config.toml')*
6002 6002 103

### outrage.config.CODEX_SERVERS_FIELD *= 'mcp_servers'*
6145 6145 107

### outrage.config.CURSOR_CONFIG_NAME *= PosixPath('.cursor/mcp.json')*
6239 6239 111

### outrage.config.CURSOR_SCOPE *= 'project'*
6534 6534 117

### outrage.config.CURSOR_SERVER_TYPE *= 'stdio'*
6838 6838 124

### outrage.config.DESKTOP_APP_DIR *= 'Claude'*
7028 7028 129

### outrage.config.DESKTOP_CONFIG_NAME *= 'claude_desktop_config.json'*
7153 7153 133

### outrage.config.DESKTOP_SCOPE *= 'user'*
7287 7287 137

### outrage.config.MARKER *= 'outrage-managed:mcp-server'*
7479 7479 142

### outrage.config.MARKER_MATCH *= 'outrage-managed:mcp-server'*
7651 7651 147

### outrage.config.PROJECT_CONFIG_NAME *= '.mcp.json'*
8210 8210 156

### outrage.config.SCOPES *= ('project', 'user')*
8367 8367 161

### outrage.config.SCRIPT_NAME *= 'outrage-server'*
8534 8534 166

### outrage.config.SERVERS_FIELD *= 'mcpServers'*
8799 8799 172

### outrage.config.SERVER_MARKER *= 'outrage-managed:mcp-server:v1'*
8989 8989 177

### outrage.config.SERVER_NAME *= 'outrage'*
9118 9118 181

### outrage.config.USER_CONFIG_NAME *= '.claude.json'*
9305 9305 186

### *class* outrage.config.Change(path: Path, scope: str, name: str, action: str, entry: dict[str, Any], previous: dict[str, Any] | None, refusals: tuple[Refusal, ...] = ())
9512 9512 191

#### path *: Path*
10543 10543 197

#### scope *: str*
10626 10626 199

#### name *: str*
10702 10702 201

#### action *: str*
10777 10777 203

#### entry *: dict[str, Any]*
11021 11021 209

#### previous *: dict[str, Any] | None*
11225 11225 211

#### refusals *: tuple[Refusal, ...]*
11555 11555 215

#### *property* writes *: bool*
12051 12051 224

### *exception* outrage.config.ConfigError(code: str, \*\*details: Any)
12429 12429 233

### outrage.config.WRITING_ACTIONS *= frozenset({'created', 'removed', 'updated'})*
12827 12827 239

### outrage.config.codex_config_path(project_dir: str | PathLike[str] | None = None) → Path
13039 13039 244

### outrage.config.config_path(scope: str, project_dir: str | PathLike[str] | None = None) → Path
13495 13497 248

### outrage.config.cursor_config_path(project_dir: str | PathLike[str] | None = None) → Path
13984 13988 252

### outrage.config.cursor_entry(entry: dict[str, Any]) → dict[str, Any]
14661 14667 260

### outrage.config.default_store_dir(project_dir: str | PathLike[str] | None = None) → Path
15570 15578 270

### outrage.config.desktop_config_path(\*, platform: str | None = None, environ: Mapping[str, str] | None = None, home: Path | None = None) → Path
16005 16015 274

### outrage.config.desktop_config_paths(\*, platform: str | None = None, environ: Mapping[str, str] | None = None, home: Path | None = None) → tuple[Path, ...]
16789 16801 278

### outrage.config.desktop_store_dir() → Path
17908 17922 287

### outrage.config.entry_refusals(entry: Mapping[str, Any]) → list[Refusal]
18188 18204 294

### outrage.config.is_server_marker(value: Any) → bool
19093 19111 307

### outrage.config.known_fields() → frozenset[str]
19337 19357 311

### outrage.config.known_options() → frozenset[str]
19784 19806 319

### outrage.config.launch_command(executable: str | PathLike[str] | None = None) → list[str]
20613 20637 334

### outrage.config.merge_entry(previous: dict[str, Any] | None, entry: dict[str, Any]) → dict[str, Any]
21418 21444 344

### outrage.config.mounts_in(args: Sequence[str]) → list[str]
24330 24358 387

### outrage.config.plan(path: Path, scope: str, entry: dict[str, Any], name: str = SERVER_NAME) → tuple[Change, dict[str, Any], str | None]
25029 25059 397

### outrage.config.plan_codex(path: Path, entry: dict[str, Any], name: str = SERVER_NAME) → tuple[Change, TOMLDocument, str | None]
26094 26126 404

### outrage.config.plan_codex_removal(path: Path, name: str = SERVER_NAME) → tuple[Change, TOMLDocument | None, str | None]
27397 27431 419

### outrage.config.plan_removal(path: Path, scope: str, name: str = SERVER_NAME) → tuple[Change, dict[str, Any] | None, str | None]
28664 28700 436

### outrage.config.read_config(path: Path) → tuple[dict[str, Any], str | None]
30810 30848 465

### outrage.config.read_toml(path: Path) → tuple[TOMLDocument, str | None]
31629 31669 474

### outrage.config.script_command(script: str, executable: str | PathLike[str] | None = None) → list[str] | None
32191 32233 481

### outrage.config.server_entry(directory: str | PathLike[str], command: list[str] | None = None, \*, log: Any = None, log_content: str | None = None, no_info: bool = False, no_remount: bool = False, no_versioning: bool = False, smart_search: bool = False, marked: bool = False) → dict[str, Any]
33310 33354 495

### outrage.config.split_args(args: Sequence[str]) → list[tuple[str, list[str]]]
37465 37511 548

### outrage.config.write_config(path: Path, config: dict[str, Any], original: str | None = None) → None
38476 38524 559

### outrage.config.write_toml(path: Path, document: TOMLDocument, original: str | None = None) → None
39391 39441 569
