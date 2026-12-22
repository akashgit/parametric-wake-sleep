# Diagnostic only: zero the MLP output of one layer so that hidden_states after that layer == the MLP input.
LAYER = 22
def edit(model):
    model.model.layers[LAYER].mlp.down_proj.weight.zero_()
