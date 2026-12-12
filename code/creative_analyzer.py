"""Creative intelligence module for ad copy, CTA, media, and video segment metrics."""

from typing import Any, Dict, List

from models import Ad, Delivery, VideoSegmentMetric


def _ms_to_ts(ms: int) -> str:
    """Format milliseconds as MM:SS."""
    total_sec = ms // 1000
    mins, secs = divmod(total_sec, 60)
    return f"{mins:02d}:{secs:02d}"


def analyze_creatives(
    ads: Dict[str, Ad],
    deliveries: List[Delivery],
    video_segments: List[VideoSegmentMetric],
) -> List[Dict[str, Any]]:
    """Generate evidence-grounded creative recommendations from video segments and ad metadata."""
    del_to_ad = {d.delivery_id: d.ad_id for d in deliveries}
    recommendations: List[Dict[str, Any]] = []
    seen_ads = set()

    # Sort segments by cta_clicks descending to surface highest-performing moments
    sorted_segs = sorted(
        video_segments,
        key=lambda s: (s.cta_clicks or 0, s.playbacks_at_end),
        reverse=True,
    )

    for seg in sorted_segs:
        ad_id = del_to_ad.get(seg.delivery_id)
        if not ad_id or ad_id in seen_ads:
            continue
        ad = ads.get(ad_id)
        if not ad or ad.ad_source != "campaign":
            continue

        # Recommend opening with a later high-engagement segment
        if seg.segment_start_ms > 0 and (seg.cta_clicks or 0) > 0:
            ts_range = f"{_ms_to_ts(seg.segment_start_ms)}–{_ms_to_ts(seg.segment_end_ms)}"
            recommendations.append(
                {
                    "ad_variant_id": ad_id,
                    "element": "video opening",
                    "reference": ts_range,
                    "proposed_change": (
                        f"Test opening with the {ts_range} segment "
                        f"({seg.cta_clicks} CTA clicks, {seg.playbacks_at_end}/{seg.playbacks_at_start} retained)."
                    ),
                    "source_id": seg.segment_report_id,
                }
            )
            seen_ads.add(ad_id)

    return recommendations
