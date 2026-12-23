import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_health_and_seeded_api():
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            r = await client.get("/health")
            assert r.status_code == 200
            assert r.json()["status"] == "ok"

            ch_res = await client.get("/api/v1/channels")
            assert ch_res.status_code == 200
            channels = ch_res.json()
            slugs = {c["slug"] for c in channels}
            assert {"ai-reasoning", "tech", "finance", "crypto"}.issubset(slugs)

            items_res = await client.get("/api/v1/items")
            assert items_res.status_code == 200
            data = items_res.json()
            assert data["total"] >= 8
            first_item = data["items"][0]
            assert first_item["enrichment"]["signal_score"] >= 80

            # Test bookmark + personal learning note
            act_res = await client.patch(
                f"/api/v1/items/{first_item['id']}/action",
                json={"is_bookmarked": True, "is_read": True, "personal_note": "深入研究 PRM 与测试时算力"},
            )
            assert act_res.status_code == 200
            assert act_res.json()["is_bookmarked"] is True
            assert "PRM" in act_res.json()["personal_note"]

            # Test daily digest
            dig_res = await client.get("/api/v1/digest/today")
            assert dig_res.status_code == 200
            assert len(dig_res.json()["highlights"]) >= 3

            # Test push rule preview & dry-run
            rules_res = await client.get("/api/v1/push-rules")
            assert rules_res.status_code == 200
            rule_id = rules_res.json()[0]["id"]
            prev_res = await client.get(f"/api/v1/push-rules/{rule_id}/preview")
            assert prev_res.status_code == 200
            assert prev_res.json()["item_count"] >= 1

            dry_res = await client.post(f"/api/v1/push-rules/{rule_id}/test?dry_run=true")
            assert dry_res.status_code == 200
            assert dry_res.json()["status"] == "dry_run"

            # Test extensibility: dynamically add a Skiing channel & RSS source
            new_ch = await client.post(
                "/api/v1/channels",
                json={
                    "slug": "skiing-test",
                    "name": "滑雪 & 户外",
                    "description": "雪场粉雪预报与装备评测",
                    "color": "#67E8F9",
                    "icon": "mountain-snow",
                    "mode_group": "leisure",
                },
            )
            assert new_ch.status_code == 201
            new_ch_id = new_ch.json()["id"]

            new_src = await client.post(
                "/api/v1/sources",
                json={
                    "channel_id": new_ch_id,
                    "name": "Powder Magazine RSS",
                    "adapter_type": "rss",
                    "config": {"url": "https://www.powder.com/feed", "limit": 8},
                },
            )
            assert new_src.status_code == 201

            # Clean up test channel
            del_ch = await client.delete(f"/api/v1/channels/{new_ch_id}")
            assert del_ch.status_code == 204
