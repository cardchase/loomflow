# Sandbox for new tools

Try out a tool here before it becomes part of Loomflow. [Building tools](../../docs/building-tools.md) explains how to write one.

1. Write a class in any Python file in this folder. It inherits from `app.tools.base.BaseNode`, like `new_tool.py`.
2. Start Loomflow and open `/sandbox`, for example http://localhost:8000/sandbox. Your tool is in the tool panel, under Sandbox.
3. Put it on the canvas, connect some data and run it. Changes to the file are picked up without a restart. Reload the page if you changed its settings.
4. When it works, [add it to Loomflow](../../docs/building-tools.md#add-it-to-loomflow).

A file with an error is left out, and the reason is in the engine's log.
