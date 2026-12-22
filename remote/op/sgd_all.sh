for K in 10 100 1000; do
  ../.venv/bin/python sgd_op.py $K /home/USER/wsp/op/sgd_k$K 2>&1 | tail -1
  ../.venv/bin/python op_eval.py sgd_k$K res_sgd_k$K.json 2>/dev/null | grep acc
  ../.venv/bin/python op_eval.py sgd_k$K res_sgd_k${K}_plus.json --plus 2>/dev/null | grep acc
done
../.venv/bin/python sgd_op.py 1000 /home/USER/wsp/op/sgdemb_k1000 --emb-only 2>&1 | tail -1
../.venv/bin/python op_eval.py sgdemb_k1000 res_sgdemb_k1000.json 2>/dev/null | grep acc
../.venv/bin/python op_eval.py sgdemb_k1000 res_sgdemb_k1000_plus.json --plus 2>/dev/null | grep acc
echo SGD_DONE
