# 🎯 SmartInspect 심화 가이드
## 고객 성공, 마케팅 자동화, MLOps, SOP, 국제 확장

---

# 파트 1: 고객 성공 시스템 (Week 1-2)

## 1-1. 온보딩 프로세스 (7단계, 2주)

```python
# apps/backend-api/app/services/onboarding_service.py

from enum import Enum
from datetime import datetime, timedelta

class OnboardingStage(str, Enum):
    WELCOME = "welcome"
    SETUP = "setup"
    TRAINING = "training"
    DATA_UPLOAD = "data_upload"
    MODEL_FINE_TUNE = "model_fine_tune"
    PRODUCTION = "production"
    SUCCESS = "success"

class OnboardingService:
    """고객 온보딩 관리"""
    
    def create_onboarding_plan(
        self,
        customer_id: str,
        industry: str,
        product_type: str
    ):
        """고객별 맞춤 온보딩 계획"""
        
        plan = {
            'customer_id': customer_id,
            'created_at': datetime.utcnow(),
            'stages': [
                {
                    'stage': OnboardingStage.WELCOME,
                    'day': 1,
                    'task': '환영 미팅 및 요구사항 수집',
                    'duration_hours': 1,
                    'owner': 'CSM'
                },
                {
                    'stage': OnboardingStage.SETUP,
                    'day': 2-3,
                    'task': '시스템 설치 및 설정',
                    'duration_hours': 4,
                    'owner': 'Engineer'
                },
                {
                    'stage': OnboardingStage.TRAINING,
                    'day': 4-5,
                    'task': '직원 교육 및 데모',
                    'duration_hours': 8,
                    'owner': 'CSM + Engineer'
                },
                {
                    'stage': OnboardingStage.DATA_UPLOAD,
                    'day': 6-8,
                    'task': '학습 데이터 수집 및 업로드 (100-500 이미지)',
                    'duration_hours': 10,
                    'owner': 'Customer'
                },
                {
                    'stage': OnboardingStage.MODEL_FINE_TUNE,
                    'day': 9-11,
                    'task': '커스텀 모델 학습',
                    'duration_hours': 0,  # 자동
                    'owner': 'System'
                },
                {
                    'stage': OnboardingStage.PRODUCTION,
                    'day': 12-13,
                    'task': '프로덕션 배포 및 검증',
                    'duration_hours': 4,
                    'owner': 'Engineer'
                },
                {
                    'stage': OnboardingStage.SUCCESS,
                    'day': 14,
                    'task': '성공 체크인 및 ROI 검증',
                    'duration_hours': 1,
                    'owner': 'CSM'
                }
            ]
        }
        
        return plan
```

## 1-2. 성공 지표 (Success Metrics)

```python
# apps/backend-api/app/models/customer_health.py

from dataclasses import dataclass
from typing import Dict

@dataclass
class CustomerHealth:
    """고객 건강도"""
    
    customer_id: str
    
    # 사용 지표
    inspections_per_week: int
    active_days: int  # 지난 30일
    average_confidence: float  # 0-100
    
    # 만족도 지표
    support_tickets: int
    avg_resolution_time_hours: float
    nps_score: int  # -100 to 100
    
    # 재무 지표
    mrr: float
    predicted_churn_risk: float  # 0-1
    
    @property
    def health_score(self) -> int:
        """종합 건강도 (0-100)"""
        
        score = 0
        
        # 사용 (40점)
        if self.inspections_per_week >= 100:
            score += 40
        elif self.inspections_per_week >= 50:
            score += 30
        elif self.inspections_per_week >= 10:
            score += 20
        
        # 만족도 (40점)
        if self.support_tickets == 0:
            score += 20
        elif self.support_tickets <= 2:
            score += 10
        
        if self.nps_score >= 50:
            score += 20
        elif self.nps_score >= 0:
            score += 10
        
        # 재무 (20점)
        if self.predicted_churn_risk < 0.2:
            score += 20
        elif self.predicted_churn_risk < 0.5:
            score += 10
        
        return score

# API 엔드포인트
@router.get("/customers/{customer_id}/health")
async def get_customer_health(customer_id: str):
    """고객 건강도 조회"""
    
    # 지표 계산
    inspections = db.query(Inspection).filter(
        Inspection.device_id.in_(
            db.query(Device.id).filter(Device.user_id == customer_id)
        ),
        Inspection.created_at >= datetime.utcnow() - timedelta(days=7)
    ).count()
    
    support = db.query(SupportTicket).filter(
        SupportTicket.customer_id == customer_id,
        SupportTicket.created_at >= datetime.utcnow() - timedelta(days=30)
    ).all()
    
    health = CustomerHealth(
        customer_id=customer_id,
        inspections_per_week=inspections,
        active_days=count_active_days(customer_id),
        average_confidence=get_average_confidence(customer_id),
        support_tickets=len(support),
        avg_resolution_time_hours=calculate_avg_resolution(support),
        nps_score=get_latest_nps(customer_id),
        mrr=get_customer_mrr(customer_id),
        predicted_churn_risk=predict_churn_risk(customer_id)
    )
    
    return {
        'health_score': health.health_score,
        'status': 'healthy' if health.health_score >= 70 else 'at_risk',
        'metrics': health
    }
```

## 1-3. 재계약 관리 (Renewal Management)

```python
# apps/backend-api/app/services/renewal_service.py

from datetime import datetime, timedelta

class RenewalService:
    """재계약 자동화"""
    
    def check_renewals(self):
        """30일 이내 만료되는 계약 확인"""
        
        thirty_days_later = datetime.utcnow() + timedelta(days=30)
        
        contracts = db.query(Contract).filter(
            Contract.end_date <= thirty_days_later,
            Contract.end_date > datetime.utcnow(),
            Contract.status == 'active'
        ).all()
        
        renewal_actions = []
        
        for contract in contracts:
            days_until_expiry = (contract.end_date - datetime.utcnow()).days
            
            if days_until_expiry == 30:
                # 첫 번째 알림
                self.send_renewal_reminder(contract.customer_id, 'first')
                renewal_actions.append(f'Sent first reminder: {contract.customer_id}')
            
            elif days_until_expiry == 14:
                # 두 번째 알림 (높은 우선순위)
                self.send_renewal_reminder(contract.customer_id, 'second')
                renewal_actions.append(f'Sent second reminder: {contract.customer_id}')
            
            elif days_until_expiry == 7:
                # 세 번째 알림 + 할인 제안
                self.send_renewal_reminder(contract.customer_id, 'final')
                self.send_renewal_discount(contract.customer_id, 0.2)  # 20% 할인
                renewal_actions.append(f'Final reminder + 20% discount: {contract.customer_id}')
            
            elif days_until_expiry == 0:
                # 계약 만료
                self.notify_contract_expired(contract.customer_id)
                renewal_actions.append(f'Contract expired: {contract.customer_id}')
        
        return {
            'total_contracts_expiring': len(contracts),
            'actions': renewal_actions,
            'timestamp': datetime.utcnow().isoformat()
        }
```

---

# 파트 2: 마케팅 자동화 (Week 2-3)

## 2-1. 이메일 캠페인

```python
# apps/backend-api/app/services/marketing_service.py

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from datetime import datetime, timedelta

class MarketingAutomation:
    """마케팅 자동화"""
    
    def __init__(self):
        self.sendgrid = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
    
    def send_onboarding_sequence(self, customer_id: str):
        """온보딩 이메일 시리즈"""
        
        customer = db.query(User).filter(User.id == customer_id).first()
        
        emails = [
            {
                'day': 0,
                'subject': '🎉 SmartInspect 가입 완료!',
                'template': 'welcome',
                'delay_hours': 0
            },
            {
                'day': 1,
                'subject': '⚡ 첫 검사 시작하기 (5분)',
                'template': 'first_inspection',
                'delay_hours': 24
            },
            {
                'day': 3,
                'subject': '💡 AI 모델 커스터마이징 팁',
                'template': 'custom_model_tips',
                'delay_hours': 72
            },
            {
                'day': 7,
                'subject': '🎯 성공 팁: 정확도 95% 달성',
                'template': 'accuracy_tips',
                'delay_hours': 168
            },
            {
                'day': 14,
                'subject': '📊 2주 성과 리포트',
                'template': 'progress_report',
                'delay_hours': 336
            }
        ]
        
        for email in emails:
            self.schedule_email(
                customer.email,
                email['subject'],
                email['template'],
                delay_hours=email['delay_hours']
            )
    
    def send_feature_announcement(self, feature_name: str):
        """신기능 발표"""
        
        # 활성 고객만 선택
        active_customers = db.query(User).filter(
            User.is_active == True
        ).all()
        
        for customer in active_customers:
            self.send_email(
                to_email=customer.email,
                subject=f'🚀 새로운 기능: {feature_name}',
                template='feature_announcement',
                variables={
                    'customer_name': customer.email.split('@')[0],
                    'feature_name': feature_name
                }
            )

# 스케줄 작업
@scheduler.scheduled_job('cron', hour=9, minute=0)  # 매일 9시
def run_onboarding_sequence():
    """온보딩 시퀀스 실행"""
    
    marketing = MarketingAutomation()
    
    # 지난 7일 동안 가입한 고객
    new_customers = db.query(User).filter(
        User.created_at >= datetime.utcnow() - timedelta(days=7)
    ).all()
    
    for customer in new_customers:
        marketing.send_onboarding_sequence(customer.id)
```

## 2-2. SMS & 푸시 알림

```python
# apps/backend-api/app/services/notification_service.py

from twilio.rest import Client
import requests

class NotificationService:
    """푸시 알림 & SMS"""
    
    def __init__(self):
        self.twilio_client = Client(
            os.environ.get('TWILIO_ACCOUNT_SID'),
            os.environ.get('TWILIO_AUTH_TOKEN')
        )
    
    def send_alert_sms(self, phone: str, alert: str):
        """중요 알림 SMS"""
        
        message = self.twilio_client.messages.create(
            body=f'🚨 SmartInspect: {alert}',
            from_='+1234567890',
            to=phone
        )
        
        return message.sid
    
    def send_push_notification(self, user_id: str, title: str, body: str):
        """푸시 알림"""
        
        # Firebase Cloud Messaging
        fcm_token = db.query(FCMToken).filter(
            FCMToken.user_id == user_id
        ).first()
        
        if not fcm_token:
            return
        
        headers = {
            'Authorization': f'Bearer {os.environ.get("FCM_API_KEY")}'
        }
        
        payload = {
            'notification': {
                'title': title,
                'body': body
            },
            'to': fcm_token.token
        }
        
        requests.post(
            'https://fcm.googleapis.com/fcm/send',
            headers=headers,
            json=payload
        )

# 자동 알림 규칙
@scheduler.scheduled_job('interval', minutes=5)
def check_and_notify_alerts():
    """새로운 알림 확인 및 전송"""
    
    alerts = db.query(Alert).filter(
        Alert.notified == False,
        Alert.severity.in_(['critical', 'high'])
    ).all()
    
    notifier = NotificationService()
    
    for alert in alerts:
        device = db.query(Device).filter(Device.id == alert.device_id).first()
        user = db.query(User).filter(User.id == device.user_id).first()
        
        # 이메일
        send_email(user.email, f'Alert: {alert.message}')
        
        # SMS (critical만)
        if alert.severity == 'critical' and user.phone:
            notifier.send_alert_sms(user.phone, alert.message)
        
        # 푸시
        notifier.send_push_notification(user.id, 'Alert', alert.message)
        
        alert.notified = True
        db.commit()
```

---

# 파트 3: MLOps (Model Operations)

## 3-1. 모델 관리 파이프라인

```python
# apps/backend-api/app/services/ml_pipeline.py

import mlflow
import mlflow.pytorch
from mlflow.entities import Metric

class MLPipeline:
    """MLOps 파이프라인"""
    
    def __init__(self):
        mlflow.set_tracking_uri("http://localhost:5000")
        mlflow.set_experiment("smartinspect")
    
    def log_model_training(
        self,
        customer_id: str,
        model_name: str,
        training_data_path: str,
        epochs: int = 100
    ):
        """모델 학습 로깅"""
        
        with mlflow.start_run(run_name=f"{customer_id}_{model_name}"):
            # 파라미터
            mlflow.log_param("customer_id", customer_id)
            mlflow.log_param("model_name", model_name)
            mlflow.log_param("epochs", epochs)
            
            # 모델 학습
            model = self.train_model(training_data_path, epochs)
            
            # 메트릭
            metrics = self.evaluate_model(model)
            for key, value in metrics.items():
                mlflow.log_metric(key, value)
            
            # 모델 저장
            mlflow.pytorch.log_model(model, "model")
            
            # 아티팩트
            mlflow.log_artifact(training_data_path)
            
            return mlflow.active_run().info.run_id
    
    def compare_models(self, run_ids: list[str]):
        """모델 비교"""
        
        comparison = []
        
        for run_id in run_ids:
            run = mlflow.get_run(run_id)
            comparison.append({
                'run_id': run_id,
                'accuracy': run.data.metrics.get('accuracy', 0),
                'precision': run.data.metrics.get('precision', 0),
                'recall': run.data.metrics.get('recall', 0),
                'f1_score': run.data.metrics.get('f1_score', 0)
            })
        
        # 최고 성능 모델
        best_model = max(comparison, key=lambda x: x['f1_score'])
        
        return {
            'comparison': comparison,
            'best_model_id': best_model['run_id'],
            'best_f1_score': best_model['f1_score']
        }
    
    def deploy_model(self, run_id: str, stage: str = 'Production'):
        """모델 배포"""
        
        model_uri = f"runs:/{run_id}/model"
        
        # 모델 등록
        mv = mlflow.register_model(model_uri, "smartinspect")
        
        # 스테이지 전환
        client = mlflow.tracking.MlflowClient()
        client.transition_model_version_stage(
            name="smartinspect",
            version=mv.version,
            stage=stage
        )
        
        return {
            'model_name': 'smartinspect',
            'version': mv.version,
            'stage': stage
        }

# API 엔드포인트
@router.post("/models/train")
async def train_custom_model(customer_id: str, dataset_id: str):
    """커스텀 모델 학습"""
    
    pipeline = MLPipeline()
    
    dataset_path = f"/data/datasets/{dataset_id}"
    
    run_id = await asyncio.to_thread(
        pipeline.log_model_training,
        customer_id,
        f"custom_{customer_id}",
        dataset_path
    )
    
    return {
        'status': 'training_started',
        'run_id': run_id,
        'estimated_time': '30 minutes'
    }

@router.get("/models/history")
async def get_model_history(customer_id: str):
    """고객의 모든 모델 버전"""
    
    pipeline = MLPipeline()
    
    # MLflow에서 조회
    experiment = mlflow.get_experiment_by_name("smartinspect")
    runs = mlflow.search_runs(
        experiment_ids=[experiment.experiment_id],
        filter_string=f"params.customer_id = '{customer_id}'"
    )
    
    return {
        'total_models': len(runs),
        'models': [
            {
                'run_id': run.info.run_id,
                'accuracy': run.data.metrics.get('accuracy', 0),
                'created_at': datetime.fromtimestamp(run.info.start_time / 1000),
                'status': run.info.status
            }
            for run in runs
        ]
    }
```

## 3-2. 모델 버전 관리

```python
# apps/backend-api/app/models/model_registry.py

class ModelVersion(Base):
    __tablename__ = "model_versions"
    
    id = Column(UUID, primary_key=True, default=uuid4)
    customer_id = Column(UUID, ForeignKey('users.id'), nullable=False)
    model_name = Column(String(255), nullable=False)
    version = Column(Integer, nullable=False)
    accuracy = Column(Float, nullable=False)
    precision = Column(Float, nullable=False)
    recall = Column(Float, nullable=False)
    f1_score = Column(Float, nullable=False)
    model_path = Column(String(500), nullable=False)
    training_samples = Column(Integer, nullable=False)
    training_date = Column(DateTime, default=datetime.utcnow)
    deployed_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=False)
    performance_degradation = Column(Float, default=0.0)  # 0-100%
    
    # 성능 모니터링
    avg_inference_time_ms = Column(Float)
    total_predictions = Column(Integer, default=0)
    failed_predictions = Column(Integer, default=0)

@router.get("/models/{customer_id}/versions")
async def get_model_versions(customer_id: str):
    """고객의 모든 모델 버전"""
    
    versions = db.query(ModelVersion).filter(
        ModelVersion.customer_id == customer_id
    ).order_by(ModelVersion.version.desc()).all()
    
    return [
        {
            'version': v.version,
            'accuracy': v.accuracy,
            'f1_score': v.f1_score,
            'training_date': v.training_date.isoformat(),
            'is_active': v.is_active,
            'performance_degradation': v.performance_degradation,
            'total_predictions': v.total_predictions
        }
        for v in versions
    ]

@router.post("/models/{customer_id}/versions/{version_id}/rollback")
async def rollback_model(customer_id: str, version_id: int):
    """이전 버전으로 롤백"""
    
    # 현재 활성 모델
    current = db.query(ModelVersion).filter(
        ModelVersion.customer_id == customer_id,
        ModelVersion.is_active == True
    ).first()
    
    # 롤백할 버전
    target = db.query(ModelVersion).filter(
        ModelVersion.customer_id == customer_id,
        ModelVersion.version == version_id
    ).first()
    
    if not target:
        raise HTTPException(status_code=404, detail="Model version not found")
    
    # 전환
    current.is_active = False
    target.is_active = True
    target.deployed_at = datetime.utcnow()
    
    db.commit()
    
    return {
        'status': 'rollback_completed',
        'from_version': current.version,
        'to_version': target.version
    }
```

---

# 파트 4: SOP (Standard Operating Procedure)

## 4-1. 기술 지원 SOP

```markdown
# 기술 지원 SOP

## 레벨 1: 자동화된 지원 (Tier 1)

### 티켓 분류
- 입수된 모든 티켓은 자동으로 분류
- 우선순위: Critical (1시간), High (4시간), Medium (24시간), Low (72시간)

### 자동 응답
```python
# apps/backend-api/app/services/support_bot.py

class SupportBot:
    """AI 기반 지원 봇"""
    
    def classify_ticket(self, description: str) -> dict:
        """자동 분류"""
        
        keywords = {
            'Critical': ['down', 'crash', 'error 500', 'database'],
            'High': ['slow', 'bug', 'feature not working'],
            'Medium': ['question', 'how to', 'feature request'],
            'Low': ['feedback', 'documentation']
        }
        
        severity = 'Medium'
        for level, kw_list in keywords.items():
            if any(k in description.lower() for k in kw_list):
                severity = level
                break
        
        return {'severity': severity}
    
    def suggest_solution(self, issue: str) -> list[str]:
        """해결책 제안"""
        
        solutions_db = {
            '503 service unavailable': [
                '1. pip install -r requirements-ml.txt 실행',
                '2. 올바른 Python 환경 확인 (which python)',
                '3. 서버 재시작'
            ],
            'slow inference': [
                '1. 이미지 크기 축소 (1280x720 → 640x480)',
                '2. YOLO 신뢰도 낮추기',
                '3. GPU 활성화 (YOLO_DEVICE=cuda)'
            ],
            'out of memory': [
                '1. 모델 크기 축소 (yolov8m → yolov8n)',
                '2. CPU 모드로 변경',
                '3. 배치 크기 감소'
            ]
        }
        
        for key, solutions in solutions_db.items():
            if key.lower() in issue.lower():
                return solutions
        
        return []

# API
@router.post("/support/tickets")
async def create_support_ticket(
    customer_id: str,
    description: str,
    attachments: list[str] = None
):
    """지원 티켓 생성"""
    
    bot = SupportBot()
    
    # 자동 분류
    classification = bot.classify_ticket(description)
    
    # 해결책 제안
    suggestions = bot.suggest_solution(description)
    
    ticket = SupportTicket(
        customer_id=customer_id,
        description=description,
        severity=classification['severity'],
        auto_suggestions=suggestions,
        status='open'
    )
    
    db.add(ticket)
    db.commit()
    
    return {
        'ticket_id': str(ticket.id),
        'severity': classification['severity'],
        'auto_suggestions': suggestions,
        'estimated_response_time': get_response_time(classification['severity'])
    }
```

## 4-2. 영업 SOP

```markdown
# 영업 SOP

## 파이프라인 단계

1️⃣ 리드 생성 (Lead Generation)
   ├─ LinkedIn 아웃리치
   ├─ 콜드 이메일
   ├─ 네트워킹 이벤트
   └─ 추천 (Referral)

2️⃣ 적격 판정 (Lead Qualification)
   ├─ 예산 있음?
   ├─ 의사결정권자?
   ├─ 필요성 있음?
   └─ 시간 적절?

3️⃣ 기회 개발 (Opportunity Development)
   ├─ 15분 콜 (피치)
   ├─ 30분 데모
   ├─ ROI 계산
   └─ 파일럿 제안

4️⃣ 계약 협상 (Negotiation)
   ├─ 가격 조정
   ├─ 조건 협의
   ├─ 계약서 검토
   └─ 서명

5️⃣ 클로징 (Closing)
   ├─ 계약 체결
   ├─ 결제 설정
   ├─ 온보딩 시작
   └─ 성공 팀 핸드오프

## 타겟 고객별 가격

| 크기 | 월 매출 | 가격 | 특징 |
|------|--------|------|------|
| 소규모 | < 50억 | $99 | 셀프 서비스 |
| 중규모 | 50-500억 | $299 | 헌신 지원 |
| 대규모 | 500억+ | $799+ | 커스텀 |

## 기간별 목표

- Month 1: 3명 계약, MRR $300-500
- Month 2: 7명 계약, MRR $1,500
- Month 3: 12명 계약, MRR $3,000
```

---

# 파트 5: 국제 확장 (Month 4-6)

## 5-1. 시장 진출 순서

```
1️⃣ 한국 (현재)
   - 시장 규모: $5B
   - 경쟁: 낮음
   - 시간: 3개월

2️⃣ 일본 (Month 4)
   - 시장 규모: $10B
   - 경쟁: 중간
   - 시간: 2개월
   - 전략: 현지 파트너

3️⃣ 미국 (Month 5)
   - 시장 규모: $50B
   - 경쟁: 높음
   - 시간: 3개월
   - 전략: 엔젤 투자자

4️⃣ 유럽 (Month 6)
   - 시장 규모: $15B
   - 경쟁: 높음
   - 규제: GDPR
   - 시간: 4개월
```

## 5-2. 국제화 기술

```python
# apps/frontend/src/i18n/translations.ts

export const translations = {
  ko: {
    dashboard: '대시보드',
    inspections: '검사',
    settings: '설정',
    "Inspection successful": "검사 성공",
    "Defect detected": "결함 감지"
  },
  ja: {
    dashboard: 'ダッシュボード',
    inspections: '検査',
    settings: '設定',
    "Inspection successful": "検査成功",
    "Defect detected": "欠陥検出"
  },
  en: {
    dashboard: 'Dashboard',
    inspections: 'Inspections',
    settings: 'Settings',
    "Inspection successful": "Inspection successful",
    "Defect detected": "Defect detected"
  }
};

// 사용
import { useTranslation } from 'react-i18next';

export const MyComponent = () => {
  const { t } = useTranslation();
  
  return <h1>{t('dashboard')}</h1>;
};
```

## 5-3. 규정 준수 (Compliance)

```markdown
# 국가별 규정 준수

## 한국 (POPIA)
- 개인정보 보호: ✓
- 데이터 암호화: ✓
- 동의 취득: ✓

## 일본 (APPI)
- 개인정보 보호: ✓
- 현지 서버 필요: ✓
- 데이터 이전 제한: ✓

## 미국
- SOC 2 준수: ✓
- GDPR 유사: X
- HIPAA (의료용): Optional

## 유럽 (GDPR)
- 데이터 보호: ✓✓✓
- DPA 필수: ✓
- 개인정보 삭제: ✓
- 규제 기관 신고: ✓
```

---

# 파트 6: 최종 체크리스트 (Month 1-3)

```
📊 Month 1 (웹캠 실시간 비전 완성)
├─ [✓] MVP 완성
├─ [✓] 웹캠 실시간 YOLO/Mask R-CNN
├─ [✓] 프로덕션 배포
└─ [ ] 초기 고객 1명

📈 Month 2 (초기 고객 확보)
├─ [ ] 고객 3-5명 확보
├─ [ ] MRR $500-1K
├─ [ ] NPS 50+ 달성
├─ [ ] Head of Sales 채용
├─ [ ] 온보딩 SOP 완성
└─ [ ] 마케팅 자동화 구축

🚀 Month 3 (확장 준비)
├─ [ ] 고객 10명 달성
├─ [ ] MRR $3K 달성
├─ [ ] MLOps 파이프라인
├─ [ ] 모델 버전 관리
├─ [ ] Pre-Seed 펀딩 $250K
├─ [ ] 엑셀러레이터 선발
└─ [ ] 일본 시장 진출 계획

💰 재무 목표
├─ Month 1: MRR $0 → $500
├─ Month 2: MRR $500 → $1.5K
└─ Month 3: MRR $1.5K → $3K

👥 팀 구성
├─ Month 1: 1명 (Founder)
├─ Month 2: 3명 (+ Sales, CSM)
└─ Month 3: 5명 (+ 2x Dev, Ops)

📚 문서 완성
├─ [✓] 기술 문서
├─ [ ] 영업 자료
├─ [ ] 고객 SOP
├─ [ ] 팀 핸드북
└─ [ ] 투자자 Deck
```

---

# 🎯 이 주의 액션 아이템

```
Monday-Tuesday: 프로덕션 배포
├─ [ ] GCP Cloud Run 설정
├─ [ ] 도메인 + SSL
└─ [ ] 모니터링 대시보드

Wednesday-Thursday: 고객 영업
├─ [ ] LinkedIn 100명 연락
├─ [ ] 콜드 이메일 50개
└─ [ ] 미팅 5개 일정

Friday: 내부 준비
├─ [ ] 온보딩 프로세스 준비
├─ [ ] 계약서 템플릿
└─ [ ] 가격 책정 최종화

Weekend: 마케팅 구성
├─ [ ] 이메일 템플릿 작성
├─ [ ] 자동화 규칙 설정
└─ [ ] Slack/Discord 설정
```

---

**Month 2-3 성공하면 Series A 펀딩 가능! 🚀**

**지금 바로 시작하세요!** 💪
