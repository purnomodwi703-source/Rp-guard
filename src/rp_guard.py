#!/usr/bin/env python3
"""RP Guard — read-only security configuration audit for Rocket Pool node operators.

Given a node address, resolves current protocol contracts through RocketStorage
and checks the on-chain configuration that decides where money goes:
withdrawal address separation, pending withdrawal changes, RPL withdrawal
address, smoothing-pool registration, minipool count and RPL stake.
No keys, no signing, no transactions. Stdlib only.
"""
import argparse, json, sys, urllib.request

ROCKET_STORAGE = "0x1d8f8f00cfa6758d7bE78336684788Fb0ee0Fa46"
DEFAULT_RPC = "https://ethereum-rpc.publicnode.com"
ZERO = "0x" + "0" * 40

# --- Keccak-256 (pure python, Ethereum variant) ---
_RC = [0x0000000000000001,0x0000000000008082,0x800000000000808a,0x8000000080008000,
0x000000000000808b,0x0000000080000001,0x8000000080008081,0x8000000000008009,
0x000000000000008a,0x0000000000000088,0x0000000080008009,0x000000008000000a,
0x000000008000808b,0x800000000000008b,0x8000000000008089,0x8000000000008003,
0x8000000000008002,0x8000000000000080,0x000000000000800a,0x800000008000000a,
0x8000000080008081,0x8000000000008080,0x0000000080000001,0x8000000080008008]
_R = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
_M = (1 << 64) - 1
def _rol(x, n): return ((x << n) | (x >> (64 - n))) & _M if n else x
def keccak256(data: bytes) -> bytes:
    rate = 136
    padded = bytearray(data); padded.append(0x01)
    while len(padded) % rate != rate - 1: padded.append(0)
    padded.append(0x80)
    s = [[0]*5 for _ in range(5)]
    for off in range(0, len(padded), rate):
        blk = padded[off:off+rate]
        for i in range(rate // 8):
            s[i % 5][i // 5] ^= int.from_bytes(blk[i*8:i*8+8], "little")
        for rc in _RC:
            c = [s[x][0]^s[x][1]^s[x][2]^s[x][3]^s[x][4] for x in range(5)]
            d = [c[(x-1) % 5] ^ _rol(c[(x+1) % 5], 1) for x in range(5)]
            for x in range(5):
                for y in range(5): s[x][y] ^= d[x]
            b = [[0]*5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    b[y][(2*x+3*y) % 5] = _rol(s[x][y], _R[x][y])
            for x in range(5):
                for y in range(5):
                    s[x][y] = b[x][y] ^ ((~b[(x+1) % 5][y]) & b[(x+2) % 5][y]) & _M
            s[0][0] ^= rc
    out = b""
    for i in range(4):
        out += s[i % 5][i // 5].to_bytes(8, "little")
    return out[:32]

def selector(sig: str) -> str:
    return "0x" + keccak256(sig.encode()).hex()[:8]

def enc_addr(a: str) -> str:
    return a.lower().replace("0x", "").rjust(64, "0")

class Rpc:
    def __init__(self, url): self.url = url; self._id = 0
    def call(self, to, data):
        self._id += 1
        body = json.dumps({"jsonrpc": "2.0", "id": self._id, "method": "eth_call",
                           "params": [{"to": to, "data": data}, "latest"]}).encode()
        req = urllib.request.Request(self.url, body, {"Content-Type": "application/json"})
        last = None
        for _ in range(3):
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    resp = json.load(r)
                break
            except Exception as e:
                last = e
        else:
            raise last
        if "error" in resp: raise RuntimeError(resp["error"].get("message", "rpc error"))
        return resp["result"]

def as_addr(hexres): return "0x" + hexres[-40:].lower()
def as_int(hexres): return int(hexres, 16) if hexres not in ("0x", "") else 0
def as_bool(hexres): return as_int(hexres) != 0

def resolve(rpc, name):
    key = keccak256(("contract.address" + name).encode()).hex()
    return as_addr(rpc.call(ROCKET_STORAGE, selector("getAddress(bytes32)") + key))

def audit(rpc, node):
    node = node.lower()
    f = []
    def add(sev, title, detail, fix=""):
        f.append({"severity": sev, "title": title, "detail": detail, "recommendation": fix})
    contracts = {}
    for name in ("rocketNodeManager", "rocketMinipoolManager", "rocketNodeStaking"):
        try: contracts[name] = resolve(rpc, name)
        except Exception as e: contracts[name] = None; add("info", f"Could not resolve {name}", str(e))
    nm = contracts.get("rocketNodeManager")
    exists = None
    if nm:
        try: exists = as_bool(rpc.call(nm, selector("getNodeExists(address)") + enc_addr(node)))
        except Exception as e: add("info", "getNodeExists failed", str(e))
    if exists is False:
        add("high", "Address is not a registered Rocket Pool node",
            "getNodeExists returned false; checks below may be meaningless.")
    wd = as_addr(rpc.call(ROCKET_STORAGE, selector("getNodeWithdrawalAddress(address)") + enc_addr(node)))
    pending = as_addr(rpc.call(ROCKET_STORAGE, selector("getNodePendingWithdrawalAddress(address)") + enc_addr(node)))
    if wd == node:
        add("medium", "Withdrawal address is the node (hot) address itself",
            "ETH/RPL rewards and bond returns go to the always-online node key. "
            "If that key is compromised, funds can be taken directly.",
            "Set a separate cold withdrawal address (rocketpool node set-withdrawal-address).")
    else:
        add("ok", "Withdrawal address is separate from node address", f"withdrawal={wd}")
    if pending != ZERO:
        add("high", "Pending withdrawal-address change awaiting confirmation",
            f"pending={pending}. If you did not initiate this, treat the node key as compromised.",
            "Confirm only from the current withdrawal address; investigate immediately if unexpected.")
    if nm:
        try:
            rpl_wd = as_addr(rpc.call(nm, selector("getNodeRPLWithdrawalAddress(address)") + enc_addr(node)))
            rpl_set = as_bool(rpc.call(nm, selector("getNodeRPLWithdrawalAddressIsSet(address)") + enc_addr(node)))
            if not rpl_set:
                add("low", "No dedicated RPL withdrawal address set",
                    "RPL rewards follow the primary withdrawal address.",
                    "Optional: set a dedicated RPL withdrawal address for separation.")
            elif rpl_wd == node:
                add("medium", "RPL withdrawal address is the node (hot) address", f"rpl_withdrawal={rpl_wd}")
            else:
                add("ok", "Dedicated RPL withdrawal address set", f"rpl_withdrawal={rpl_wd}")
        except Exception as e: add("info", "RPL withdrawal check failed", str(e))
        try:
            sp = as_bool(rpc.call(nm, selector("getSmoothingPoolRegistrationState(address)") + enc_addr(node)))
            add("info", "Smoothing pool registration", f"registered={sp}")
        except Exception as e: add("info", "Smoothing pool check failed", str(e))
    mm = contracts.get("rocketMinipoolManager")
    if mm:
        try:
            n = as_int(rpc.call(mm, selector("getNodeMinipoolCount(address)") + enc_addr(node)))
            add("info", "Minipool count", f"count={n}")
        except Exception as e: add("info", "Minipool count check failed", str(e))
    ns = contracts.get("rocketNodeStaking")
    if ns:
        for sig, label in (("getNodeRPLStake(address)", "RPL stake (wei)"),
                           ("getNodeETHBonded(address)", "ETH bonded (wei)")):
            try:
                v = as_int(rpc.call(ns, selector(sig) + enc_addr(node)))
                add("info", label, f"{v} ({v/1e18:.4f})")
            except Exception as e: add("info", f"{label} check failed", str(e))
    score = 100 - sum({"high": 35, "medium": 15, "low": 5}.get(x["severity"], 0) for x in f)
    return {"node": node, "contracts": contracts, "node_exists": exists,
            "withdrawal_address": wd, "pending_withdrawal_address": pending,
            "score": max(score, 0), "findings": f,
            "could_not_verify": ["fee recipient of each minipool/megapool",
                                 "host exposure (open ports, SSH config)",
                                 "client versions and sync state"]}

def main(argv=None):
    p = argparse.ArgumentParser(description="RP Guard: read-only Rocket Pool node config audit")
    p.add_argument("node", help="node operator address 0x...")
    p.add_argument("--rpc", default=DEFAULT_RPC)
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    if len(a.node) != 42 or not a.node.startswith("0x"):
        print("error: expected a 0x-prefixed 20-byte address", file=sys.stderr); return 2
    report = audit(Rpc(a.rpc), a.node)
    if a.json:
        print(json.dumps(report, indent=2)); return 0
    print(f"RP Guard report for node {report['node']}")
    print(f"Score: {report['score']}/100  node_exists={report['node_exists']}")
    for x in report["findings"]:
        print(f"[{x['severity'].upper()}] {x['title']}: {x['detail']}")
        if x["recommendation"]: print(f"    -> {x['recommendation']}")
    print("Could not verify (out of scope for read-only on-chain checks): "
          + "; ".join(report["could_not_verify"]))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
