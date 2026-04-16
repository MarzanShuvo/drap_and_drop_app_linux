# Visual Drag-and-Drop Image Processing MVP

Desktop MVP built with Python, PySide6, and OpenCV.

## Features in V1

- Node editor canvas in the center (movable nodes)
- Left toolbox to add nodes (drag-and-drop or double-click)
- Visual node connections (hold `Shift` and drag from source node to target node)
- Right parameter panel for selected node
- Bottom preview and execution log panel
- Graph execution in topological order
- Save output image using `Save` node (on graph execute)
- Optional quick save of selected node output with `Save Preview As...`

## Implemented Nodes

- Load Image
- Grayscale
- Blur
- Threshold
- Canny
- Preview
- Save
- barcode detection

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

If your shell exports ROS/CUDA/system Qt libraries in `LD_LIBRARY_PATH`, use the safe launcher below (recommended on Linux):

```bash
chmod +x run.sh
./run.sh
```

## Basic Usage

1. Drag nodes from the left toolbox onto the center canvas.
2. Connect nodes: hold `Shift`, drag from source node to target node.
3. Select a node to edit parameters in the right panel.
4. Click `Run Graph`.
5. Add a `Preview` node to inspect output.
6. Add a `Save` node and set `output_path` to save image during execution.

## Minimum Workflows Verified by Design

- `Load Image -> Grayscale -> Blur -> Threshold -> Canny -> Preview`
- `Load Image -> Save`

## Notes

- Each node supports one input and one output image stream for MVP simplicity.
- Invalid connections are prevented (self-link, duplicate, second input, cycle).
- If graph execution errors occur, messages appear in the log panel.

## Create Your Own Node

- Guide: NEW_NODE_GUIDE.md
- Starter template: nodes/custom_node_template.py
