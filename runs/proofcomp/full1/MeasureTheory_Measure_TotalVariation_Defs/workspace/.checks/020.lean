module

public import Mathlib.MeasureTheory.VectorMeasure.TotalVariation

import Mathlib.MeasureTheory.Measure.Sub
import Mathlib.MeasureTheory.VectorMeasure.Variation.Basic

open scoped ENNReal

namespace MeasureTheory

variable {𝓧 : Type*} {m𝓧 : MeasurableSpace 𝓧} {μ ν ξ : Measure 𝓧}

example [IsFiniteMeasure μ] [IsFiniteMeasure ν] (h : ν ≤ μ) :
    (μ - ν).toSignedMeasure = μ.toSignedMeasure - ν.toSignedMeasure := by exact?

example [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    (μ + ν).toSignedMeasure = μ.toSignedMeasure + ν.toSignedMeasure := by exact?

example [IsFiniteMeasure μ] (h : ν ≤ μ) : μ - ν + ν = μ := by exact?

example [IsFiniteMeasure μ] [IsFiniteMeasure ν] (h : ν ≤ μ) :
    (μ.toSignedMeasure - ν.toSignedMeasure).variation Set.univ = (μ - ν) Set.univ := by
  simp?

end MeasureTheory
