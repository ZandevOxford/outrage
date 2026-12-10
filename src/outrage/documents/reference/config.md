# outrage.config

Plan and write an MCP server configuration for a project or a user. The
module preserves the surrounding user-owned configuration while translating
one Outrage server entry into each supported client's native format.

Separate from [`outrage.cli`](cli.md#module-outrage.cli) for the same reason the store is separate from
the server: the CLI should shape arguments and print, nothing else. Everything
here is callable and testable without going through argparse.

The problem this solves is that an MCP client launches the server as a
subprocess, so it needs an absolute path to an entry point inside whichever
environment outrage was installed in. That path is only reliably known from
inside that environment - which is where this code runs, and is why writing
the configuration is a command rather than something a user does by hand. The
`.mcp.json` originally written by hand in this repository is the illustration:
it names one machine's conda prefix and is wrong everywhere else.

## Codex reads TOML, and its entry carries a marker

Codex does not read `.mcp.json`. Its servers are tables in
`.codex/config.toml` - `[mcp_servers.<name>]` - in a file that also holds
what Codex writes itself, such as a tool's `approval_mode` below the server's
own table. So the file is edited with `tomlkit` rather than rebuilt: only
`command` and `args` of one table change, and every other table, comment
and blank line is written back as it was.

A JSON entry is found by its name alone. The Codex entry also carries
[`SERVER_MARKER`](#outrage.config.SERVER_MARKER) as the **first** of its `args`, for the reason the
session-start hooks carry theirs: a name is something a user can change, and an
installer that cannot recognise its own entry either duplicates it or has to
guess. An ordinary argument belongs to the command contract, where a comment
depends on whoever rewrites the file keeping it and an unknown key on Codex
tolerating it. First, because `--log` takes an optional value and would
swallow a marker written after it; the server drops the marker before parsing
anything, so its position is otherwise free.

A table carrying the marker is ours under whatever name it has. Failing that, a
table named [`SERVER_NAME`](#outrage.config.SERVER_NAME) is adopted and gains the marker, since that is
the entry `outrage config` would have replaced in JSON and a TOML file cannot
hold a second one beside it.

## Cursor reads the same JSON somewhere else

Cursor's servers are `mcpServers` in `.cursor/mcp.json`: Claude Code's
shape and Claude Code's field name, in a directory of its own. So it needs
neither a reader nor a planner of its own - [`plan()`](#outrage.config.plan) takes the path - and
the whole of supporting it is [`cursor_config_path()`](#outrage.config.cursor_config_path) and the type field
below. That it cost so little is the point of `plan` taking a path rather
than deriving one from a scope.

It needs no marker either, and the reason is the one that makes Codex need
one: `mcpServers` is an object, so the entry is found by its name and one
entry can be replaced without touching the rest. Only the TOML file, which
cannot hold two tables under the same name, had to be able to recognise an
entry somebody had renamed.

**Cursor's entry does carry \`\`"type": "stdio"\`\`**, which is the one thing that
is not just Claude Code's entry at another path. Cursor documents `type` as
required beside `command`, and every client behaviour this project has been
burnt by was one it assumed rather than read: a server that is simply not
launched leaves nothing to diagnose. Writing it is harmless if it turns out to
be inferred anyway, and omitting it is not if it is not, so the asymmetry
decides it. The same reasoning as the Codex hook's `matcher` - ship what is
documented and do not improve on it.

## Claude Desktop is the user's, not a project's

The Claude Desktop app reads one `claude_desktop_config.json` for its user, in
`.mcp.json`'s shape, so the same [`plan()`](#outrage.config.plan) writes it and only the path is
new. Where that is depends on the system - [`desktop_config_paths()`](#outrage.config.desktop_config_paths):

* macOS: `~/Library/Application Support/Claude`.
* Windows: `%APPDATA%\Claude` per the documentation, but the packaged
  (MSIX) build has been seen reading two other places instead, and a file
  written anywhere else is silently ignored: its own user-data folder,
  `%LOCALAPPDATA%\Claude-Data\claude_<id>`, and a copy of the roaming
  folder under its package,
  `%LOCALAPPDATA%\Packages\Claude_<id>\LocalCache\Roaming\Claude`.
  Which one a given install reads cannot be told from outside, so the entry
  is written to every one of these folders that exists
  ([`desktop_config_paths()`](#outrage.config.desktop_config_paths)), and removed from all of them.
* Anything else: `$XDG_CONFIG_HOME/Claude`, else `~/.config/Claude`.

Desktop has no project, so its one entry cannot name a project's store; the
default is the user-wide directory that already holds the home store
([`desktop_store_dir()`](#outrage.config.desktop_store_dir)). A root store there is `store.sqlite` beside
`home.sqlite`, a name chosen so that the two never alias.

The entry carries [`SERVER_MARKER`](#outrage.config.SERVER_MARKER), as Codex's does, so it is found again
under whatever name somebody has given it. A JSON object could be keyed by name
alone, as `.mcp.json` is, but this file is the user's for every server they
run, and renaming one there is an ordinary thing to do. [`plan()`](#outrage.config.plan) and
[`plan_removal()`](#outrage.config.plan_removal) look for the marker before the name.

### outrage.config.CLI_SCRIPT_NAME *= 'outrage'*

Console script for the command line, the other half of the pair. A caller
told which environment this server runs in wants it to run `outrage` there,
and there is no module fallback for this one: `python -m outrage` is the
*server*, so an installation without the script has no second spelling.

### outrage.config.CODEX_CONFIG_NAME *= PosixPath('.codex/config.toml')*

Codex's project scoped configuration, relative to the project root.

### outrage.config.CODEX_SERVERS_FIELD *= 'mcp_servers'*

The table holding Codex's servers.

### outrage.config.CURSOR_CONFIG_NAME *= PosixPath('.cursor/mcp.json')*

Cursor's project scoped configuration, relative to the project root. The
field inside it is [`SERVERS_FIELD`](#outrage.config.SERVERS_FIELD), the same as `.mcp.json`'s, which
is why there is a path here and nothing else.

### outrage.config.CURSOR_SCOPE *= 'project'*

What [`plan()`](#outrage.config.plan) is told a Cursor entry's scope is. It is still the
project's file rather than the user's; `.cursor/mcp.json` is just not the
project file *Claude Code* reads, so the report needs a label rather than a
different scope.

### outrage.config.CURSOR_SERVER_TYPE *= 'stdio'*

What Cursor's documentation requires beside `command` for a server it
launches itself. See the module docstring on why it is written out.

### outrage.config.DESKTOP_APP_DIR *= 'Claude'*

The app's folder name, and the start of its Windows package's folder name.

### outrage.config.DESKTOP_CONFIG_NAME *= 'claude_desktop_config.json'*

The Claude Desktop app's configuration file, in its folder.

### outrage.config.DESKTOP_SCOPE *= 'user'*

What [`plan()`](#outrage.config.plan) is told a Claude Desktop entry's scope is: the user's,
since the app reads one file for everything it runs.

### outrage.config.MARKER *= 'outrage-managed:mcp-server'*

What marks a server entry as outrage's, minus the `:vN`. Names the server
entry, not the client that reads it.

### outrage.config.MARKER_MATCH *= 'outrage-managed:mcp-server'*

What recognising an entry compares: [`MARKER`](#outrage.config.MARKER) without the version, so
an upgrade does not stop an entry being recognised. Unlike the hooks' match
in [`outrage.install`](install.md#module-outrage.install) it keeps the product name: other servers use the
same scheme (`divinatory-managed:mcp-server`) in files shared with this
one, Claude Desktop's and Codex's, and a match without the name claims their
entries. This marker has only ever been written under this name.

### outrage.config.PROJECT_CONFIG_NAME *= '.mcp.json'*

Project scoped configuration, committed with the project and read by clients
from the project root.

### outrage.config.SCOPES *= ('project', 'user')*

Where a configuration may be written, and the order of preference: the
project it is for, or the user who runs it.

### outrage.config.SCRIPT_NAME *= 'outrage-server'*

Console script installed by this package, and the fallback for when it is
absent. `python -m outrage` is equivalent, and works in an environment the
scripts directory of which is not where sys.executable lives.

### outrage.config.SERVERS_FIELD *= 'mcpServers'*

The key holding the servers, in both configuration files. The rest of
either file belongs to somebody else and is written back untouched.

### outrage.config.SERVER_MARKER *= 'outrage-managed:mcp-server:v1'*

The complete marker written as the first server argument.

### outrage.config.SERVER_NAME *= 'outrage'*

The name this server is registered under. Also the key that a re-run
replaces, which is what keeps unrelated servers in the file untouched.

### outrage.config.USER_CONFIG_NAME *= '.claude.json'*

User scoped configuration, in the home directory. Holds a great deal besides
MCP servers, which is why nothing here rewrites more of it than one key.

### *class* outrage.config.Change(path: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path), scope: [str](https://docs.python.org/3/builtins/stdtypes.html#str), name: [str](https://docs.python.org/3/builtins/stdtypes.html#str), action: [str](https://docs.python.org/3/builtins/stdtypes.html#str), entry: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)], previous: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)] | [None](https://docs.python.org/3/builtins/constants.html#None), refusals: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[Refusal](errors.md#outrage.errors.Refusal), ...] = ())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What writing the configuration would do, or did.

#### path *: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)*

#### scope *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

#### name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

#### action *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

What this change does to the entry: `created`, `updated` or
`unchanged` when one is being written, and `removed`, `absent` or
`refused` when one is being taken away.

#### entry *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]*

#### previous *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)] | [None](https://docs.python.org/3/builtins/constants.html#None)*

The entry being replaced or removed, when there was one.

#### refusals *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[Refusal](errors.md#outrage.errors.Refusal), ...]*

Every reason this entry will not be touched, not merely the first.

Empty unless [`action`](#outrage.config.Change.action) is `refused`, and then one per *reason*: an
entry carrying both a field and an option that outrage does not write
yields two, because fixing one of them leaves the run refused and a report
naming only the first sends somebody round twice.

#### *property* writes *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether applying this change touches the file at all.

Spelled as the set that *does* write rather than as everything bar
`unchanged`. A removal added `absent` and `refused`, both of
which leave the file alone, and a rule phrased as an exception would
have had them writing by default.

### *exception* outrage.config.ConfigError(code: [str](https://docs.python.org/3/builtins/stdtypes.html#str), \*\*details: [Any](https://docs.python.org/3/library/typing.html#typing.Any))

Bases: [`OutrageError`](errors.md#outrage.errors.OutrageError), [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

Raised when existing configuration cannot be safely updated.

### outrage.config.WRITING_ACTIONS *= frozenset({'created', 'removed', 'updated'})*

The actions that mean the file is written. The others -- `unchanged`,
`absent` and `refused` -- are answers rather than work.

### outrage.config.codex_config_path(project_dir: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [PathLike](https://docs.python.org/3/library/os.html#os.PathLike)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)] | [None](https://docs.python.org/3/builtins/constants.html#None) = None) → [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

Where a project's Codex configuration is, whether or not it exists yet.

### outrage.config.config_path(scope: [str](https://docs.python.org/3/builtins/stdtypes.html#str), project_dir: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [PathLike](https://docs.python.org/3/library/os.html#os.PathLike)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)] | [None](https://docs.python.org/3/builtins/constants.html#None) = None) → [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

Locate the configuration file for `scope`.

### outrage.config.cursor_config_path(project_dir: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [PathLike](https://docs.python.org/3/library/os.html#os.PathLike)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)] | [None](https://docs.python.org/3/builtins/constants.html#None) = None) → [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

Where a project's Cursor configuration is, whether or not it exists yet.

Cursor also reads `~/.cursor/mcp.json` for every project at once. That is
deliberately not here: `outrage init` sets up *a project*, and a server
entry naming one project's store directory is wrong in every other one.

### outrage.config.cursor_entry(entry: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]) → [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]

Add what Cursor needs to an entry [`server_entry()`](#outrage.config.server_entry) built.

Only [`CURSOR_SERVER_TYPE`](#outrage.config.CURSOR_SERVER_TYPE), and first, so the entry reads as the
documented shape rather than as Claude Code's with a field appended.
Kept a function rather than done at the call site because the reason is
worth having somewhere, and because a second Cursor-only field would
otherwise be a second edit in [`outrage.install`](install.md#module-outrage.install).

### outrage.config.default_store_dir(project_dir: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [PathLike](https://docs.python.org/3/library/os.html#os.PathLike)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)] | [None](https://docs.python.org/3/builtins/constants.html#None) = None) → [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

Where the store goes when the caller does not say.

### outrage.config.desktop_config_path(\*, platform: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None) = None, environ: [Mapping](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [str](https://docs.python.org/3/builtins/stdtypes.html#str)] | [None](https://docs.python.org/3/builtins/constants.html#None) = None, home: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None) = None) → [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

The most likely of [`desktop_config_paths()`](#outrage.config.desktop_config_paths).

### outrage.config.desktop_config_paths(\*, platform: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None) = None, environ: [Mapping](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [str](https://docs.python.org/3/builtins/stdtypes.html#str)] | [None](https://docs.python.org/3/builtins/constants.html#None) = None, home: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path) | [None](https://docs.python.org/3/builtins/constants.html#None) = None) → [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path), ...]

Every file the Claude Desktop app may read its configuration from, most likely first.

`platform`, `environ` and `home` default to this system's, and are
there to be given for another. Only Windows has more than one candidate:
those whose folder exists are returned, or when none does, the documented
one alone. The files themselves need not exist.

### outrage.config.desktop_store_dir() → [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

The store directory a Claude Desktop entry names when not told another.

The user-wide directory, the one holding the home store, because the app
belongs to no project.

### outrage.config.entry_refusals(entry: [Mapping](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]) → [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Refusal](errors.md#outrage.errors.Refusal)]

Everything on `entry` that outrage did not write, as refusals.

The question a removal has to ask: this command deletes the whole entry, so
anything on it that no run of `outrage config` could have produced is
about to be destroyed without being recoverable. Every reason is reported,
never just the first.

An option outrage *does* write -- a store directory, logging -- is not one
of these, whoever asked for it. It is still the only record of a choice, so
the caller prints the entry before removing it rather than refusing over it.

### outrage.config.is_server_marker(value: [Any](https://docs.python.org/3/library/typing.html#typing.Any)) → [bool](https://docs.python.org/3/builtins/functions.html#bool)

Whether `value` is an outrage server marker, of any version or name.

### outrage.config.known_fields() → [frozenset](https://docs.python.org/3/builtins/stdtypes.html#frozenset)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]

Every field this release can write onto a server entry, Cursor's included.

Derived like [`known_options()`](#outrage.config.known_options), and for the same question: a `env` or
a `cwd` on the entry is somebody else's and cannot be reconstructed from
anything outrage knows.

### outrage.config.known_options() → [frozenset](https://docs.python.org/3/builtins/stdtypes.html#frozenset)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]

Every command-line option this release can write onto a server entry.

**Derived from :func:\`server_entry\` rather than listed**, by building an
entry with every option asked for and taking it apart again. A list kept by
hand beside the function that emits them is a list that goes wrong the first
time somebody adds an option and does not think of it.

What it is for is deciding whether an entry carries something outrage did
not put there, so the direction it errs in matters: an option no release
writes any more falls *out* of this set and is therefore treated as
somebody else's, which is the safe way round. The mount options are exactly
that case.

### outrage.config.launch_command(executable: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [PathLike](https://docs.python.org/3/library/os.html#os.PathLike)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)] | [None](https://docs.python.org/3/builtins/constants.html#None) = None) → [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]

Build the absolute command that starts the server.

Prefers the console script beside the running interpreter, because it is
what an install provides and it names the environment unambiguously. Falls
back to `<python> -m outrage`, which is equivalent and cannot be missing: it
needs only the interpreter that is already running and the package that is
already imported.

### outrage.config.merge_entry(previous: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)] | [None](https://docs.python.org/3/builtins/constants.html#None), entry: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]) → [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]

Fold `entry` onto the entry already in the file, keeping what it omits.

An `outrage init` that is only asked to set a project up should not be
able to switch off logging somebody turned on, or drop the mounts they
configured - and before this it did exactly that, because
[`server_entry()`](#outrage.config.server_entry) builds an argument list from what the caller passed
and nothing else. A re-run with no flags therefore wrote an entry with no
mounts.

It is also what keeps an entry written before the mount table moved into
`mounts.toml` working: `server_entry` no longer builds a `--mount`,
so the ones already in the file are inherited by every re-run rather than
quietly dropped.

So: **an option the new entry does not mention is inherited from the old
one.** Options it does mention replace the old ones outright, all of them
at once, so a re-run naming one `--mount` does not accumulate the
previous three beside it. `command` always comes from the new entry -
the absolute path into this environment is the one thing `outrage config`
exists to correct.

**The same rule holds one level up, over the entry's own fields.** A JSON
entry is an object, and `command` and `args` are the only two fields
written here; a client's schema has others, and a user may have written
one. `env` and `cwd` are the ones that come up. So a field the new
entry does not carry is inherited too, and only the fields this function
was handed are replaced. Without that, every re-run rebuilt the object
from `command` and `args` alone and a hand-added `env` went with it -
the same failure as the dropped mounts, one level out, and the harder one
to notice because the arguments it left behind were all correct.

The new entry's fields keep their own order and the inherited ones follow,
so an entry written from scratch still reads as the shape its client
documents rather than as whatever order a previous version happened to use.

The consequence to know: **nothing can be removed by leaving it out.**
Dropping a mount, or an `env`, is an edit to the file. That is the right
way round for a command a user runs to repair a project rather than to
redefine it, and losing configuration silently is the failure that was
actually reported.

### outrage.config.mounts_in(args: [Sequence](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]) → [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]

The mount options an existing server entry still carries, if any.

Nothing migrates these: an entry that names mounts goes on working, and
they win over `mounts.toml` because the command line comes after the
file. But an entry and a file both describing a table, with only one of
them the place anybody thinks to look, is worth a sentence - so this is
what `outrage config` reports.

### outrage.config.plan(path: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path), scope: [str](https://docs.python.org/3/builtins/stdtypes.html#str), entry: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)], name: [str](https://docs.python.org/3/builtins/stdtypes.html#str) = SERVER_NAME) → [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[Change](#outrage.config.Change), [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)], [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)]

Work out what writing `entry` into `path` would change.

Returns the change, the merged configuration, and the file's original text,
so a caller can report before writing and write without reading twice.

### outrage.config.plan_codex(path: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path), entry: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)], name: [str](https://docs.python.org/3/builtins/stdtypes.html#str) = SERVER_NAME) → [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[Change](#outrage.config.Change), TOMLDocument, [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)]

Work out what writing `entry` into a Codex `config.toml` would change.

Returns the change, the edited document and the file's original text, the
shape [`plan()`](#outrage.config.plan) returns, so a caller previews and writes the same way.
`entry` should be built `marked`; the table it replaces is the one
carrying a marker, else the one called `name`.

The merge is [`merge_entry()`](#outrage.config.merge_entry)'s, so a re-run keeps an option the old
table had and this run does not mention. A marker is taken out of the old
arguments first: the new entry has its own at the front, and an old one
inherited behind the options could land after `--log` and be read as
its path.

### outrage.config.plan_codex_removal(path: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path), name: [str](https://docs.python.org/3/builtins/stdtypes.html#str) = SERVER_NAME) → [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[Change](#outrage.config.Change), TOMLDocument | [None](https://docs.python.org/3/builtins/constants.html#None), [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)]

Work out what taking the server's table out of a Codex `config.toml` would change.

The table removed is the one carrying a marker, else the one called
`name` -- the same search [`plan_codex()`](#outrage.config.plan_codex) makes, so the two cannot
disagree about which table is outrage's.

**A table holding anything besides \`\`command\`\` and \`\`args\`\` refuses.** Codex
writes its own keys into a server's table, a tool's approval mode among
them, and those are not outrage's to delete along with the entry. Like the
entry refusals, it is overridable: a caller who has read the table may mean
to drop the lot.

Nothing here raises, for the reason [`plan_removal()`](#outrage.config.plan_removal) gives. An empty
`mcp_servers` is left behind rather than pruned.

### outrage.config.plan_removal(path: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path), scope: [str](https://docs.python.org/3/builtins/stdtypes.html#str), name: [str](https://docs.python.org/3/builtins/stdtypes.html#str) = SERVER_NAME) → [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[Change](#outrage.config.Change), [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)] | [None](https://docs.python.org/3/builtins/constants.html#None), [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)]

Work out what taking `name`'s entry out of `path` would change.

An entry carrying the marker is the one taken, whatever its name, and
`name` only when none does: an unmarked file - every `.mcp.json` - is
keyed by name as it always was.

Returns what [`plan()`](#outrage.config.plan) returns, so a caller previews and writes the same
way, with `None` in place of the configuration when there is nothing to
write.

**Nothing here raises.** A file that will not parse is recorded as a
refusal, not thrown, because a caller removing several entries at once has
to be able to report every reason rather than stopping at the first one it
meets. That refusal is not overridable: rewriting one key of a file that
cannot be read is not something a flag can make safe.

The entry itself refuses when it carries anything outrage does not write --
[`entry_refusals()`](#outrage.config.entry_refusals) is the question -- and those refusals *are*
overridable, because they are about content a caller may knowingly discard.
The merged configuration is returned even then, so a forced run has
something to write and does not have to plan a second time.

Everything else in the file is left exactly as it was found, which is the
rule the whole module follows. The servers object stays behind when the
last entry leaves it: an empty one triggers nothing, and removing keys a
client put there is not this function's business.

### outrage.config.read_config(path: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)) → [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)], [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)]

Read a configuration file, returning its content and original text.

A file that exists but does not parse is an error rather than something to
overwrite. The user scoped file in particular holds a great deal of
unrelated state, and replacing it wholesale because one read failed would
do far more damage than declining to write.

### outrage.config.read_toml(path: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path)) → [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[TOMLDocument, [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)]

Read a TOML configuration file, returning the document and original text.

A file that does not parse is refused rather than replaced, for the reason
[`read_config()`](#outrage.config.read_config) gives: it holds settings this command did not write.

### outrage.config.script_command(script: [str](https://docs.python.org/3/builtins/stdtypes.html#str), executable: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [PathLike](https://docs.python.org/3/library/os.html#os.PathLike)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)] | [None](https://docs.python.org/3/builtins/constants.html#None) = None) → [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)] | [None](https://docs.python.org/3/builtins/constants.html#None)

The absolute command running `script` beside the given interpreter, or None.

A console script names the environment unambiguously, which is the whole
reason a path is reported rather than a bare name: a caller elsewhere runs
*this* installation rather than whatever the same word resolves to on their
PATH.

None rather than a guess when it is not there. Which fallback is right is a
property of the script -- the server has one and the command line has none
-- so the caller who knows that decides, and a report that cannot name a
command says so.

### outrage.config.server_entry(directory: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [PathLike](https://docs.python.org/3/library/os.html#os.PathLike)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)], command: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)] | [None](https://docs.python.org/3/builtins/constants.html#None) = None, \*, log: [Any](https://docs.python.org/3/library/typing.html#typing.Any) = None, log_content: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None) = None, no_info: [bool](https://docs.python.org/3/builtins/functions.html#bool) = False, no_remount: [bool](https://docs.python.org/3/builtins/functions.html#bool) = False, no_versioning: [bool](https://docs.python.org/3/builtins/functions.html#bool) = False, smart_search: [bool](https://docs.python.org/3/builtins/functions.html#bool) = False, marked: [bool](https://docs.python.org/3/builtins/functions.html#bool) = False) → [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]

Build the configuration entry for the stores in `directory`.

**One absolute path in the whole entry**, and it is the directory. A client
cannot be relied on to launch the server in the project working directory,
so a relative `--dir` would resolve against somewhere unpredictable and
quietly produce a second, empty store rather than an error. Everything else
is named relative to it, which is what lets a project be moved or checked
out elsewhere with only that one line to fix.

`log` adds `--log`: a path, or the `eventlog.DEFAULT` sentinel for the
file beside the store. Logging is off unless it is asked for here, and it is
asked for here rather than by hand because an entry edited by hand is the
failure this module exists to prevent.

**The mounts are not here.** A flat run of `--mount ref=reference.sqlite`
strings in this array would make a client's JSON the place a mount table is
maintained, and hand-editing it the supported way to change one. They live
in `mounts.toml` in the store directory instead -
[`outrage.mountfile`](mountfile.md#module-outrage.mountfile) - which is what leaves `--dir` as the only thing
this entry has to carry. **An entry already naming mounts
keeps them**: [`merge_entry()`](#outrage.config.merge_entry) inherits what a new entry does not
mention, and they still win, since the command line comes after the file.
Nothing migrates that automatically, deliberately; `outrage config` says
they are there.

`no_info` adds `--no-info`, withholding the tool that reports the
server's environment and stores. Written here for the same reason `--log`
is: it belongs to the launch, and a client's JSON edited by hand is the
failure this module exists to prevent. Being valueless makes no difference
to [`merge_entry()`](#outrage.config.merge_entry) -- it inherits by flag, so a re-run that does not
mention it keeps it.

`no_remount` adds `--no-remount`, withholding the tools that change the
mounts while the server runs. Same shape, same reason, and it is the one
place the decision can be recorded: those tools are the server's, so there
is no command line run to pass a flag to.

`no_versioning` adds `--no-versioning`, so the server keeps no earlier
versions. Written here rather than left to a hand edit for the reason the
others are, and because [`merge_entry()`](#outrage.config.merge_entry) keeps an option it does not
recognise but has no way to *write* one `init` was asked for.

`smart_search` adds `--smart-search`, offering the tool that sends
document text to a model. The one option here that turns something *on*,
since sending a store's content off the machine is not a default; recorded
here for the reason the others are.

`marked` puts [`SERVER_MARKER`](#outrage.config.SERVER_MARKER) ahead of every option, which is what
the Codex entry needs to be recognised by a later run. See the module
docstring on why it goes first.

### outrage.config.split_args(args: [Sequence](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]) → [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]]]

Take an argument list apart into `(flag, values)` pairs, in order.

A flag is any token beginning with `-`; its values are the tokens up to
the next flag. That rule is deliberately about *shape* rather than about a
list of known options: an argument this release has never heard of - added
by hand, or by a newer one - comes apart the same way and can be put back
unchanged. A leading token that is not a flag is paired with the empty
string, so nothing is dropped by a list that does not start with one.

### outrage.config.write_config(path: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path), config: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)], original: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None) = None) → [None](https://docs.python.org/3/builtins/constants.html#None)

Write `config` to `path`, replacing it atomically.

Written to a temporary file in the same directory and moved into place, so
an interrupted write cannot truncate a file holding configuration this
command did not create. Indentation and permissions follow the existing
file where there is one: the point is to change one key, and a wholesale
reformat or a loosened mode is a change nobody asked for.

### outrage.config.write_toml(path: [Path](https://docs.python.org/3/library/pathlib.html#pathlib.Path), document: TOMLDocument, original: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None) = None) → [None](https://docs.python.org/3/builtins/constants.html#None)

Write `document` to `path`, atomically and keeping its permissions.

The one normalisation is the end of the file: a table added last would
otherwise leave a blank line there that the file did not have.
