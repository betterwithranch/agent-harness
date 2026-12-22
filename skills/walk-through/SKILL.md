---
name: walk-through
description: Walk through a list of items one at a time for review and action. Use when you have a list of recommendations, issues, tasks, or findings that need individual review and decision-making.
allowed-tools: Read, TaskCreate, TaskUpdate
---

Take one item per turn, and act on it only after the user chooses.

If TaskCreate and TaskUpdate are available, create a task for each item before the first one, and mark each completed as you go. Note in a skipped task's description that it was skipped.

For each item, show its position (e.g., "Item 3 of 7"), its details and your recommendation. Then offer these options in this order:

1. **fix** - make the change now
2. **skip** - move on without action
3. **discuss** - more detail or alternatives
4. **stop** - end the walk-through

Offer them with the session's tool for choosing with buttons, such as `AskUserQuestion` or a decision card, after showing the item. Without one, list them as text. A card or a text menu ends your turn. An empty or missing answer is not a choice.

Acknowledge the user's choice, then:

- **fix**: make that item's change, confirm it, and present the next item
- **skip**: present the next item
- **discuss**: answer, then offer the options again
- **stop**: summarize what was reviewed and changed

Give the same summary after the last item.
