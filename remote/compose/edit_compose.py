import runpy
D = runpy.run_path("/home/USER/wsp/compose/edit_repD.py")["edit"]
R1 = runpy.run_path("/home/USER/wsp/compose/edit_run1.py")["edit"]
def edit(model):
    D(model)    # projections on residual-writing matrices (layers 11-22), embeddings/head untouched
    R1(model)   # untie + embedding/head row edits (thinking re-enable + loop-exit row)
