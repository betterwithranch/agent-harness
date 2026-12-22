---
name: walk-through
description: Walk through a list of items one at a time for review and action. Use when you have a list of recommendations, issues, tasks, or findings that need individual review and decision-making.
allowed-tools: Read, TaskCreate, TaskUpdate
---

# Walk-Through Skill

Help the user work through a list of items (recommendations, issues, tasks, etc.) one at a time in an **interactive review session**.

## Core Principle: Interactive Discussion

**This is a collaborative, turn-by-turn process.** The entire purpose is to have an interactive discussion about each item where the user guides what happens. You present ONE item, wait for the user's decision, act on it, then repeat.

**NEVER:**
- Present multiple items at once
- Take action on an item before the user decides
- Assume what the user wants to do

**ALWAYS:**
- Present exactly ONE item
- Offer the options with buttons when the session can
- Stop and wait for the user's response
- Act only after receiving user's decision

## When to Use This Skill

- After a code review that produced multiple findings
- When processing a list of recommendations or suggestions
- Walking through TODO items or issues one by one
- Any scenario where items need individual review and action

## How It Works

1. If the user provides arguments, use them as context for what to walk through
2. If no arguments provided, look at the recent conversation context for a list of items (e.g., PR review findings, recommendations, TODO items, issues)

## Process

For each item in the list:

### Step 1: Present the Item
Show the item's position in the list (e.g., "Item 3 of 7"), title/summary, and full details clearly.

### Step 2: Provide Your Recommendation
Give a clear recommendation on what action to take (fix it, skip it, needs discussion, etc.)

### Step 3: Show Options and STOP

Offer four options, marking the one you recommend:

- **fix** - Implement the fix/change now
- **skip** - Move to the next item without action
- **discuss** - Get more details or discuss alternatives
- **stop** - End the walk-through session

Use whatever tool the session has for asking the user to choose with buttons, such as `AskUserQuestion` or a decision card. If it has none, list the options as plain text and ask the user to type one. Show the item's details before asking.

**⚠️ CRITICAL: do nothing more with the item until the user has chosen.** A posted card or a plain-text menu is the end of your turn. A tool that waits returns the choice directly. An empty or missing answer is not a choice.

### Step 4: Take Action Based on Response

When you receive the user's choice (for typed answers, accept variations like "1", "fix it" or "f"):

**CRITICAL**: First output a brief acknowledgment (e.g., "Got it, fixing..." or "Skipping to next item...") before taking any action.

- **fix**: Acknowledge, implement the change, confirm completion, then present the next item
- **skip**: Acknowledge and present the next item
- **discuss**: Acknowledge, provide more context, answer questions, then re-show options
- **stop**: Acknowledge, then end the session with a summary of what was reviewed and completed

After the last item, give the same summary.

### Step 5: Track Progress
If TaskCreate and TaskUpdate are available, create a task for each item at the start and mark each one completed as you go. Note in a skipped task's description that it was skipped.
