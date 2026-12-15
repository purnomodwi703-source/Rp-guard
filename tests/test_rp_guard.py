import sys, unittest
sys.path.insert(0, "src")
from rp_guard import keccak256, selector, audit, ZERO

class FakeRpc:
    """Returns canned eth_call results keyed by selector."""
    def __init__(self, table): self.table = table
    def call(self, to, data):
        return self.table[data[:10]]

def word_addr(a): return "0x" + a[2:].rjust(64, "0")
def word_int(n): return "0x" + format(n, "064x")

NODE = "0x1111111111111111111111111111111111111111"
COLD = "0x2222222222222222222222222222222222222222"

def table(wd, pending=ZERO):
    return {
        selector("getAddress(bytes32)"): word_addr("0x3333333333333333333333333333333333333333"),
        selector("getNodeExists(address)"): word_int(1),
        selector("getNodeWithdrawalAddress(address)"): word_addr(wd),
        selector("getNodePendingWithdrawalAddress(address)"): word_addr(pending),
        selector("getNodeRPLWithdrawalAddress(address)"): word_addr(COLD),
        selector("getNodeRPLWithdrawalAddressIsSet(address)"): word_int(1),
        selector("getSmoothingPoolRegistrationState(address)"): word_int(1),
        selector("getNodeMinipoolCount(address)"): word_int(3),
        selector("getNodeRPLStake(address)"): word_int(10**18),
        selector("getNodeETHBonded(address)"): word_int(8 * 10**18),
    }

class TestRpGuard(unittest.TestCase):
    def test_keccak_empty(self):
        self.assertEqual(keccak256(b"").hex(),
            "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
    def test_hot_withdrawal_flagged(self):
        r = audit(FakeRpc(table(NODE)), NODE)
        self.assertTrue(any(x["severity"] == "medium" for x in r["findings"]))
        self.assertLess(r["score"], 100)
    def test_cold_withdrawal_ok(self):
        r = audit(FakeRpc(table(COLD)), NODE)
        self.assertEqual(r["score"], 100)
    def test_pending_change_high(self):
        r = audit(FakeRpc(table(COLD, pending=NODE)), NODE)
        self.assertTrue(any(x["severity"] == "high" for x in r["findings"]))

if __name__ == "__main__":
    unittest.main()
