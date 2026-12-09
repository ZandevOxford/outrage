# Outrage

A simple RAG (Retrieval-Augmented Generation) system for LLMs, designed to just
work with minimal setup, and provide a memory that interoperates between
coding harnesses such as Claude Code, Codex, Cursor, and Copilot CLI.

## Features

* Simple to get started with - built in initialisation configures everything.
* Hierarchical key based store of data and arbitrary metadata.
* Search by exact text, by metadata, or optionally by meaning with a small
  classification model that screens title, keywords, summary, contents and
  body in turn. Search by meaning is experimental.
* Multiple data stores including parquet based stores for large-scale reference
  material, and an experimental PostgreSQL store shared by several devices.
* Explicit support for command-line coding agents: Claude Code, OpenAI Codex
  CLI, Cursor Agent, and GitHub Copilot CLI.
* Command line tools for manipulating the data stores.

## Getting started

Set up a 3.12 or later Python environment, then:

`pip install "outrage[all]"`

To set up a project to use Outrage, change directory to the root of the project
and run:

`outrage init`

And that's it. That will set up the MCP server, tools, skills, agents and hooks
such that when you run your LLM harness the agent will use the Outrage store
as a memory. [Getting started](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/guides/getting-started.md)
has more.

To use Outrage from the Claude Desktop app as well, run:

`outrage desktop`

This registers the MCP server in the app's configuration, using the
user-wide store in `~/.outrage`, and `outrage desktop --remove` takes it out
again. Restart the app afterwards. It installs no skills: the app keeps
those in your account, not on disk.

## Guides

* [Getting started](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/guides/getting-started.md)
* [Setting up projects](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/guides/setting-up-projects.md)
* [Mounting data stores](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/guides/mounting-data-stores.md)
* [Importing documents](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/guides/importing-documents.md)
* [Export and backup](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/guides/export-and-backup.md)
* [Parquet stores](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/guides/parquet-stores.md)
* [Postgres](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/guides/postgres.md) - experimental.
* [Smart search](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/guides/smart-search.md) - experimental.

## Documentation

All of it is in `src/outrage/documents`, a documentation tree written to be read
*through the store*: it ships in the wheel, and the MCP server mounts it
read-only at the `outrage` key, so a session reads the manual with the same
tools it reads everything else with. It is ordinary markdown as well, so the
links here work too.

* **[the documents](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/readme.md)** - the top of that tree,
  and where to start. The guides, keys, the command line, the tools and the
  conventions all hang off it.
* **[the command line](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/cli.md)** and
  **[the MCP tools](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/tools.md)** - the reference for each
  front end.
* **[the design](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/design.md)** - why Outrage is built the
  way it is.
* **[development](https://github.com/ZandevOxford/outrage/blob/main/src/outrage/documents/development.md)** - the development
  environment, for working on Outrage itself.
