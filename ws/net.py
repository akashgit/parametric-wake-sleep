"""B: a small frozen MLP. Its weights live only in the server's memory."""
import numpy as np


class MLP:
    def __init__(self, sizes, seed, bias_scale=0.1):
        rng = np.random.default_rng(seed)
        self.sizes = list(sizes)
        self.W = [rng.normal(0, 1 / np.sqrt(m), (m, n)) for m, n in zip(sizes[:-1], sizes[1:])]
        self.b = [rng.normal(0, bias_scale, n) for n in sizes[1:]]

    def forward(self, v, inject_layer=0):
        """Run B from `inject_layer` onward.

        inject_layer=0 -> v is the input vector.
        inject_layer=k -> v replaces the (post-tanh) activation of hidden layer k.
        Returns (logits, hiddens), where hiddens are the activations of the layers after the injection point.
        """
        h = np.atleast_2d(np.asarray(v, dtype=float))
        hiddens = []
        last = len(self.W) - 1
        for i in range(inject_layer, len(self.W)):
            z = h @ self.W[i] + self.b[i]
            if i == last:
                return z, hiddens
            h = np.tanh(z)
            hiddens.append(h)

    def dump(self, path):
        np.savez(path, sizes=np.array(self.sizes),
                 **{f"W{i}": w for i, w in enumerate(self.W)},
                 **{f"b{i}": b for i, b in enumerate(self.b)})
