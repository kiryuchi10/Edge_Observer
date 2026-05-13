# 🎥 웹캠 실시간 비전: YOLO + Mask R-CNN + ICP 스티칭
## 브라우저 웹캠 → Edge Agent → 3D 메시 스티칭 완전 구현

---

# 파트 1: 환경 설정 & 503 에러 해결

## 1-1. Windows PowerShell 설정 (demo_stack_windows.ps1)

```powershell
# demo_stack_windows.ps1 (수정된 버전)

# 프로젝트 루트
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$edgeAgentPath = Join-Path $projectRoot "apps\edge-agent"
$venvPath = Join-Path $edgeAgentPath ".venv"

# 1️⃣ 올바른 Python 환경 활성화
Write-Host "🐍 Python 환경 확인..." -ForegroundColor Cyan
$pythonExe = Join-Path $venvPath "Scripts\python.exe"

if (-not (Test-Path $pythonExe)) {
    Write-Host "❌ 가상환경이 없습니다. 생성 중..." -ForegroundColor Red
    python -m venv $venvPath
}

# 2️⃣ 가상환경 활성화
Write-Host "✅ 가상환경 활성화..." -ForegroundColor Green
& "$venvPath\Scripts\Activate.ps1"

# 3️⃣ Python 경로 확인 (중요!)
Write-Host "📍 현재 Python 경로:" -ForegroundColor Yellow
$activePython = (Get-Command python).Source
Write-Host $activePython -ForegroundColor Cyan

# 4️⃣ 기본 패키지 설치
Write-Host "📦 기본 패키지 설치..." -ForegroundColor Cyan
pip install --upgrade pip setuptools wheel

# 5️⃣ 코어 패키지
pip install fastapi uvicorn python-dotenv pydantic sqlalchemy psycopg2-binary

# 6️⃣ 이미지 & 웹 관련
pip install opencv-python pillow numpy requests

# 7️⃣ ML 패키지 (YOLO + Mask R-CNN) - 시간 소요
Write-Host "🤖 머신러닝 패키지 설치 (약 5-10분)..." -ForegroundColor Magenta
pip install torch torchvision ultralytics

# 8️⃣ 3D 처리 & 메시
pip install open3d scipy scikit-image

# 9️⃣ 모델 다운로드 (선택사항)
Write-Host "⬇️ YOLO 모델 다운로드..." -ForegroundColor Cyan
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
python -c "from ultralytics import YOLO; YOLO('yolov8m.pt')"

# 🔟 설치 확인
Write-Host "✅ 설치 확인..." -ForegroundColor Green
python -c "import cv2; print('✓ OpenCV:', cv2.__version__)"
python -c "import torch; print('✓ PyTorch:', torch.__version__)"
python -c "import ultralytics; print('✓ YOLO:', ultralytics.__version__)"
python -c "import torchvision; print('✓ TorchVision:', torchvision.__version__)"

# 1️⃣1️⃣ FastAPI 서버 시작
Write-Host "🚀 Edge Agent 시작..." -ForegroundColor Green
Set-Location $edgeAgentPath
uvicorn app.main:app --host 0.0.0.0 --port 8020 --reload

# 정리
Write-Host "✅ 데모 완료!" -ForegroundColor Green
```

## 1-2. Linux/Mac 설정 (setup_edge_agent.sh)

```bash
#!/bin/bash

# setup_edge_agent.sh

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EDGE_AGENT_PATH="$PROJECT_ROOT/apps/edge-agent"
VENV_PATH="$EDGE_AGENT_PATH/.venv"

echo "🐍 Python 환경 설정..."

# 1️⃣ 가상환경 생성
if [ ! -d "$VENV_PATH" ]; then
    echo "📍 가상환경 생성 중..."
    python3.10 -m venv "$VENV_PATH"
fi

# 2️⃣ 가상환경 활성화
source "$VENV_PATH/bin/activate"

# 3️⃣ Python 경로 확인
echo "📍 현재 Python 경로:"
which python

# 4️⃣ 패키지 업그레이드
pip install --upgrade pip setuptools wheel

# 5️⃣ 기본 패키지
pip install fastapi uvicorn python-dotenv pydantic sqlalchemy psycopg2-binary

# 6️⃣ 이미지 & 웹
pip install opencv-python pillow numpy requests

# 7️⃣ ML 패키지 (시간 소요)
echo "🤖 머신러닝 패키지 설치 (약 5-10분)..."
pip install torch torchvision ultralytics

# 8️⃣ 3D 처리
pip install open3d scipy scikit-image

# 9️⃣ 모델 다운로드
echo "⬇️ YOLO 모델 다운로드..."
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
python -c "from ultralytics import YOLO; YOLO('yolov8m.pt')"

# 🔟 설치 확인
echo "✅ 설치 확인..."
python -c "import cv2; print('✓ OpenCV:', cv2.__version__)"
python -c "import torch; print('✓ PyTorch:', torch.__version__)"
python -c "import ultralytics; print('✓ YOLO:', ultralytics.__version__)"

echo "✅ 설정 완료!"
echo ""
echo "🚀 서버 시작:"
echo "cd $EDGE_AGENT_PATH"
echo "uvicorn app.main:app --host 0.0.0.0 --port 8020 --reload"
```

## 1-3. requirements-ml.txt

```txt
# Edge Agent ML 의존성

# 기본
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
python-dotenv==1.0.0

# 이미지 처리
opencv-python==4.8.1.78
pillow==10.1.0
numpy==1.26.2

# ML 프레임워크
torch==2.1.1
torchvision==0.16.1
ultralytics==8.0.195

# YOLO 추가 지원
onnxruntime==1.16.3
onnx==1.14.1

# 3D 처리 & 메시
open3d==0.17.0
scipy==1.11.4
scikit-image==0.22.0

# 데이터 처리
pandas==2.1.3

# 유틸
requests==2.31.0
tqdm==4.66.1
```

---

# 파트 2: Edge Agent 백엔드 구현

## 2-1. YOLO 탐지 서비스

```python
# apps/edge-agent/app/services/yolo_service.py

import cv2
import numpy as np
from ultralytics import YOLO
from typing import Dict, List, Tuple
import logging
import time

logger = logging.getLogger(__name__)

class YOLODetector:
    """실시간 YOLO 탐지"""
    
    def __init__(self, model_name: str = "yolov8n.pt"):
        """
        Args:
            model_name: yolov8n (빠름), yolov8m (중간), yolov8l (정확)
        """
        try:
            self.model = YOLO(model_name)
            self.model_name = model_name
            logger.info(f"✅ YOLO 모델 로드: {model_name}")
        except Exception as e:
            logger.error(f"❌ YOLO 모델 로드 실패: {e}")
            raise
    
    def detect(
        self,
        image_array: np.ndarray,
        conf: float = 0.5,
        iou: float = 0.45
    ) -> Dict:
        """
        이미지에서 객체 탐지
        
        Args:
            image_array: RGB 이미지 배열 (HxWx3)
            conf: 신뢰도 임계값 (0-1)
            iou: NMS IoU 임계값
        
        Returns:
            {
                'detections': [
                    {
                        'class_name': str,
                        'class_id': int,
                        'confidence': float,
                        'bbox': {'x': int, 'y': int, 'w': int, 'h': int},
                        'center': (int, int),
                        'area': int
                    }
                ],
                'processing_time_ms': float,
                'frame_shape': (h, w, c)
            }
        """
        
        start_time = time.time()
        
        try:
            # YOLO 추론
            results = self.model(image_array, conf=conf, iou=iou, verbose=False)
            
            detections = []
            for result in results:
                for box in result.boxes:
                    # 좌표 추출
                    x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                    width = x2 - x1
                    height = y2 - y1
                    center_x = (x1 + x2) // 2
                    center_y = (y1 + y2) // 2
                    
                    # 클래스 정보
                    class_id = int(box.cls[0])
                    class_name = self.model.names[class_id]
                    confidence = float(box.conf[0])
                    
                    detections.append({
                        'class_name': class_name,
                        'class_id': class_id,
                        'confidence': round(confidence, 4),
                        'bbox': {
                            'x': x1,
                            'y': y1,
                            'w': width,
                            'h': height
                        },
                        'center': (center_x, center_y),
                        'area': width * height
                    })
            
            processing_time = (time.time() - start_time) * 1000
            
            return {
                'detections': detections,
                'processing_time_ms': round(processing_time, 2),
                'frame_shape': image_array.shape,
                'detection_count': len(detections)
            }
        
        except Exception as e:
            logger.error(f"❌ YOLO 탐지 오류: {e}")
            return {
                'detections': [],
                'processing_time_ms': (time.time() - start_time) * 1000,
                'frame_shape': image_array.shape,
                'error': str(e)
            }
    
    def get_skeleton_hints(
        self,
        detections: List[Dict]
    ) -> Dict:
        """
        탐지된 객체의 스켈레톤 힌트 (의인화 객체의 키포인트 위치)
        
        Returns:
            {
                'keypoints': [
                    {
                        'detection_id': int,
                        'type': 'person' | 'hand' | 'pose',
                        'points': [(x, y, confidence), ...]
                    }
                ]
            }
        """
        
        skeleton_hints = []
        
        for i, detection in enumerate(detections):
            if detection['class_name'].lower() == 'person':
                # 간단한 스켈레톤 힌트 (의인화 객체의 주요 포인트)
                bbox = detection['bbox']
                center = detection['center']
                
                # 머리, 몸, 팔, 다리 근사
                points = [
                    (center[0], bbox['y'] + bbox['h']//4, 0.9),  # 머리
                    (center[0], bbox['y'] + bbox['h']//2, 0.85),  # 몸
                    (bbox['x'] + bbox['w']//3, center[1], 0.8),   # 왼팔
                    (bbox['x'] + 2*bbox['w']//3, center[1], 0.8), # 오른팔
                    (bbox['x'] + bbox['w']//3, bbox['y'] + bbox['h']//1.3, 0.75), # 왼다리
                    (bbox['x'] + 2*bbox['w']//3, bbox['y'] + bbox['h']//1.3, 0.75), # 오른다리
                ]
                
                skeleton_hints.append({
                    'detection_id': i,
                    'type': 'person',
                    'points': points,
                    'class_name': detection['class_name']
                })
        
        return {
            'keypoints': skeleton_hints,
            'total': len(skeleton_hints)
        }
```

## 2-2. Mask R-CNN 세그먼테이션 서비스

```python
# apps/edge-agent/app/services/maskrcnn_service.py

import cv2
import numpy as np
import torch
import torchvision
from typing import Dict, List
import logging
import time

logger = logging.getLogger(__name__)

class MaskRCNNSegmenter:
    """Mask R-CNN 기반 인스턴스 세그먼테이션"""
    
    def __init__(self, device: str = None):
        """
        Args:
            device: 'cuda' | 'cpu' (자동 감지)
        """
        
        # 디바이스 선택
        if device is None:
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        else:
            self.device = device
        
        try:
            # Mask R-CNN 모델 로드 (COCO 사전학습)
            self.model = torchvision.models.detection.maskrcnn_resnet50_fpn(
                pretrained=True,
                num_classes=91,
                box_detections_per_img=100
            )
            self.model = self.model.to(self.device)
            self.model.eval()
            logger.info(f"✅ Mask R-CNN 로드됨 (device: {self.device})")
        except Exception as e:
            logger.error(f"❌ Mask R-CNN 로드 실패: {e}")
            raise
    
    def segment(
        self,
        image_array: np.ndarray,
        confidence_threshold: float = 0.5
    ) -> Dict:
        """
        이미지 세그먼테이션
        
        Args:
            image_array: RGB 이미지 (HxWx3)
            confidence_threshold: 신뢰도 임계값
        
        Returns:
            {
                'instances': [
                    {
                        'class_id': int,
                        'class_name': str,
                        'confidence': float,
                        'bbox': {...},
                        'mask': numpy array (HxW boolean),
                        'area_pixels': int
                    }
                ],
                'processing_time_ms': float
            }
        """
        
        start_time = time.time()
        
        try:
            # 전처리: CHW 포맷으로 변환
            img_tensor = torch.from_numpy(image_array).permute(2, 0, 1).float()
            img_tensor = img_tensor.to(self.device)
            img_tensor = img_tensor.unsqueeze(0)  # 배치 차원 추가
            
            # 추론
            with torch.no_grad():
                predictions = self.model([img_tensor[0]])
            
            instances = []
            
            # 결과 처리
            boxes = predictions[0]['boxes'].cpu().numpy()
            scores = predictions[0]['scores'].cpu().numpy()
            masks = predictions[0]['masks'].cpu().numpy()
            labels = predictions[0]['labels'].cpu().numpy()
            
            # COCO 클래스 이름
            coco_classes = self._get_coco_classes()
            
            for idx, (box, score, mask, label) in enumerate(
                zip(boxes, scores, masks, labels)
            ):
                if score < confidence_threshold:
                    continue
                
                # 마스크 처리
                mask = (mask[0] > 0.5).astype(np.uint8)
                area = np.sum(mask)
                
                if area < 10:  # 너무 작은 마스크 무시
                    continue
                
                # 바운딩 박스
                x1, y1, x2, y2 = map(int, box)
                
                instances.append({
                    'class_id': int(label),
                    'class_name': coco_classes.get(int(label), 'unknown'),
                    'confidence': round(float(score), 4),
                    'bbox': {
                        'x': x1,
                        'y': y1,
                        'w': x2 - x1,
                        'h': y2 - y1
                    },
                    'mask': mask,  # HxW boolean 배열
                    'area_pixels': int(area)
                })
            
            processing_time = (time.time() - start_time) * 1000
            
            return {
                'instances': instances,
                'processing_time_ms': round(processing_time, 2),
                'frame_shape': image_array.shape,
                'instance_count': len(instances)
            }
        
        except Exception as e:
            logger.error(f"❌ 세그먼테이션 오류: {e}")
            return {
                'instances': [],
                'processing_time_ms': (time.time() - start_time) * 1000,
                'error': str(e)
            }
    
    @staticmethod
    def _get_coco_classes():
        """COCO 클래스 이름 매핑"""
        return {
            1: "person", 2: "bicycle", 3: "car", 4: "motorcycle",
            5: "airplane", 6: "bus", 7: "train", 8: "truck",
            9: "boat", 10: "traffic light", 11: "fire hydrant",
            13: "stop sign", 14: "parking meter", 15: "bench",
            16: "cat", 17: "dog", 18: "horse", 19: "sheep",
            20: "cow", 21: "elephant", 22: "bear", 23: "zebra",
            24: "giraffe", 25: "backpack", 26: "umbrella",
            27: "handbag", 28: "tie", 29: "suitcase",
            30: "frisbee", 31: "skis", 32: "snowboard",
            33: "sports ball", 34: "kite", 35: "baseball bat",
            36: "baseball glove", 37: "skateboard",
            38: "surfboard", 39: "tennis racket", 40: "bottle",
            41: "wine glass", 42: "cup", 43: "fork", 44: "knife",
            45: "spoon", 46: "bowl", 47: "banana", 48: "apple",
            49: "sandwich", 50: "orange", 51: "broccoli",
            52: "carrot", 53: "hot dog", 54: "pizza", 55: "donut",
            56: "cake", 57: "chair", 58: "couch", 59: "potted plant",
            60: "bed", 61: "dining table", 62: "toilet", 63: "tv",
            64: "laptop", 65: "mouse", 66: "remote", 67: "keyboard",
            68: "microwave", 69: "oven", 70: "toaster", 71: "sink",
            72: "refrigerator", 73: "book", 74: "clock", 75: "vase",
            76: "scissors", 77: "teddy bear", 78: "hair drier",
            79: "toothbrush", 80: "hair brush", 81: "banana",
            82: "apple", 83: "sandwich", 84: "orange", 85: "broccoli",
            86: "carrot", 87: "hot dog", 88: "pizza", 89: "donut",
            90: "cake"
        }
```

## 2-3. Edge Agent FastAPI 라우트

```python
# apps/edge-agent/app/api/v1/vision.py

from fastapi import APIRouter, File, UploadFile, Query
from fastapi.responses import JSONResponse
import cv2
import numpy as np
from io import BytesIO
from PIL import Image
import logging

from app.services.yolo_service import YOLODetector
from app.services.maskrcnn_service import MaskRCNNSegmenter
from app.services.mesh_service import MeshGenerator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/vision", tags=["vision"])

# 전역 모델 인스턴스
yolo_detector = None
maskrcnn_segmenter = None
mesh_generator = None

def init_models():
    """모델 초기화"""
    global yolo_detector, maskrcnn_segmenter, mesh_generator
    
    try:
        logger.info("🤖 모델 초기화 중...")
        yolo_detector = YOLODetector("yolov8n.pt")
        maskrcnn_segmenter = MaskRCNNSegmenter()
        mesh_generator = MeshGenerator()
        logger.info("✅ 모든 모델 준비 완료")
    except Exception as e:
        logger.error(f"❌ 모델 초기화 실패: {e}")

# ===== YOLO 탐지 =====
@router.post("/yolo/detect")
async def yolo_detect(
    file: UploadFile = File(...),
    conf: float = Query(0.5, ge=0, le=1)
):
    """
    YOLO 객체 탐지
    
    요청:
    - file: JPEG/PNG 이미지
    - conf: 신뢰도 임계값
    
    응답:
    {
        'detections': [...],
        'processing_time_ms': float,
        'detection_count': int
    }
    """
    
    try:
        if yolo_detector is None:
            return JSONResponse(
                status_code=503,
                content={'error': 'YOLO 모델이 로드되지 않음. requirements-ml.txt 설치 필요.'}
            )
        
        # 이미지 읽기
        contents = await file.read()
        pil_image = Image.open(BytesIO(contents)).convert('RGB')
        image_array = np.array(pil_image)
        
        # YOLO 탐지
        result = yolo_detector.detect(image_array, conf=conf)
        
        return result
    
    except Exception as e:
        logger.error(f"❌ YOLO 오류: {e}")
        return JSONResponse(
            status_code=500,
            content={'error': str(e)}
        )

# ===== 스켈레톤 힌트 =====
@router.post("/yolo/skeleton-hint")
async def skeleton_hint(
    file: UploadFile = File(...),
    conf: float = Query(0.5)
):
    """
    YOLO 탐지 후 스켈레톤 힌트
    
    응답:
    {
        'keypoints': [
            {
                'detection_id': int,
                'type': 'person',
                'points': [(x, y, confidence), ...]
            }
        ]
    }
    """
    
    try:
        if yolo_detector is None:
            return JSONResponse(status_code=503, content={'error': 'YOLO 미설치'})
        
        # 이미지 읽기
        contents = await file.read()
        pil_image = Image.open(BytesIO(contents)).convert('RGB')
        image_array = np.array(pil_image)
        
        # YOLO 탐지
        detect_result = yolo_detector.detect(image_array, conf=conf)
        
        # 스켈레톤 힌트 생성
        skeleton_result = yolo_detector.get_skeleton_hints(detect_result['detections'])
        
        return skeleton_result
    
    except Exception as e:
        logger.error(f"❌ 스켈레톤 오류: {e}")
        return JSONResponse(status_code=500, content={'error': str(e)})

# ===== Mask R-CNN 세그먼테이션 =====
@router.post("/maskrcnn/segment")
async def maskrcnn_segment(
    file: UploadFile = File(...),
    conf: float = Query(0.5)
):
    """
    Mask R-CNN 인스턴스 세그먼테이션
    
    응답:
    {
        'instances': [
            {
                'class_name': str,
                'confidence': float,
                'bbox': {...},
                'mask': base64 encoded mask
                'area_pixels': int
            }
        ]
    }
    """
    
    try:
        if maskrcnn_segmenter is None:
            return JSONResponse(
                status_code=503,
                content={'error': 'Mask R-CNN 모델이 로드되지 않음. requirements-ml.txt 설치 필요.'}
            )
        
        # 이미지 읽기
        contents = await file.read()
        pil_image = Image.open(BytesIO(contents)).convert('RGB')
        image_array = np.array(pil_image)
        
        # 세그먼테이션
        result = maskrcnn_segmenter.segment(image_array, conf)
        
        # 마스크를 Base64로 인코딩
        import base64
        instances_serializable = []
        for inst in result['instances']:
            inst_copy = inst.copy()
            # 마스크를 JPEG로 인코딩
            mask_img = (inst['mask'] * 255).astype(np.uint8)
            _, buffer = cv2.imencode('.jpg', mask_img)
            mask_b64 = base64.b64encode(buffer).decode('utf-8')
            inst_copy['mask'] = mask_b64
            instances_serializable.append(inst_copy)
        
        result['instances'] = instances_serializable
        return result
    
    except Exception as e:
        logger.error(f"❌ Mask R-CNN 오류: {e}")
        return JSONResponse(status_code=500, content={'error': str(e)})

# ===== 헬스 체크 =====
@router.get("/health")
async def health_check():
    """모델 상태 확인"""
    
    return {
        'status': 'ok',
        'yolo': 'ready' if yolo_detector else 'not_loaded',
        'maskrcnn': 'ready' if maskrcnn_segmenter else 'not_loaded',
        'mesh_generator': 'ready' if mesh_generator else 'not_loaded'
    }
```

---

**계속...**
