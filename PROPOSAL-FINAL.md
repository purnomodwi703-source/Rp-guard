## RP Guard — read-only security configuration audit for node operators

### What is the work being proposed?

A small open-source tool that audits the on-chain security configuration of a
Rocket Pool node in one command. An operator (or anyone) enters a node
address; RP Guard resolves the current protocol contracts through
RocketStorage and checks the settings that decide where money goes:

- Is the withdrawal address separate from the always-online node (hot)
  address, or do rewards and bond returns land on the hot key?
- Is there a pending withdrawal-address change awaiting confirmation — the
  on-chain fingerprint of a compromised node key?
- Is a dedicated RPL withdrawal address set, and is it also a hot address?
- Smoothing-pool registration, minipool/megapool state, fee recipient per
  validator, RPL collateral ratio versus the minimum.

Output is a scored report (0–100) with a plain-language explanation and a fix
for every finding, in text and JSON, plus a one-page web UI. It is strictly
read-only: no keys, no signing, no transactions, Python standard library only
for the CLI.

A working prototype already exists and was verified against live mainnet
(node registration, withdrawal/pending/RPL-withdrawal addresses, smoothing
pool, minipool count, ETH bonded; 4 unit tests). This grant funds finishing
it properly: correct ABI coverage against the current contracts (one
prototype check, RPL stake, currently reverts live and is reported as failed
rather than hidden), per-validator fee-recipient and collateral checks, the
web UI, tests, and documentation.

This is deliberately **not** another monitoring/alerting service. Smartnode's
built-in Prometheus/Alertmanager, beaconcha.in watchlists, NodeBeat and the
RP Node Pulse proposal already cover uptime and paging. RP Guard answers a
different question, once, on demand: "is my node configured so that a hot-key
compromise cannot take the money?"

### Is there any related work this builds off of?

I built a similar read-only account-risk scanner for another staking
ecosystem (signer thresholds, clawback/auth flags, trustline limits) and am
applying the same approach to Rocket Pool's node configuration surface.
(Soroban Guard, my Stellar account-risk scanner — repository link available on request.)

### Will the results of this project be entirely open source?

Yes, MIT licence, public repository from day one: https://github.com/purnomodwi703-source/rp-guard

---

## Benefit

| Group | Benefits |
| --- | --- |
| Potential NOs | A pre-flight checklist they can run on any node address before bonding ETH, and a concrete picture of what "separate your withdrawal address" means in practice. |
| NOs | One command to catch the expensive mistakes: rewards landing on the hot key, an unexpected pending withdrawal change, missing RPL withdrawal separation, fee-recipient or collateral drift. |
| rETH holders | Indirect: fewer operator key-compromise losses and dissolutions means a healthier, more decentralised operator set securing rETH. |
| Community | A free, dependency-light audit tool anyone can run or fork; reports are shareable when helping operators in support channels. |
| RPL holders | Indirect, via operator-set health; no direct RPL deliverable. |

### Which other non-RPL protocols, DAOs, projects, or individuals would stand to benefit from this grant?

None directly. The checks are Rocket Pool-specific (RocketStorage-resolved
contracts, minipool/megapool state). The generic pattern could be forked, but
no other protocol is a beneficiary of this grant.

---

## Work

### Who is doing the work?

Me, Joe (GitHub: purnomodwi703-source), an independent security researcher from Indonesia. I will personally
do the development, testing and documentation.

### What is the background of the person(s) doing the work?

I research web3 and web2 security and hunt bug bounties, focusing on
configuration and access-control mistakes rather than exotic exploits — the
class of bug that actually loses operator funds. I build small read-only
audit tools in Python (standard library only where possible): most recently
a Stellar account-risk scanner checking signer thresholds, clawback flags
and trustline limits against live mainnet. I am not currently running a
Rocket Pool node; that is exactly why this tool is read-only and testable
against any public node address, and why I verified the prototype against
live mainnet nodes instead of my own.

### What is the breakdown of the proposed work, in terms of milestones and/or deadlines?

Approximately 4 weeks from grant approval.

**Milestone 1 — Correct, complete on-chain checks (week 1–2)**
- Verify every check against the current deployed contract ABIs (fix the
  reverting RPL-stake check; add RPL collateral ratio vs. minimum).
- Per-minipool/megapool fee-recipient and state checks.
- Unit tests with canned RPC responses for every finding type.

**Milestone 2 — Reports and web UI (week 3)**
- Text + JSON reports with score, explanations, fixes, and an explicit
  "could not verify" section.
- One-file web UI: paste a node address, get the report.

**Milestone 3 — Documentation and release (week 4)**
- README with real example reports, operator guide ("run this after setup,
  after any key change, monthly"), v1.0 release tag.
- Final report to the GMC with repository and example outputs.

### How is the work being tested? Is testing included in the schedule?

Yes. Unit tests cover the scoring/finding logic with canned RPC responses
(hot vs. cold withdrawal address, pending change, missing RPL separation).
Every check is also run live against real mainnet node addresses, and any
check that cannot be verified on-chain (host exposure, client versions, sync
state) is listed as unverified in the report instead of being guessed.

### How will the work be maintained after delivery?

The repository stays public under MIT. I will fix breakage caused by Rocket
Pool contract upgrades on a best-effort basis for 6 months after delivery;
because contract addresses are resolved live through RocketStorage, routine
upgrades should not break the tool. New features beyond the scope above
would be a separate proposal.

---

## Costs

### What is the acceptance criteria?

1. Public MIT-licensed repository with the CLI and web UI.
2. All checks listed in Milestone 1 working against live mainnet, with unit
   tests passing.
3. Example reports from real node addresses included in the repo.
4. README/operator guide and a v1.0 release tag.
5. Final report posted to the GMC.

### What is the proposed payment schedule for the grant? How much USD $ and over what period of time is the applicant requesting?

Total request: **$750 USD** over approximately 4 weeks.

- Milestone 1 (complete, correct checks + tests): $300
- Milestone 2 (reports + web UI): $300
- Milestone 3 (documentation, release, final report): $150

This is a small, fixed-scope tool; the ask is sized to the work, not to a
salary. A prototype already exists at my own expense, which de-risks
delivery.

### Who will directly receive the payment?

Me, Joe (GitHub: purnomodwi703-source), as the individual doing the work.
Recipient Ethereum wallet address: 0x0ff4fAAf0ee2b2D9cE58Bf7B64e526f46Ee5Ad1e

### How will the GMC verify that the work delivered matches the proposed cadence?

Public repository commit history and release tags per milestone, example live
reports in the repo, and a final report in this thread linking each
deliverable. Anyone can re-run the tool against any node address to verify
the checks themselves.

### What alternatives or options have been considered in order to save costs for the proposed project?

- Standard-library-only Python: no dependency or hosting costs, runs anywhere.
- Read-only public RPC: no API keys, no infrastructure to fund.
- One-file web UI instead of a hosted service: nothing to operate or pay for.
- Scope kept to configuration audit only; monitoring/alerting is already
  served by existing tools and is explicitly out of scope.

### Have you already been compensated by the RP protocol in any way for this work?

No.

---

## Conflict of Interest

### Does the person or persons proposing the grant have any conflicts of interest to disclose?

I am not a GMC member and, to my knowledge, no GMC member will directly
benefit financially from this grant. I do not hold RPL or rETH.

### Will the recipient of the grant, or any protocol or project in which the recipient has a vested interest (other than Rocket Pool), benefit financially if the grant is successful?

No. The tool is Rocket Pool-specific and MIT-licensed; no other protocol or
project receives funding or a proprietary asset from this grant.
