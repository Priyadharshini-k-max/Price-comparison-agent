"""
Autonomous Price Comparison Agent
-----------------------------------
This module implements the "agent" that autonomously:
  1. SEARCHES for a product across multiple simulated e-commerce sites
  2. FILTERS out-of-stock / irrelevant results
  3. SCORES every listing using a weighted decision model
     (price, rating, review-trust, delivery speed, stock)
  4. RANKS all listings and picks the best overall deal
  5. EXPLAINS its recommendation in plain language (agentic reasoning trace)

This simulates the "agentic commerce" concept: instead of a human manually
checking Amazon, Flipkart, Croma, etc., the agent does the searching,
reasoning, and decision-making on its own and returns a final answer.
"""

import json
import os
from difflib import SequenceMatcher

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "products.json")


def load_products():
    with open(DATA_PATH, "r") as f:
        return json.load(f)


def similarity(a: str, b: str) -> float:
    """Fuzzy text similarity between two product names (0 to 1)."""
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def search_products(query: str, min_similarity: float = 0.55):
    """
    STEP 1 - SEARCH AGENT
    Searches across all simulated sites for products matching the query,
    using fuzzy matching (so 'iphone 15' matches 'iPhone 15 128GB' etc.)

    Strategy:
      - "contains_hit" (every query word appears in the product name) is
        the strongest, most reliable signal -> high base score.
      - Fuzzy similarity is used as a fallback/tiebreaker only, so an
        unrelated product with a merely "similar-length" name can't
        outrank a real match.
      - A hard relevance threshold (min_similarity) filters out noise so
        irrelevant products never enter the comparison/ranking stage.
    """
    products = load_products()
    query_clean = query.strip().lower()
    query_words = [w for w in query_clean.split() if w]
    matches = []

    for p in products:
        name_lower = p["name"].lower()
        name_score = similarity(query_clean, name_lower)
        contains_hit = bool(query_words) and all(word in name_lower for word in query_words)

        if contains_hit:
            score = max(0.9, name_score)
        else:
            score = name_score * 0.6  # heavily discount non-containing fuzzy matches

        if score >= min_similarity:
            entry = dict(p)
            entry["match_score"] = round(score, 3)
            matches.append(entry)

    matches.sort(key=lambda x: x["match_score"], reverse=True)
    return matches


def score_listing(listing, all_prices, all_ratings):
    """
    STEP 2 - SCORING AGENT
    Weighted decision model. Lower price is better, higher rating is
    better, more reviews = more trustworthy, faster delivery is better,
    and it must be in stock.

    Weights:
      Price        40%
      Rating       25%
      Review trust 15%
      Delivery     15%
      Stock        5% (hard gate - out of stock gets heavily penalized)
    """
    min_price, max_price = min(all_prices), max(all_prices)
    price_range = (max_price - min_price) or 1
    price_score = 1 - ((listing["price"] - min_price) / price_range)  # cheaper = higher

    rating_score = listing["rating"] / 5.0

    max_reviews = max(all_ratings) or 1
    review_score = min(listing["reviews"] / max_reviews, 1.0)

    delivery_score = max(0, 1 - (listing["delivery_days"] - 1) * 0.2)  # 1 day = 1.0, 5+ days ~0.2

    stock_penalty = 1.0 if listing["in_stock"] else 0.0

    final = (
        price_score * 0.40 +
        rating_score * 0.25 +
        review_score * 0.15 +
        delivery_score * 0.15
    ) * (0.05 + 0.95 * stock_penalty)  # out-of-stock crushes the score but doesn't zero it entirely

    return round(final * 100, 2)


def compare_and_recommend(query: str):
    """
    STEP 3 - FULL AGENT PIPELINE
    Runs search -> score -> rank -> recommend -> explain.
    Returns a structured result the API/UI can consume.
    """
    results = search_products(query)

    if not results:
        return {
            "query": query,
            "found": False,
            "message": f"No listings found for '{query}'. Try a different or simpler search term.",
            "listings": [],
            "recommendation": None,
            "reasoning": []
        }

    all_prices = [r["price"] for r in results]
    all_reviews = [r["reviews"] for r in results]

    for r in results:
        r["agent_score"] = score_listing(r, all_prices, all_reviews)

    results.sort(key=lambda x: x["agent_score"], reverse=True)
    best = results[0]

    cheapest = min(results, key=lambda x: x["price"])
    highest_rated = max(results, key=lambda x: x["rating"])
    fastest = min(results, key=lambda x: x["delivery_days"])

    reasoning = [
        f"Searched {len(results)} listings across {len(set(r['site'] for r in results))} sites for '{query}'.",
        f"Cheapest option: {cheapest['site']} at ₹{cheapest['price']:,}.",
        f"Highest rated option: {highest_rated['site']} ({highest_rated['rating']}★).",
        f"Fastest delivery: {fastest['site']} in {fastest['delivery_days']} day(s).",
        f"Best overall (weighted score) is {best['site']} — balances price, rating, trust and delivery speed."
    ]

    if not best["in_stock"]:
        reasoning.append("Warning: top-scoring listing is currently out of stock; consider the next best in-stock option.")

    return {
        "query": query,
        "found": True,
        "message": f"Found {len(results)} matching listings.",
        "listings": results,
        "recommendation": best,
        "reasoning": reasoning
    }
