"""
Blockchain.com — Free Bitcoin Blockchain Explorer.
No API key required. Query addresses, transactions, blocks.
"""
from __future__ import annotations

import httpx
import structlog

logger = structlog.get_logger()

BASE_URL = "https://blockchain.info"


def get_address_info(address: str) -> dict:
    """
    Get balance, transaction count, and recent transactions for a Bitcoin address.
    Free, no API key needed.

    Args:
        address: Bitcoin address
    """
    logger.info("Blockchain.com address lookup", address=address[:15] + "...")

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(f"{BASE_URL}/rawaddr/{address}", params={"limit": 20})
        resp.raise_for_status()

    data = resp.json()

    return {
        "address": address,
        "balance_btc": data.get("final_balance", 0) / 1e8,
        "total_received_btc": data.get("total_received", 0) / 1e8,
        "total_sent_btc": data.get("total_sent", 0) / 1e8,
        "tx_count": data.get("n_tx", 0),
        "recent_transactions": [
            {
                "hash": tx.get("hash"),
                "time": tx.get("time"),
                "result": tx.get("result", 0) / 1e8,
                "fee": tx.get("fee", 0) / 1e8,
                "inputs_count": len(tx.get("inputs", [])),
                "outputs_count": len(tx.get("out", [])),
            }
            for tx in data.get("txs", [])[:10]
        ],
    }


def get_transaction(tx_hash: str) -> dict:
    """
    Get details of a specific Bitcoin transaction.

    Args:
        tx_hash: Transaction hash
    """
    logger.info("Blockchain.com tx lookup", hash=tx_hash[:15] + "...")

    with httpx.Client(timeout=15.0) as client:
        resp = client.get(f"{BASE_URL}/rawtx/{tx_hash}")
        resp.raise_for_status()

    data = resp.json()

    return {
        "hash": data.get("hash"),
        "time": data.get("time"),
        "block_height": data.get("block_height"),
        "fee_btc": data.get("fee", 0) / 1e8,
        "size_bytes": data.get("size"),
        "inputs": [
            {
                "address": inp.get("prev_out", {}).get("addr"),
                "value_btc": inp.get("prev_out", {}).get("value", 0) / 1e8,
            }
            for inp in data.get("inputs", [])[:10]
        ],
        "outputs": [
            {
                "address": out.get("addr"),
                "value_btc": out.get("value", 0) / 1e8,
            }
            for out in data.get("out", [])[:10]
        ],
    }


def get_address_balance(address: str) -> dict:
    """Quick balance check for a Bitcoin address."""
    with httpx.Client(timeout=10.0) as client:
        resp = client.get(f"{BASE_URL}/balance", params={"active": address})
        resp.raise_for_status()

    data = resp.json().get(address, {})
    return {
        "address": address,
        "balance_btc": data.get("final_balance", 0) / 1e8,
        "tx_count": data.get("n_tx", 0),
    }


TOOLS = {
    "address_info": {
        "function": get_address_info,
        "description": "Get Bitcoin address balance, history, and recent transactions (free, no key).",
    },
    "transaction": {
        "function": get_transaction,
        "description": "Get Bitcoin transaction details — inputs, outputs, fees (free, no key).",
    },
    "balance": {
        "function": get_address_balance,
        "description": "Quick Bitcoin address balance check (free, no key).",
    },
}
