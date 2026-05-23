"""Illustrative conversion multipliers — replace with experiment results from `mid` store."""

from __future__ import annotations

from ...schemas.gtm import PricingTestPreviewResponse, PricingVariant

_VARIANT_CONVERSION: dict[PricingVariant, float] = {
    PricingVariant.control: 0.15,
    PricingVariant.variant_a: 0.20,
    PricingVariant.variant_b: 0.18,
    PricingVariant.variant_c: 0.22,
}


class PricingImpactEngine:
    """Implements :class:`~app.gtm.contracts.PricingPreviewCalculator`."""

    def calculate(
        self,
        variant: PricingVariant,
        baseline_customers: int,
        baseline_mrr: float,
        baseline_conversion_rate: float,
    ) -> PricingTestPreviewResponse:
        conv = _VARIANT_CONVERSION[variant]
        if baseline_conversion_rate <= 0:
            baseline_conversion_rate = 0.15

        ratio = conv / baseline_conversion_rate
        est_customers = max(1, int(baseline_customers * ratio))
        est_mrr = round(baseline_mrr * ratio, 2)

        if ratio > 1.01:
            note = f"~{int((ratio - 1) * 100)}% lift vs baseline conversion (illustrative)."
        elif ratio < 0.99:
            note = f"~{int((1 - ratio) * 100)}% below baseline (illustrative)."
        else:
            note = "Same as baseline conversion (control)."

        return PricingTestPreviewResponse(
            variant=variant,
            estimated_conversion_rate=conv,
            estimated_customers=est_customers,
            estimated_mrr=est_mrr,
            revenue_change_note=note,
        )
