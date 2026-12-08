# Terminal Pane

Lightweight command-line UI for running common OntoGSN SPARQL queries and triggering app actions. Includes history, autocomplete, and a scrollable output log.

![Screenshot of the Terminal pane: the output of the commands "help" and "list modules", and the input line with the prompt "ontogsn>".](image.png)

## What it does
- Executes built-in commands and prints results: `help`, `clear`, `history`, `read all goals`, `read all solutions`, `read all nodes`, `list modules`
- Runs SPARQL from a repo path (`run path ...`) or inline text (`run ...`)
- Opens docs in the Document pane via `open doc ...`
- Persists command history in `localStorage` (`ontogsn.terminal.history`) and trims output to a safe limit

The Playground of the OntoGSN website has no terminal pane.

## Key bindings
- Enter run · ↑/↓ history · Tab complete · Esc clear input · Ctrl+L clear output

## Integration
- Focuses the input when its tab opens (`left:tab`). No other pane sends commands to the terminal

## Exports
- Pane lifecycle: `mount`, `resume`, `suspend`, `unmount`
