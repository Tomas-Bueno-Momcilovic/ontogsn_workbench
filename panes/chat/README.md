# Chat Pane

Minimal chat UI that connects **OntoGSN** to **OpenRouter** for asking questions about the currently loaded assurance-case graph.

![Screenshot of the Chat pane.](image.png)

## What it does
- Keeps your OpenRouter API key in `sessionStorage` (this browser tab only, as `ontogsn.chat.openrouter_api_key`) and the chosen model in `localStorage` (`ontogsn.chat.openrouter_model`)
- Uses the model `openai/gpt-4o-mini` when the model field is empty. The field takes any model id of OpenRouter
- Builds a small KG-aware context using SPARQL (`read_chatContext.sparql` + `read_chatNeighborhood.sparql` in `data/queries/`)
- Sends a non-streaming chat completion request to OpenRouter and renders the reply. The client is `core/openrouter.js`

The pane needs a network and an API key. Without a key, it sends nothing.

## Events
- Listens: `left:tab` (focus input when activated)

## Files
- `chat.html` — UI layout
- `chat.css` — basic styling
- `chat.js` — context gathering + OpenRouter call + lifecycle

## Pane lifecycle
Exports PaneManager hooks:
- `mount({ root, bus, queries })`
- `resume({ root })`
- `suspend()`
- `unmount()`
