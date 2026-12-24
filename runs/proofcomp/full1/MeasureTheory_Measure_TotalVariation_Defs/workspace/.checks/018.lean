module

public import Mathlib.MeasureTheory.VectorMeasure.TotalVariation

import Mathlib.MeasureTheory.Measure.Sub
import Mathlib.MeasureTheory.VectorMeasure.Variation.Basic

open scoped ENNReal

namespace MeasureTheory

variable {𝓧 : Type*} {m𝓧 : MeasurableSpace 𝓧} {μ ν ξ : Measure 𝓧}

#print VectorMeasure.etvDist

example [IsFiniteMeasure μ] [IsFiniteMeasure ν] :
    VectorMeasure.etvDist μ.toSignedMeasure ν.toSignedMeasure < ∞ := by exact?

example [IsFiniteMeasure μ] (h : ν ≤ μ) (s : Set 𝓧) (hs : MeasurableSet s) :
    (μ - ν).real s = μ.real s - ν.real s := by exact?

example [IsFiniteMeasure μ] [IsFiniteMeasure ν] (h : ν ≤ μ) :
    VectorMeasure.etvDist μ.toSignedMeasure ν.toSignedMeasure =
    VectorMeasure.etvDist (μ - ν).toSignedMeasure 0 := by exact?

example : False := by exact?

end MeasureTheory
