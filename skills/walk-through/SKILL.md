---
name: walk-through
description: Walk through a list of items one at a time for review and action. Use when the user asks to go through recommendations, issues, tasks, or findings one at a time, deciding on each.
allowed-tools: Read, TaskCreate, TaskUpdate
---

Take one item at a time, and act on it only after the user chooses. With no list to take, ask for one.

If TaskCreate and TaskUpdate are available, create a task for each item before the first one, and mark each completed as you go. Note in a skipped task's description that it was skipped.

For each item, show its position (e.g., "Item 3 of 7"), its details and your recommendation. Then offer these options in this order:

1. **fix** - make the change now
2. **skip** - move on without action
3. **stop** - end the walk-through

Offer them with the session's tool for choosing with buttons, such as `AskUserQuestion` or a decision card, after showing the item. If the tool returns the choice, act on it right away. If there is no such tool, or it returns an empty answer, list the options as text and end your turn. A decision card also ends your turn.

If the user asks a question instead of choosing, answer it, then offer the options again.

Act on the choice:

- **fix**: make that item's change, say what changed, and present the next item
- **skip**: say "Skipped item N", then present the next item
- **stop**: mark the unreviewed items' tasks `deleted`, and summarize what was reviewed and changed

After the last item, give the same summary and end there.
