from domain_ownership import BuyerUpdate, InfraiClient, SellerAssets, onboard_marketplace_order


def test_txt_proof_unlocks_order_handoff():
    calls = []

    def fake_request(method, path, *, body=None, query=None):
        calls.append((method, path, body, query))
        if path.endswith("/domain/add"):
            return 200, {"ok": True, "data": {"zone_id": "zone-7"}, "error": None, "metadata": {}}, {}
        if path.endswith("/record/upsert"):
            assert body["zone_id"] == "zone-7"
            return 200, {"ok": True, "data": {}, "error": None, "metadata": {}}, {}
        if path.endswith("/domain/verify"):
            return 200, {"ok": True, "data": {"verified": True}, "error": None, "metadata": {}}, {}
        return 200, {"ok": True, "data": {"user_id": "seller-9"}, "error": None, "metadata": {}}, {}

    result = onboard_marketplace_order(
        InfraiClient("test-key", fake_request),
        SellerAssets("seller@example.com", "example.com", "_marketplace", "proof"),
        BuyerUpdate("buyer@example.net", "order-1007", "confirmed"),
    )
    assert result.state == "handoff_ready"
    assert result.seller_user_id == "seller-9"
    assert [call[1] for call in calls] == [
        "/v1/dns/domain/add", "/v1/dns/record/upsert",
        "/v1/dns/domain/verify", "/v1/auth/user/get_by_email",
    ]
