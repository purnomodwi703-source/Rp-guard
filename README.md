# RP Guard

Read-only security configuration audit for Rocket Pool node operators.
Give it a node address; it resolves the current protocol contracts through
RocketStorage and checks the on-chain configuration that decides where money
goes. No keys, no signing, no transactions, Python stdlib only.

## Checks (prototype v0.1)

- Node is registered (`getNodeExists`)
- Withdrawal address is separate from the always-online node (hot) address
- No unexpected pending withdrawal-address change
- Dedicated RPL withdrawal address set / not the hot address
- Smoothing-pool registration state
- Minipool count, ETH bonded
- Risk score 0–100 with per-finding recommendations
- Honest "could not verify" section in every report

Planned for the grant milestones: per-minipool/megapool fee-recipient checks,
RPL collateral ratio vs. minimum, megapool validator state, JSON/HTML report,
and a small web UI. This is a point-in-time **configuration audit**, not a
monitoring/alerting service (that space is already served by Smartnode's
built-in alerting, beaconcha.in watchlists, NodeBeat, and the RP Node Pulse
proposal).

## Run

```bash
python3 src/rp_guard.py 0x<your-node-address>
python3 src/rp_guard.py 0x<your-node-address> --json
python3 -m unittest discover -s tests -v
```

Example output: `examples/sample-node-report.txt` (live mainnet scan).

## Honesty box

- Read-only `eth_call` against a public RPC; contract addresses are resolved
  live from RocketStorage, never hardcoded (except RocketStorage itself).
- One prototype check (`getNodeRPLStake`) currently reverts against the live
  deployment and is reported as failed rather than hidden; fixing the ABI
  surface against the current contracts is milestone 1 work.
- Host exposure (open ports, SSH), client versions and sync state cannot be
  verified on-chain and are listed as such in every report.

MIT licensed.
