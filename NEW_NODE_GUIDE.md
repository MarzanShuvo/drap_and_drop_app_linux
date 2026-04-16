# How To Add A New Node

Use this checklist to add your own node in this project.

## 1) Create a node file

Create a new file inside nodes/, for example:

- nodes/my_effect_node.py

You can start by copying:

- nodes/custom_node_template.py

Then rename the class and metadata:

- class name: MyEffectNode
- type_name: my_effect
- display_name: My Effect

## 2) Define parameters (optional)

Inside __init__, set default values in self.params.

Use get_parameter_specs to show controls in the right panel:

- text: ParameterSpec("key", "text", "Label")
- int: ParameterSpec("key", "int", "Label", minimum=0, maximum=100, step=1)
- float: ParameterSpec("key", "float", "Label", minimum=0.0, maximum=1.0, step=0.1)

## 3) Implement node logic

Implement:

- validate(self, input_image): check input or parameter constraints
- process(self, input_image): return output image (numpy array)

Use NodeExecutionError for user-facing errors.

## 4) Register the node in UI

Edit ui/main_window.py:

1. Import your class near other node imports.
2. Add an entry in NODE_TYPES.

Example:

from nodes.my_effect_node import MyEffectNode

NODE_TYPES = {
    ...
    "My Effect": MyEffectNode,
}

After this, your node appears in the left toolbox.

## 5) Test quickly

1. Start app with ./run.sh
2. Add your node from toolbox
3. Connect: Load Image -> My Effect -> Preview
4. Change parameters in right panel
5. Click Run Graph

## 6) Good practices

- Keep one input and one output image for MVP compatibility
- Use clear display_name and concise error messages
- Convert to grayscale only if your algorithm requires it
- Keep heavy operations optional and parameterized
