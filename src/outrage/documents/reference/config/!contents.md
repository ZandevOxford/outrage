# outrage.config
0 0 1

## Codex reads TOML, and its entry carries a marker
1005 1005 19

## Cursor reads the same JSON somewhere else
2427 2427 43

## Claude Desktop is the user's, not a project's
3838 3838 67

### outrage.config.CLI_SCRIPT_NAME *= 'outrage'*
5345 5345 92

### outrage.config.CODEX_CONFIG_NAME *= PosixPath('.codex/config.toml')*
5691 5691 99

### outrage.config.CODEX_SERVERS_FIELD *= 'mcp_servers'*
5834 5834 103

### outrage.config.CURSOR_CONFIG_NAME *= PosixPath('.cursor/mcp.json')*
5928 5928 107

### outrage.config.CURSOR_SCOPE *= 'project'*
6223 6223 113

### outrage.config.CURSOR_SERVER_TYPE *= 'stdio'*
6527 6527 120

### outrage.config.DESKTOP_APP_DIR *= 'Claude'*
6717 6717 125

### outrage.config.DESKTOP_CONFIG_NAME *= 'claude_desktop_config.json'*
6842 6842 129

### outrage.config.DESKTOP_SCOPE *= 'user'*
6976 6976 133

### outrage.config.MARKER *= 'outrage-managed:mcp-server'*
7168 7168 138

### outrage.config.MARKER_MATCH *= 'outrage-managed:mcp-server'*
7340 7340 143

### outrage.config.PROJECT_CONFIG_NAME *= '.mcp.json'*
7899 7899 152

### outrage.config.SCOPES *= ('project', 'user')*
8056 8056 157

### outrage.config.SCRIPT_NAME *= 'outrage-server'*
8223 8223 162

### outrage.config.SERVERS_FIELD *= 'mcpServers'*
8488 8488 168

### outrage.config.SERVER_MARKER *= 'outrage-managed:mcp-server:v1'*
8678 8678 173

### outrage.config.SERVER_NAME *= 'outrage'*
8807 8807 177

### outrage.config.USER_CONFIG_NAME *= '.claude.json'*
8994 8994 182

### *class* outrage.config.Change(path: Path, scope: str, name: str, action: str, entry: dict[str, Any], previous: dict[str, Any] | None, refusals: tuple[Refusal, ...] = ())
9201 9201 187

#### path *: Path*
10232 10232 193

#### scope *: str*
10315 10315 195

#### name *: str*
10391 10391 197

#### action *: str*
10466 10466 199

#### entry *: dict[str, Any]*
10710 10710 205

#### previous *: dict[str, Any] | None*
10914 10914 207

#### refusals *: tuple[Refusal, ...]*
11244 11244 211

#### *property* writes *: bool*
11740 11740 220

### *exception* outrage.config.ConfigError(code: str, \*\*details: Any)
12118 12118 229

### outrage.config.WRITING_ACTIONS *= frozenset({'created', 'removed', 'updated'})*
12516 12516 235

### outrage.config.codex_config_path(project_dir: str | PathLike[str] | None = None) → Path
12728 12728 240

### outrage.config.config_path(scope: str, project_dir: str | PathLike[str] | None = None) → Path
13184 13186 244

### outrage.config.cursor_config_path(project_dir: str | PathLike[str] | None = None) → Path
13673 13677 248

### outrage.config.cursor_entry(entry: dict[str, Any]) → dict[str, Any]
14350 14356 256

### outrage.config.default_store_dir(project_dir: str | PathLike[str] | None = None) → Path
15259 15267 266

### outrage.config.desktop_config_path(\*, platform: str | None = None, environ: Mapping[str, str] | None = None, home: Path | None = None) → Path
15694 15704 270

### outrage.config.desktop_store_dir() → Path
16718 16730 279

### outrage.config.entry_refusals(entry: Mapping[str, Any]) → list[Refusal]
16998 17012 286

### outrage.config.is_server_marker(value: Any) → bool
17903 17919 299

### outrage.config.known_fields() → frozenset[str]
18147 18165 303

### outrage.config.known_options() → frozenset[str]
18594 18614 311

### outrage.config.launch_command(executable: str | PathLike[str] | None = None) → list[str]
19423 19445 326

### outrage.config.merge_entry(previous: dict[str, Any] | None, entry: dict[str, Any]) → dict[str, Any]
20228 20252 336

### outrage.config.mounts_in(args: Sequence[str]) → list[str]
23140 23166 379

### outrage.config.plan(path: Path, scope: str, entry: dict[str, Any], name: str = SERVER_NAME) → tuple[Change, dict[str, Any], str | None]
23839 23867 389

### outrage.config.plan_codex(path: Path, entry: dict[str, Any], name: str = SERVER_NAME) → tuple[Change, TOMLDocument, str | None]
24904 24934 396

### outrage.config.plan_codex_removal(path: Path, name: str = SERVER_NAME) → tuple[Change, TOMLDocument | None, str | None]
26207 26239 411

### outrage.config.plan_removal(path: Path, scope: str, name: str = SERVER_NAME) → tuple[Change, dict[str, Any] | None, str | None]
27474 27508 428

### outrage.config.read_config(path: Path) → tuple[dict[str, Any], str | None]
29620 29656 457

### outrage.config.read_toml(path: Path) → tuple[TOMLDocument, str | None]
30439 30477 466

### outrage.config.script_command(script: str, executable: str | PathLike[str] | None = None) → list[str] | None
31001 31041 473

### outrage.config.server_entry(directory: str | PathLike[str], command: list[str] | None = None, \*, log: Any = None, log_content: str | None = None, no_info: bool = False, no_remount: bool = False, no_versioning: bool = False, smart_search: bool = False, marked: bool = False) → dict[str, Any]
32120 32162 487

### outrage.config.split_args(args: Sequence[str]) → list[tuple[str, list[str]]]
36275 36319 540

### outrage.config.write_config(path: Path, config: dict[str, Any], original: str | None = None) → None
37286 37332 551

### outrage.config.write_toml(path: Path, document: TOMLDocument, original: str | None = None) → None
38201 38249 561
