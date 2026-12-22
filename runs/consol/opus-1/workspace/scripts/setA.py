open("build_layers.txt", "w").write("4,8,10,12")
open("build_out.txt", "w").write("A_vectors.npz")
exec(open("/home/USER/wsp/opagent/scripts_build_A.py").read())
