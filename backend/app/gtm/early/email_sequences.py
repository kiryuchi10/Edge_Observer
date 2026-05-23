"""Cold / demo-followup step definitions — replace with CMS or YAML loader in mid/late."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ...schemas.gtm import EmailSequencePreviewItem, EmailSequenceType

_SEQUENCE_ROWS: dict[EmailSequenceType, list[dict[str, str | int]]] = {
    EmailSequenceType.cold_outreach: [
        {
            "day": 0,
            "subject": "제조 검사 자동화로 비용 60% 절감하세요",
            "template": "cold_1",
            "cta": "30분 데모 예약",
        },
        {
            "day": 2,
            "subject": "[재확인] SmartInspect 데모 - 우리 고객들의 결과",
            "template": "cold_2",
            "cta": "고객 사례 보기",
        },
        {
            "day": 4,
            "subject": "이번 주만! SmartInspect 50% 할인",
            "template": "cold_3",
            "cta": "지금 시작하기",
        },
        {
            "day": 7,
            "subject": "한 가지만 더 - 문의 있으신가요?",
            "template": "cold_4",
            "cta": "연락처 공유",
        },
    ],
    EmailSequenceType.demo_followup: [
        {
            "day": 0,
            "subject": "데모 후 다음 단계 - 30일 무료 파일럿",
            "template": "demo_followup_1",
            "cta": "파일럿 시작",
        },
        {
            "day": 1,
            "subject": "데모에서 보신 기능들의 실제 ROI",
            "template": "demo_followup_2",
            "cta": "ROI 계산기",
        },
        {
            "day": 3,
            "subject": "[놓치지 마세요] 30일 파일럿 - 마지막 기회",
            "template": "demo_followup_3",
            "cta": "파일럿 신청",
        },
    ],
}


class EmailSequenceEngine:
    """Implements :class:`~app.gtm.contracts.EmailPreviewBuilder`."""

    def build(
        self,
        lead_id: str,
        sequence_type: EmailSequenceType,
        start_date: datetime | None,
    ) -> list[EmailSequencePreviewItem]:
        _ = lead_id  # reserved for personalization templates
        start = start_date or datetime.now(timezone.utc)
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)

        steps: list[EmailSequencePreviewItem] = []
        for row in _SEQUENCE_ROWS[sequence_type]:
            day = int(row["day"])
            send_at = start + timedelta(days=day)
            steps.append(
                EmailSequencePreviewItem(
                    day_offset=day,
                    subject=str(row["subject"]),
                    template=str(row["template"]),
                    cta=str(row["cta"]),
                    scheduled_at=send_at,
                )
            )
        return steps
