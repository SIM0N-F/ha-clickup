<img src="custom_components/clickup/brand/icon.png" alt="" width="96">

# ClickUp for Home Assistant

[Version française](README.fr.md)

Your ClickUp lists as native Home Assistant to-do lists, on your dashboards, in your automations and with your voice assistant.

> Unofficial community project. It is not made, endorsed or supported by ClickUp or Home Assistant.

## Features

- One `todo` entity per ClickUp list
- Tick, untick, add and rename tasks, change their due date or description: everything is sent to ClickUp
- Changes made in ClickUp show up within about a minute
- Follow a whole space: its new lists show up by themselves within about 5 minutes
- Subtasks are shown as `Task › Subtask`. Add an item named `Task › New step` to create a subtask
- A task ticked in Home Assistant stays visible for 24 hours, so you can undo it
- Works with the free ClickUp plan
- English and French
- Its own dashboard card, with subtasks that fold

## Installation

Requires Home Assistant 2026.3 or later.

1. In Home Assistant, open HACS (or the Marketplace), then ⋮ > Custom repositories.
2. Paste `https://github.com/SIM0N-F/ha-clickup` and choose the type **Integration**.
3. Download **ClickUp**, then restart Home Assistant.

## Setup

1. In ClickUp: avatar > **Settings** > **Apps** > **API Token** > **Generate**, then copy the token (it starts with `pk_`).
2. In Home Assistant: **Settings** > **Devices & services** > **Add integration** > **ClickUp**.
3. Paste the token, then choose whole spaces, single lists, or both.

Use **Configure** on the integration to change this choice later.

The token gives access to your whole ClickUp account. It is stored only in your Home Assistant and sent only to ClickUp. Never post it in an issue.

## Dashboard card

<img src="docs/card.png" alt="The ClickUp tasks card: tasks with folded subtasks, and completed tasks at the bottom" width="380">

The standard Home Assistant to-do card works. The integration also brings its own card, where subtasks fold and completed tasks stay out of the way. There is nothing else to install: edit a dashboard, add a card and look for **ClickUp tasks**.

```yaml
type: custom:clickup-tasks-card
entity: todo.clickup_shopping
title: Shopping # optional
```

If the card is not in the list after an update, reload the page completely.

## Good to know

- **Deleting tasks is not possible from Home Assistant, on purpose.** "Remove completed items" would erase them in ClickUp too.
- Ticking a task gives it the closed status of its list. Unticking it gives it back the first open status.
- Tasks already closed in ClickUp are not shown.
- ClickUp allows 100 requests a minute on most plans. With more than 40 lists, updates are spaced out.

## Example

```yaml
actions:
  - action: todo.add_item
    target:
      entity_id: todo.clickup_shopping
    data:
      item: Dishwasher tablets
```

## Development

```
pip install -r requirements_test.txt
pytest
```

Bug reports and pull requests are welcome in [Issues](https://github.com/SIM0N-F/ha-clickup/issues).

## License

[MIT](LICENSE). ClickUp is a trademark of its owner.
