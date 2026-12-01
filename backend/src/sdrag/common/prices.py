"""On-demand list prices, used for the cost estimate in the logs.

Prices are in USD per 1 million tokens, as (input, output). They are for
ap-southeast-2, from the AWS Price List API on 2026-11-14 (the same table as in
eval/run_retrieval.py). This is only an estimate: the real bill is in AWS Billing.
The tokens are logged too."""

PRICES = {
    "zai.glm-4.7": (0.62, 2.27),
    "amazon.titan-embed-text-v2:0": (0.02, 0.0),
    "qwen.qwen3-vl-235b-a22b": (0.53, 2.66),  # OCR
}


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float | None:
    """The estimated cost in USD. None for a model that is not in the table (its price
    is not guessed)."""
    if model not in PRICES:
        return None
    pin, pout = PRICES[model]
    return round((input_tokens * pin + output_tokens * pout) / 1e6, 6)
