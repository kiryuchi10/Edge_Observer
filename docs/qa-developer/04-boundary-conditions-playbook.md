# Boundary Conditions Playbook

## Objective
경계조건(최소/최대/비정상/누락/순서 오류)에서 시스템 안정성을 조기에 검출한다.

## Boundary Dimensions
- 시간: 0초, 매우 긴 세션, 타임스탬프 역전
- 데이터: null, empty, max length, invalid enum
- 파일: 0 byte, 손상 이미지, 비지원 포맷
- 네트워크: 오프라인, 지연, 간헐적 복구
- 저장소: 디스크 부족, DB lock, 쓰기 실패
- 하드웨어: 카메라 disconnect/reconnect

## Test Design Pattern
- BVA (Boundary Value Analysis)
- Equivalence Partitioning
- Error Guessing (운영 이슈 기반)

## Example Cases
- ROI 좌표가 화면 범위를 벗어나는 경우
- OCR 대상 crop이 너무 작은 경우
- sync payload 재전송 시 중복 ID가 발생하는 경우
- session stop 전에 프로세스가 강제 종료되는 경우

## Automation Hooks
- 경계값 파라미터 세트는 테스트 픽스처로 관리
- 실패 시 자동으로 재현 입력값 저장
- 경계조건 실패는 우선순위 `High` 이상 기본 분류
