import torch
a = torch.load("blk_v5.pt"); b = torch.load("blk_v7.pt")
for l in range(24):
    d5 = a[l]["down"][:, 48:]; d7 = b[l]["down"][:, 48:]
    same_g = torch.equal(a[l]["gate"], b[l]["gate"]) and torch.equal(a[l]["down"][:, :48], b[l]["down"][:, :48])
    print(f"L{l:2d} mem down col norms v5 {d5.norm(dim=0).mean():.3f}  update {(d7 - d5).norm(dim=0).mean():.3f} max {(d7 - d5).norm(dim=0).max():.3f}  rest unchanged {same_g}")
