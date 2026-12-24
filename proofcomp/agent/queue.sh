#!/bin/sh
# Step-0 queue: remaining C-full runs (<=3 at a time) and C0 chunked runs (sequential).
cd "$(dirname "$0")/.."
for t in MeasureTheory_Measure_TotalVariation_Defs Analysis_SpecialFunctions_FrullaniIntegral; do
  while [ "$(pgrep -f 'run_full.sh' | wc -l)" -ge 6 ]; do sleep 60; done   # 2 processes per run
  nohup agent/run_full.sh $t full1 > /tmp/pc/full1_$t.out 2>&1 &
  sleep 5
done
while pgrep -f "chunked.py Algebra_ContinuedFractions_Euler" > /dev/null; do sleep 60; done
for t in Dynamics_HittingTime MeasureTheory_Measure_TotalVariation_Defs Analysis_Polynomial_Sturm Analysis_SpecialFunctions_FrullaniIntegral; do
  (cd agent && python3 chunked.py $t c0 > /tmp/pc/c0_$t.out 2>&1)
done
