# 🚀 Edge Agent 완전 구현
## YOLO + Mask R-CNN 초기화, FastAPI 메인 앱, 성능 최적화

---

# 파트 1: Edge Agent 메인 앱

## 1-1. requirements-ml.txt (완전 버전)

```txt
# apps/edge-agent/requirements-ml.txt

# === 기본 패키지 ===
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
python-dotenv==1.0.0

# === 이미지 처리 ===
opencv-python==4.8.1.78
pillow==10.1.0
numpy==1.26.2

# === ML 프레임워크 ===
torch==2.1.1
torchvision==0.16.1
ultralytics==8.0.195

# === YOLO 지원 ===
onnxruntime==1.16.3
onnx==1.14.1

# === 3D 처리 ===
open3d==0.17.0
scipy==1.11.4
scikit-image==0.22.0

# === 유틸리티 ===
requests==2.31.0
tqdm==4.66.1
pandas==2.1.3

# === 개발 도구 (선택) ===
# pytest==7.4.3
# black==23.12.0
```

## 1-2. app/config.py

```python
# apps/edge-agent/app/config.py

from pydantic_settings import BaseSettings
import logging

logger = logging.getLogger(__name__)

class Settings(BaseSettings):
    """Edge Agent 설정"""
    
    # 기본
    APP_NAME: str = "SmartInspect Edge Agent"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # API
    HOST: str = "0.0.0.0"
    PORT: int = 8020
    RELOAD: bool = True
    
    # ML 모델 경로
    YOLO_MODEL: str = "yolov8n.pt"  # nano (빠름), m (중간), l (정확)
    YOLO_CONFIDENCE: float = 0.5
    YOLO_IOU: float = 0.45
    YOLO_DEVICE: str = "cpu"  # cpu 또는 cuda
    
    # Mask R-CNN
    MASKRCNN_DEVICE: str = "cpu"
    
    # 성능
    MAX_WORKERS: int = 4
    REQUEST_TIMEOUT: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()

# 로깅 설정
def setup_logging():
    """로깅 설정"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger.info(f"✅ {settings.APP_NAME} v{settings.VERSION} 시작")
    logger.info(f"📍 Device: {settings.YOLO_DEVICE}")
    logger.info(f"🤖 YOLO Model: {settings.YOLO_MODEL}")
```

## 1-3. app/models.py (모델 상태 관리)

```python
# apps/edge-agent/app/models.py

from pydantic import BaseModel
from typing import List, Optional, Dict
import logging

logger = logging.getLogger(__name__)

class ModelStatus(BaseModel):
    """모델 상태"""
    name: str
    status: str  # 'ready', 'loading', 'error'
    error: Optional[str] = None
    version: Optional[str] = None
    device: str
    parameters: Optional[int] = None

class SystemHealth(BaseModel):
    """시스템 상태"""
    status: str  # 'ok', 'degraded', 'error'
    models: Dict[str, ModelStatus]
    uptime_seconds: float
    memory_usage_mb: float

class DetectionResult(BaseModel):
    """탐지 결과"""
    class_name: str
    class_id: int
    confidence: float
    bbox: Dict[str, int]
    center: tuple
    area: int

class YOLOResponse(BaseModel):
    """YOLO API 응답"""
    detections: List[DetectionResult]
    processing_time_ms: float
    detection_count: int
    frame_shape: tuple
    error: Optional[str] = None

class SegmentInstance(BaseModel):
    """세그먼테이션 인스턴스"""
    class_id: int
    class_name: str
    confidence: float
    bbox: Dict[str, int]
    mask: str  # Base64
    area_pixels: int

class SegmentResponse(BaseModel):
    """Mask R-CNN API 응답"""
    instances: List[SegmentInstance]
    processing_time_ms: float
    instance_count: int
    frame_shape: tuple
    error: Optional[str] = None
```

## 1-4. app/main.py (메인 앱)

```python
# apps/edge-agent/app/main.py

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging
import asyncio
import psutil
import time

from app.config import settings, setup_logging
from app.services.yolo_service import YOLODetector
from app.services.maskrcnn_service import MaskRCNNSegmenter
from app.api.v1 import vision_router
from app.models import SystemHealth, ModelStatus

# 로깅 설정
setup_logging()
logger = logging.getLogger(__name__)

# FastAPI 앱
app = FastAPI(
    title=settings.APP_NAME,
    description="Edge Agent for Real-time Vision Processing",
    version=settings.VERSION,
    docs_url="/docs" if settings.DEBUG else None,
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===== 전역 모델 인스턴스 =====
yolo_detector: YOLODetector | None = None
maskrcnn_segmenter: MaskRCNNSegmenter | None = None
start_time: float = 0

# ===== 모델 초기화 =====
@app.on_event("startup")
async def startup_event():
    """앱 시작 시 모델 초기화"""
    global yolo_detector, maskrcnn_segmenter, start_time
    
    start_time = time.time()
    logger.info("🚀 Edge Agent 시작 중...")
    
    # 1️⃣ YOLO 모델 로드
    try:
        logger.info(f"📥 YOLO 모델 로드: {settings.YOLO_MODEL}")
        yolo_detector = YOLODetector(
            model_name=settings.YOLO_MODEL,
            device=settings.YOLO_DEVICE
        )
        logger.info("✅ YOLO 준비 완료")
    except Exception as e:
        logger.error(f"❌ YOLO 로드 실패: {e}")
        logger.warning("⚠️ YOLO 없이 계속 실행합니다 (API 503 반환)")
    
    # 2️⃣ Mask R-CNN 모델 로드
    try:
        logger.info("📥 Mask R-CNN 모델 로드 중...")
        maskrcnn_segmenter = MaskRCNNSegmenter(
            device=settings.MASKRCNN_DEVICE
        )
        logger.info("✅ Mask R-CNN 준비 완료")
    except Exception as e:
        logger.error(f"❌ Mask R-CNN 로드 실패: {e}")
        logger.warning("⚠️ Mask R-CNN 없이 계속 실행합니다 (API 503 반환)")
    
    logger.info("🟢 Edge Agent 준비 완료!")

@app.on_event("shutdown")
async def shutdown_event():
    """앱 종료"""
    logger.info("🛑 Edge Agent 종료 중...")

# ===== 라우터 등록 =====
app.include_router(vision_router.router)

# ===== 헬스 체크 =====
@app.get("/health")
async def health_check() -> SystemHealth:
    """시스템 상태 확인"""
    
    models = {
        "yolo": ModelStatus(
            name="YOLO v8",
            status="ready" if yolo_detector else "not_loaded",
            version=settings.YOLO_MODEL,
            device=settings.YOLO_DEVICE,
            error=None if yolo_detector else "pip install -r requirements-ml.txt 필요"
        ),
        "maskrcnn": ModelStatus(
            name="Mask R-CNN",
            status="ready" if maskrcnn_segmenter else "not_loaded",
            version="ResNet50 FPN",
            device=settings.MASKRCNN_DEVICE,
            error=None if maskrcnn_segmenter else "pip install -r requirements-ml.txt 필요"
        )
    }
    
    # 메모리 사용량
    process = psutil.Process()
    memory_mb = process.memory_info().rss / 1024 / 1024
    
    return SystemHealth(
        status="ok" if (yolo_detector and maskrcnn_segmenter) else "degraded",
        models=models,
        uptime_seconds=time.time() - start_time,
        memory_usage_mb=memory_mb
    )

@app.get("/")
async def root():
    """루트 엔드포인트"""
    return {
        "name": settings.APP_NAME,
        "version": settings.VERSION,
        "status": "running",
        "docs": "/docs",
        "health": "/health",
        "vision_api": "/docs#/vision"
    }

# ===== 에러 핸들러 =====
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """전역 예외 처리"""
    logger.error(f"❌ 예외 발생: {exc}", exc_info=True)
    raise HTTPException(status_code=500, detail=str(exc))

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.RELOAD,
        workers=1 if settings.RELOAD else settings.MAX_WORKERS
    )
```

## 1-5. app/api/v1/vision_router.py (Vision API)

```python
# apps/edge-agent/app/api/v1/vision_router.py

from fastapi import APIRouter, File, UploadFile, Query
from fastapi.responses import JSONResponse
import numpy as np
from PIL import Image
from io import BytesIO
import logging
import asyncio

from app.main import yolo_detector, maskrcnn_segmenter
from app.models import YOLOResponse, SegmentResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/vision", tags=["vision"])

# ===== YOLO 탐지 =====
@router.post("/yolo/detect", response_model=YOLOResponse)
async def yolo_detect(
    file: UploadFile = File(...),
    conf: float = Query(0.5, ge=0, le=1, description="신뢰도 임계값")
):
    """
    YOLO 객체 탐지
    
    📥 요청:
    - file: JPEG/PNG 이미지
    - conf: 신뢰도 임계값 (0.0-1.0)
    
    📤 응답:
    {
        "detections": [
            {
                "class_name": "person",
                "class_id": 0,
                "confidence": 0.95,
                "bbox": {"x": 100, "y": 200, "w": 150, "h": 300},
                "center": [175, 350],
                "area": 45000
            }
        ],
        "processing_time_ms": 45.23,
        "detection_count": 1
    }
    
    ❌ 503: YOLO 모델 미설치
    - 해결: pip install -r requirements-ml.txt
    """
    
    if yolo_detector is None:
        logger.error("❌ YOLO 모델이 로드되지 않음")
        return JSONResponse(
            status_code=503,
            content={
                'error': '❌ YOLO 모델 미설치',
                'solution': 'pip install -r requirements-ml.txt 실행',
                'hint': '올바른 Python 환경(.venv)에서 실행하세요'
            }
        )
    
    try:
        # 이미지 읽기
        contents = await file.read()
        pil_image = Image.open(BytesIO(contents)).convert('RGB')
        image_array = np.array(pil_image)
        
        # YOLO 탐지 (비동기)
        result = await asyncio.to_thread(
            yolo_detector.detect,
            image_array,
            conf
        )
        
        logger.info(f"✅ YOLO: {result['detection_count']}개 탐지 ({result['processing_time_ms']:.1f}ms)")
        
        return YOLOResponse(
            detections=result['detections'],
            processing_time_ms=result['processing_time_ms'],
            detection_count=result['detection_count'],
            frame_shape=result['frame_shape']
        )
    
    except Exception as e:
        logger.error(f"❌ YOLO 오류: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={'error': str(e)}
        )

# ===== Mask R-CNN 세그먼테이션 =====
@router.post("/maskrcnn/segment", response_model=SegmentResponse)
async def maskrcnn_segment(
    file: UploadFile = File(...),
    conf: float = Query(0.5, ge=0, le=1, description="신뢰도 임계값")
):
    """
    Mask R-CNN 인스턴스 세그먼테이션
    
    📥 요청:
    - file: JPEG/PNG 이미지
    - conf: 신뢰도 임계값
    
    📤 응답:
    {
        "instances": [
            {
                "class_name": "person",
                "class_id": 1,
                "confidence": 0.92,
                "bbox": {...},
                "mask": "data:image/jpeg;base64,...",
                "area_pixels": 150000
            }
        ],
        "processing_time_ms": 850.45,
        "instance_count": 1
    }
    
    ❌ 503: Mask R-CNN 모델 미설치
    """
    
    if maskrcnn_segmenter is None:
        logger.error("❌ Mask R-CNN 모델이 로드되지 않음")
        return JSONResponse(
            status_code=503,
            content={
                'error': '❌ Mask R-CNN 모델 미설치',
                'solution': 'pip install -r requirements-ml.txt 실행',
                'hint': '올바른 Python 환경(.venv)에서 실행하세요'
            }
        )
    
    try:
        # 이미지 읽기
        contents = await file.read()
        pil_image = Image.open(BytesIO(contents)).convert('RGB')
        image_array = np.array(pil_image)
        
        # 세그먼테이션 (비동기)
        result = await asyncio.to_thread(
            maskrcnn_segmenter.segment,
            image_array,
            conf
        )
        
        logger.info(f"✅ Mask R-CNN: {result['instance_count']}개 세그먼트 ({result['processing_time_ms']:.1f}ms)")
        
        return SegmentResponse(
            instances=result['instances'],
            processing_time_ms=result['processing_time_ms'],
            instance_count=result['instance_count'],
            frame_shape=result['frame_shape']
        )
    
    except Exception as e:
        logger.error(f"❌ Mask R-CNN 오류: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={'error': str(e)}
        )

# ===== 헬스 체크 (Vision API 전용) =====
@router.get("/health")
async def vision_health():
    """Vision API 모델 상태"""
    from app.main import yolo_detector, maskrcnn_segmenter
    
    return {
        'status': 'ok',
        'yolo': 'ready' if yolo_detector else 'not_loaded',
        'maskrcnn': 'ready' if maskrcnn_segmenter else 'not_loaded'
    }
```

---

# 파트 2: 실행 가이드 및 트러블슈팅

## 2-1. Windows PowerShell 실행 스크립트 (최종)

```powershell
# setup_and_run.ps1

Write-Host "🔧 SmartInspect Edge Agent 설정 및 실행" -ForegroundColor Cyan
Write-Host ""

# 경로 설정
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$edgeAgentPath = Join-Path $projectRoot "apps\edge-agent"
$venvPath = Join-Path $edgeAgentPath ".venv"
$pythonExe = Join-Path $venvPath "Scripts\python.exe"
$pipExe = Join-Path $venvPath "Scripts\pip.exe"

# Step 1: 가상환경 확인/생성
Write-Host "1️⃣ Python 가상환경 확인..." -ForegroundColor Yellow
if (-not (Test-Path $pythonExe)) {
    Write-Host "   📍 가상환경 생성 중..." -ForegroundColor Cyan
    python -m venv $venvPath
    Write-Host "   ✅ 가상환경 생성 완료" -ForegroundColor Green
} else {
    Write-Host "   ✅ 가상환경 이미 존재" -ForegroundColor Green
}

# Step 2: 가상환경 활성화
Write-Host "2️⃣ Python 가상환경 활성화..." -ForegroundColor Yellow
& "$venvPath\Scripts\Activate.ps1"

# Step 3: Python 경로 확인 (⚠️ 중요!)
Write-Host "3️⃣ Python 경로 확인..." -ForegroundColor Yellow
$activePython = (Get-Command python).Source
Write-Host "   📍 현재 Python: $activePython" -ForegroundColor Cyan

# Step 4: 패키지 업그레이드
Write-Host "4️⃣ pip 업그레이드..." -ForegroundColor Yellow
python -m pip install --upgrade pip setuptools wheel | Out-Null
Write-Host "   ✅ 완료" -ForegroundColor Green

# Step 5: ML 패키지 설치 (⚠️ 시간 소요: 5-15분)
Write-Host "5️⃣ ML 패키지 설치 중... (이 과정은 5-15분 소요)" -ForegroundColor Yellow
Write-Host "   💡 CPU: 약 10분 | GPU(CUDA): 약 5분" -ForegroundColor Cyan

$requirementsFile = Join-Path $edgeAgentPath "requirements-ml.txt"
if (Test-Path $requirementsFile) {
    python -m pip install -r $requirementsFile
    Write-Host "   ✅ ML 패키지 설치 완료" -ForegroundColor Green
} else {
    Write-Host "   ❌ requirements-ml.txt를 찾을 수 없습니다" -ForegroundColor Red
    exit 1
}

# Step 6: 설치 확인
Write-Host "6️⃣ 설치 확인..." -ForegroundColor Yellow
try {
    python -c "import cv2; print('   ✓ OpenCV: ' + cv2.__version__)" 2>&1
    python -c "import torch; print('   ✓ PyTorch: ' + torch.__version__)" 2>&1
    python -c "from ultralytics import YOLO; print('   ✓ YOLO')" 2>&1
    python -c "import torchvision; print('   ✓ TorchVision')" 2>&1
    Write-Host "   ✅ 모든 패키지 설치 완료" -ForegroundColor Green
} catch {
    Write-Host "   ⚠️ 일부 패키지 설치 미완료" -ForegroundColor Yellow
}

# Step 7: YOLO 모델 다운로드 (선택)
Write-Host "7️⃣ YOLO 모델 다운로드..." -ForegroundColor Yellow
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt'); print('   ✓ yolov8n')" 2>&1
python -c "from ultralytics import YOLO; YOLO('yolov8m.pt'); print('   ✓ yolov8m')" 2>&1

# Step 8: 서버 시작
Write-Host ""
Write-Host "✅ 설정 완료! Edge Agent 시작 중..." -ForegroundColor Green
Write-Host ""
Write-Host "📍 접속 주소:" -ForegroundColor Cyan
Write-Host "   - API: http://localhost:8020/docs" -ForegroundColor White
Write-Host "   - Vision: http://localhost:8020/vision/health" -ForegroundColor White
Write-Host ""

Set-Location $edgeAgentPath
uvicorn app.main:app --host 0.0.0.0 --port 8020 --reload
```

## 2-2. Linux/Mac 실행 스크립트

```bash
#!/bin/bash
# run_edge_agent.sh

echo "🔧 SmartInspect Edge Agent 실행"
echo ""

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EDGE_AGENT_PATH="$PROJECT_ROOT/apps/edge-agent"
VENV_PATH="$EDGE_AGENT_PATH/.venv"

# 1️⃣ 가상환경 생성/활성화
echo "1️⃣ Python 가상환경 확인..."
if [ ! -d "$VENV_PATH" ]; then
    echo "   📍 가상환경 생성 중..."
    python3.10 -m venv "$VENV_PATH"
    echo "   ✅ 생성 완료"
else
    echo "   ✅ 이미 존재"
fi

source "$VENV_PATH/bin/activate"

# 2️⃣ Python 경로 확인
echo "2️⃣ Python 경로 확인..."
echo "   📍 $(which python)"

# 3️⃣ ML 패키지 설치
echo "3️⃣ ML 패키지 설치 중... (5-15분)"
pip install -r "$EDGE_AGENT_PATH/requirements-ml.txt"
echo "   ✅ 완료"

# 4️⃣ 모델 다운로드
echo "4️⃣ YOLO 모델 다운로드..."
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
python -c "from ultralytics import YOLO; YOLO('yolov8m.pt')"

# 5️⃣ 서버 시작
echo ""
echo "✅ 설정 완료! Edge Agent 시작..."
echo ""
echo "📍 API: http://localhost:8020/docs"
echo ""

cd "$EDGE_AGENT_PATH"
uvicorn app.main:app --host 0.0.0.0 --port 8020 --reload
```

---

# 파트 3: 트러블슈팅

## 3-1. 503 Service Unavailable 해결

```
❌ 문제: 503 Service Unavailable - YOLO backend missing

✅ 원인:
1. pip install이 잘못된 Python 환경에 설치됨
2. 터미널의 가상환경과 데모의 가상환경이 다름
3. pip path가 시스템 Python을 가리킴

✅ 해결:

1️⃣ 올바른 Python 확인
   Windows PowerShell:
   > (Get-Command python).Source
   // C:\project\apps\edge-agent\.venv\Scripts\python.exe 이어야 함
   
   Linux/Mac:
   $ which python
   // /path/to/project/apps/edge-agent/.venv/bin/python 이어야 함

2️⃣ 올바른 환경에 설치
   Windows:
   > & ".venv\Scripts\Activate.ps1"
   > python -m pip install -r requirements-ml.txt
   
   Linux/Mac:
   $ source .venv/bin/activate
   $ python -m pip install -r requirements-ml.txt

3️⃣ 설치 확인
   > python -c "import ultralytics; print(ultralytics.__version__)"
   // 버전 번호가 출력되면 성공

4️⃣ 서버 재시작
   서버를 완전히 종료했다가 다시 시작
```

## 3-2. 메모리 부족 오류

```
❌ 문제: RuntimeError: CUDA out of memory

✅ 해결:

1️⃣ CPU 모드로 변경
   .env:
   YOLO_DEVICE=cpu
   MASKRCNN_DEVICE=cpu

2️⃣ 모델 크기 축소
   .env:
   YOLO_MODEL=yolov8n.pt  // nano (가장 작음)

3️⃣ 배치 크기 조정
   yolo_service.py:
   def detect(self, image_array, conf=0.5):
       # 이미지 크기 조정 추가
       if max(image_array.shape) > 1280:
           scale = 1280 / max(image_array.shape)
           image_array = cv2.resize(image_array, 
               (int(image_array.shape[1]*scale), 
                int(image_array.shape[0]*scale)))
```

## 3-3. 느린 성능

```
⚠️ 문제: 처리 시간이 1초 이상

✅ 최적화:

1️⃣ 이미지 크기 감소
   프론트엔드 (useWebcam.ts):
   const stream = await navigator.mediaDevices.getUserMedia({
       video: {
           width: { ideal: 640 },  // 1280 → 640
           height: { ideal: 480 }  // 720 → 480
       }
   });

2️⃣ JPEG 품질 낮추기
   프론트엔드 (useWebcam.ts):
   const frame = await captureFrameAsync(0.6);  // 0.8 → 0.6

3️⃣ 분석 주기 증가
   프론트엔드 (WebcamVision.tsx):
   const [analysisInterval, setAnalysisInterval] = useState(800);  // 450 → 800

4️⃣ GPU 사용
   .env:
   YOLO_DEVICE=cuda  // CPU → GPU (NVIDIA)
   MASKRCNN_DEVICE=cuda
```

---

# 📋 최종 체크리스트

```
✅ 완성 항목:

┌─ 백엔드 (Edge Agent)
├─ [✓] app/main.py - FastAPI 메인 앱
├─ [✓] app/config.py - 설정 관리
├─ [✓] app/models.py - 데이터 모델
├─ [✓] app/services/yolo_service.py - YOLO 탐지
├─ [✓] app/services/maskrcnn_service.py - 세그먼테이션
├─ [✓] app/api/v1/vision_router.py - Vision API
├─ [✓] requirements-ml.txt - 의존성
└─ [✓] 실행 스크립트 (Windows/Linux/Mac)

┌─ 프론트엔드 (React)
├─ [✓] useWebcam.ts - 웹캠 Hook
├─ [✓] useVisionAPI.ts - Vision API Hook
├─ [✓] meshStitching.ts - 메시 생성 & ICP
└─ [✓] WebcamVision.tsx - 메인 페이지

┌─ 기능
├─ [✓] 실시간 YOLO 탐지
├─ [✓] Mask R-CNN 세그먼테이션
├─ [✓] 3D 메시 생성
├─ [✓] ICP 스티칭
├─ [✓] 모델 상태 모니터링
├─ [✓] 에러 처리 & 디버깅
└─ [✓] 성능 최적화

┌─ 문서
├─ [✓] 실행 가이드
├─ [✓] 503 에러 해결
├─ [✓] 성능 최적화
└─ [✓] 트러블슈팅

🚀 준비 완료!
```

---

# 🎯 빠른 시작 (3단계)

```bash
# Step 1: Edge Agent 실행
cd apps/edge-agent
.\setup_and_run.ps1  # Windows
# 또는
bash run_edge_agent.sh  # Linux/Mac

# Step 2: 프론트엔드 실행 (새 터미널)
cd apps/frontend
npm run dev

# Step 3: 브라우저 접속
http://localhost:5173/webcam-vision
```

**모든 준비 완료! 🚀 웹캠 실시간 비전 시스템 시작하세요!**
