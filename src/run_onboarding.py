import os

from domain_ownership import BuyerUpdate, InfraiClient, SellerAssets, onboard_marketplace_order


def main() -> None:
    required = ("INFRAI_DEMO_SELLER_EMAIL", "INFRAI_DEMO_DOMAIN",
                "INFRAI_DEMO_TXT_NAME", "INFRAI_DEMO_TXT_VALUE")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        names = ", ".join(missing)
        raise SystemExit(f"set explicit onboarding inputs before running: {names}")

    assets = SellerAssets(
        os.environ["INFRAI_DEMO_SELLER_EMAIL"],
        os.environ["INFRAI_DEMO_DOMAIN"],
        os.environ["INFRAI_DEMO_TXT_NAME"],
        os.environ["INFRAI_DEMO_TXT_VALUE"],
    )
    update = BuyerUpdate("buyer@example.net", "order-1007", "Seller domain confirmed")
    result = onboard_marketplace_order(InfraiClient(), assets, update)
    print(f"{result.state}: {result.order_id} for {result.seller_user_id}")


if __name__ == "__main__":
    main()
