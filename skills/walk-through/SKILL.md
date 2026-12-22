---
name: walk-through
description: Walk through a list of items one at a time for review and action. Use when you have a list of recommendations, issues, tasks, or findings that need individual review and decision-making.
allowed-tools: Read, TaskCreate, TaskUpdate
---

# Walk-Through Skill

Help the user work through a list of items (recommendations, issues, tasks, etc.) one at a time in an **interactive review session**.

## Core Principle: Interactive Discussion

**This is a collaborative, turn-by-turn process.** The entire purpose is to have an interactive discussion about each item where the user guides what happens. You present ONE item, wait for the user's decision, act on it, then repeat.

## How It Works

1. If the user provides arguments, use them as context for what to walk through
2. If no arguments provided, look at the recent conversation context for a list of items (e.g., PR review findings, recommendations, TODO items, issues)

## Process

If TaskCreate and TaskUpdate are available, first create a task for each item in the list. Mark each one completed as you go, and note in a skipped task's description that it was skipped.

Then, for each item in the list:

### Step 1: Present the Item
Show the item's position in the list (e.g., "Item 3 of 7"), title/summary, and full details clearly.

### Step 2: Provide Your Recommendation
Give a clear recommendation on what action to take (fix it, skip it, needs discussion, etc.)

### Step 3: Show Options and STOP

Offer four options in this order, marking the one you recommend:

1. **fix** - Implement the fix/change now
2. **skip** - Move to the next item without action
3. **discuss** - Get more details or discuss alternatives
4. **stop** - End the walk-through session

Use whatever tool the session has for asking the user to choose with buttons, such as `AskUserQuestion` or a decision card. If it has none, list the options as plain text and ask the user to type one. Show the item's details before asking.

Do nothing more with the item until the user has chosen. A posted card or a plain-text menu is the end of your turn. A tool that waits returns the choice directly. An empty or missing answer is not a choice.

### Step 4: Take Action Based on Response

When you receive the user's choice (for typed answers, accept variations like "1", "fix it" or "f"):

- **fix**: Acknowledge, implement the change, confirm completion, then present the next item
- **skip**: Acknowledge and present the next item
- **discuss**: Acknowledge, provide more context, answer questions, then re-show options
- **stop**: Acknowledge, then end the session with a summary of what was reviewed and completed

After the last item, give the same summary.
