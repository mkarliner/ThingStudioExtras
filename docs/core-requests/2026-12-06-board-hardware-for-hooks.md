# Board hardware for board-specific custom nodes

**Type: docs** (items 1 and 2) and **core** (items 3 and 4). Not filed yet.

## What we were trying to do

Write `camera snapshot` (`esp32-cam` set), a node that only works on a board with a camera wired to fixed pins. Its
compile hook has to know the board and its camera pins, and refuse other boards.

## What the user guide says

*Writing custom nodes*:

- "Compile time": `ctx["target"]` is "the board/processor being compiled for, or `None`."
- "The descriptor", `target` property kind: a dict of `boardId`, `boardName`, `processorId`, `processorName`,
  `label`, `capabilities`.
- "The descriptor", `requires`: capabilities are `wifi`, `ble`, `espnow`, `pio`.
- "The behavior": setup code is "ordinary Python"; *Node conventions*, "Errors": a runtime error is "attributed to
  your node".

## What happened

```
node dist-cli/thingstudio-compile.mjs --board board:ai-thinker-esp32-cam --custom-nodes <probe> f.flow.json
warning: probe/probe (node p): TARGET={'boardId': 'ai-thinker-esp32-cam', 'processorId': 'esp32', 'processorName': 'ESP32', 'label': 'AI Thinker ESP32-CAM (ESP32)', 'boardName': 'AI Thinker ESP32-CAM', 'capabilities': ['ble', 'espnow', 'wifi']}
```

1. `boardId` is `ai-thinker-esp32-cam`, while `--board` and `--list-boards` use `board:ai-thinker-esp32-cam`. The
   guide doesn't say which form a hook sees, or what `boardId` is for a `processor:` target.
2. The guide doesn't say what happens when a node's setup code raises: whether it's reported against the node, and
   whether the rest of the flow runs. (The generated code from `--out` runs setup as the flow loads, so the node
   starts its camera in `run` instead.)
3. The target carries no pins. The hook has to repeat the board definition's `CAM_*` pins in its own table, which can
   drift from the definition.
4. No capability says "has a camera", so `requires` can't keep the node off other boards; the hook does it.

## What we need

1. The guide stating `boardId`'s form (without `board:`) and its value for a processor target.
2. The guide stating what an error in setup does.
3. The board definition's labelled pins in `ctx["target"]` (for example `labelledPins`, as `--board-info` prints
   them), so a hook can take `CAM_D0` and friends from the board.
4. A `camera` capability on boards with a camera, so a camera node can use `requires`.
