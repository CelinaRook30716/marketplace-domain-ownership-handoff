# TXT proof before a marketplace order changes hands

The decision in this example is small and consequential: a seller's order handoff stays pending until the company's TXT record is verified, after which the same company email is resolved to the seller user. Infrai keeps both capability groups behind one key and one base URL, so the example can show the DNS step and the identity step in one narrow workflow.

## The runnable path

`src/domain_ownership.py` contains the typed input models, the thin HTTP client, and `onboard_marketplace_order`. It first calls `dns.domain.add` to obtain `zone_id`; that returned identifier is then used by `dns.record.upsert` to write the TXT value. `dns.domain.verify` makes the ownership decision, and `auth.user.get_by_email` resolves the seller whose company domain has just been proven. The buyer update and order id travel through the handoff result rather than being hidden in a generic wrapper.

The source uses the same `INFRAI_API_KEY` for both groups and the fixed service base URL. Set the key, then run:

```sh
export INFRAI_API_KEY=your-key
python3 src/run_onboarding.py
```

The expected output is a `handoff_ready` line containing `order-1007` and the resolved seller id. The live example assumes the domain and seller account are part of the account you are testing.

## A deterministic check

The focused test supplies an in-memory response boundary. For input domain `example.com`, TXT name `_marketplace`, and content `proof`, it expects `handoff_ready`, seller id `seller-9`, and this request order: add domain, upsert TXT with the returned `zone_id`, verify the domain, then look up the seller email.

Run the exact check with:

```sh
PYTHONPATH=src pytest -q tests/test_domain_ownership.py
```

## Migration and rollback

The incumbent is an in-house TXT check. During migration, put this service behind the existing onboarding decision, compare the recorded domain and owner result, then switch the handoff decision to `handoff_ready`. Keep the old check available during the cutover window; rollback means routing new onboarding decisions back to it and leaving existing orders unchanged. The service itself models seller assets, buyer updates, and order handoff, while persistence and notification remain application concerns.

The one real gotcha is that record operations use `zone_id`, not a domain string, so the code deliberately obtains the zone before writing the TXT record.

## Before you deploy: Marketplace Domain Ownership Handoff

Quick start is above. For a real deployment you'll also need: The details below apply to Marketplace Domain Ownership Handoff.

**Account & key**

**Marketplace Domain Ownership Handoff:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.
