"""
Blockchair — Multi-Blockchain Explorer API.
FREE tier — no API key needed for basic queries. Search BTC, ETH, and other chains.
"""
from __future__ import annotations

import httpx
import structlog

logger = structlog.get_logger()

API_URL = "https://api.blockchair.com"


def get_address_info(address: str, chain: str = "bitcoin") -> dict:
    """
    Get balance, transaction count, and basic info for a blockchain address.
    Free tier supports up to ~30 requests/min without API key.

    Args:
        address: Wallet address
        chain: Blockchain name (bitcoin, ethereum, litecoin, etc.)
    """
    logger.info("Blockchair address lookup", address=address[:12] + "...", chain=chain)

    with httpx.Client(timeout=20.0) as client:
        resp = client.get(f"{API_URL}/{chain}/dashboards/address/{address}")
        resp.raise_for_status()

    data = resp.json()
    context = data.get("context", {})
    addr_data = data.get("data", {}).get(address, {})

    address_info = addr_data.get("address", {})
    return {
        "address": address,
        "chain": chain,
        "balance": address_info.get("balance"),
        "balance_usd": address_info.get("balance_usd"),
        "received": address_info.get("received"),
        "spent": address_info.get("spent"),
        "output_count": address_info.get("output_count"),
        "unspent_output_count": address_info.get("unspent_output_count"),
        "first_seen_receiving": address_info.get("first_seen_receiving"),
        "last_seen_receiving": address_info.get("last_seen_receiving"),
        "first_seen_spending": address_info.get("first_seen_spending"),
        "last_seen_spending": address_info.get("last_seen_spending"),
        "transaction_count": address_info.get("transaction_count"),
        "api_status": context.get("code"),
    }


def get_transaction(tx_hash: str, chain: str = "bitcoin") -> dict:
    """
    Get details for a specific blockchain transaction.

    Args:
        tx_hash: Transaction hash
        chain: Blockchain name
    """
    logger.info("Blockchair tx lookup", tx=tx_hash[:12] + "...", chain=chain)

    with httpx.Client(timeout=20.0) as client:
        resp = client.get(f"{API_URL}/{chain}/dashboards/transaction/{tx_hash}")
        resp.raise_for_status()

    data = resp.json()
    tx_data = data.get("data", {}).get(tx_hash, {})
    tx_info = tx_data.get("transaction", {})

    return {
        "hash": tx_hash,
        "chain": chain,
        "block_id": tx_info.get("block_id"),
        "time": tx_info.get("time"),
        "input_count": tx_info.get("input_count"),
        "output_count": tx_info.get("output_count"),
        "input_total": tx_info.get("input_total"),
        "output_total": tx_info.get("output_total"),
        "fee": tx_info.get("fee"),
        "fee_usd": tx_info.get("fee_usd"),
        "size": tx_info.get("size"),
        "is_coinbase": tx_info.get("is_coinbase"),
    }


def get_stats(chain: str = "bitcoin") -> dict:
    """
    Get blockchain statistics (price, difficulty, hashrate, etc.).

    Args:
        chain: Blockchain name
    """
    logger.info("Blockchair stats", chain=chain)

    with httpx.Client(timeout=15.0) as client:
        resp = client.get(f"{API_URL}/{chain}/stats")
        resp.raise_for_status()

    data = resp.json().get("data", {})

    return {
        "chain": chain,
        "blocks": data.get("blocks"),
        "transactions": data.get("transactions"),
        "market_price_usd": data.get("market_price_usd"),
        "market_cap_usd": data.get("market_cap_usd"),
        "difficulty": data.get("difficulty"),
        "hashrate_24h": data.get("hashrate_24h"),
        "mempool_transactions": data.get("mempool_transactions"),
        "suggested_fee": data.get("suggested_transaction_fee_per_byte_sat"),
    }


TOOLS = {
    "address": {
        "function": get_address_info,
        "description": "Get balance and transaction info for a blockchain address via Blockchair (free tier).",
    },
    "transaction": {
        "function": get_transaction,
        "description": "Get details for a blockchain transaction via Blockchair (free tier).",
    },
    "stats": {
        "function": get_stats,
        "description": "Get blockchain statistics (price, difficulty, hashrate) via Blockchair (free).",
    },
}
