# 🎬 완전한 3D 스캔 어시스턴트 시스템
## 녹화 지시 + 각도 가이드 + 사전 뷰 + Blender 렌더링

---

# 파트 1: 녹화 필요도 및 각도 분석 시스템

## 1-1. 스마트 녹화 가이드 (React 컴포넌트)

```typescript
// apps/frontend/src/components/SmartRecordingGuide.tsx

import React, { useState, useEffect } from 'react';
import { LineChart, Line, BarChart, Bar, PolarChart, Polar, PolarAngleAxis, 
         PolarRadiusAxis, RadarChart, Radar, ResponsiveContainer } from 'recharts';
import { AlertCircle, CheckCircle, Camera, Eye, Maximize2, Info } from 'lucide-react';
import { usePipelineStore } from '../store/pipelineStore';

type RecordingPhase = 'analyzing' | 'guided' | 'complete';
type RecordingNeeded = 'not_needed' | 'minimal' | 'moderate' | 'heavy';

interface CoverageData {
  angle: string;
  coverage: number;
  targetCoverage: number;
  confidence: number;
  priority: 'critical' | 'high' | 'medium' | 'low';
}

interface RecordingGuidance {
  overall_needed: RecordingNeeded;
  estimated_minutes: number;
  next_angles: string[];
  coverage_by_angle: CoverageData[];
  missing_features: string[];
  completion_percentage: number;
}

export default function SmartRecordingGuide() {
  const [phase, setPhase] = useState<RecordingPhase>('analyzing');
  const [guidance, setGuidance] = useState<RecordingGuidance | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [currentAngle, setCurrentAngle] = useState<string>('');
  const [coverage, setCoverage] = useState(0);

  const { addLog } = usePipelineStore();

  // 분석 및 가이드 생성
  useEffect(() => {
    const analyzeAndGuide = async () => {
      try {
        addLog({
          timestamp: new Date().toISOString(),
          level: 'info',
          message: 'Analyzing coverage and generating recording guidance...'
        });

        const response = await fetch('/api/scan/analyze-recording-needs', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            video_id: localStorage.getItem('current_video_id'),
            current_coverage: coverage
          })
        });

        const data: RecordingGuidance = await response.json();
        setGuidance(data);
        setPhase('guided');

        if (data.next_angles.length > 0) {
          setCurrentAngle(data.next_angles[0]);
        }

        // 로그
        addLog({
          timestamp: new Date().toISOString(),
          level: 'info',
          message: `Coverage Analysis: ${data.completion_percentage}% complete. ${data.next_angles.length} more recordings needed.`
        });

      } catch (err) {
        addLog({
          timestamp: new Date().toISOString(),
          level: 'error',
          message: `Analysis failed: ${err}`
        });
      }
    };

    analyzeAndGuide();
  }, []);

  const recordingNeededColor = (needed: RecordingNeeded) => {
    switch (needed) {
      case 'not_needed': return 'bg-green-900 border-green-700';
      case 'minimal': return 'bg-blue-900 border-blue-700';
      case 'moderate': return 'bg-yellow-900 border-yellow-700';
      case 'heavy': return 'bg-red-900 border-red-700';
    }
  };

  const recordingNeededLabel = (needed: RecordingNeeded) => {
    switch (needed) {
      case 'not_needed': return '✅ 충분함';
      case 'minimal': return '⏳ 최소 기록';
      case 'moderate': return '⚠️ 중간 기록';
      case 'heavy': return '🔴 추가 기록 필요';
    }
  };

  if (!guidance) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-6">
        <p className="text-white">분석 중...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* 메인 상태 카드 */}
      <div className={`border-2 rounded-lg p-8 text-center ${recordingNeededColor(guidance.overall_needed)}`}>
        <div className="text-white">
          <p className="text-sm text-slate-300 mb-2">현재 상태</p>
          <p className="text-4xl font-bold mb-4">{recordingNeededLabel(guidance.overall_needed)}</p>
          <p className="text-lg mb-4">
            완성도: <span className="font-bold text-2xl">{guidance.completion_percentage}%</span>
          </p>
          
          {guidance.overall_needed !== 'not_needed' && (
            <div className="mt-6 p-4 bg-slate-800 bg-opacity-50 rounded-lg">
              <p className="text-sm mb-2">예상 추가 녹화 시간</p>
              <p className="text-3xl font-bold text-yellow-400">
                {guidance.estimated_minutes} 분
              </p>
            </div>
          )}
        </div>
      </div>

      {/* 좌표축별 커버리지 레이더 차트 */}
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-white mb-4">방향별 커버리지</h3>
        <ResponsiveContainer width="100%" height={400}>
          <RadarChart data={guidance.coverage_by_angle}>
            <PolarAngleAxis 
              dataKey="angle" 
              stroke="#9ca3af"
              tick={{ fill: '#9ca3af' }}
            />
            <PolarRadiusAxis 
              angle={90} 
              domain={[0, 100]}
              stroke="#4b5563"
            />
            <Radar 
              name="현재 커버리지" 
              dataKey="coverage" 
              stroke="#3b82f6" 
              fill="#3b82f6" 
              fillOpacity={0.6}
            />
            <Radar 
              name="목표 커버리지" 
              dataKey="targetCoverage" 
              stroke="#10b981" 
              fill="#10b981" 
              fillOpacity={0.3}
            />
          </RadarChart>
        </ResponsiveContainer>
      </div>

      {/* 우선순위별 다음 촬영 각도 */}
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-white mb-4">추천 촬영 순서</h3>
        <div className="space-y-3">
          {guidance.coverage_by_angle
            .filter(c => c.priority !== 'low')
            .sort((a, b) => {
              const priorityOrder = { critical: 0, high: 1, medium: 2, low: 3 };
              return priorityOrder[a.priority] - priorityOrder[b.priority];
            })
            .map((item, idx) => (
              <div
                key={idx}
                className={`p-4 rounded-lg border-l-4 cursor-pointer transition-all ${
                  currentAngle === item.angle
                    ? 'bg-blue-900 border-l-blue-500'
                    : 'bg-slate-800 border-l-slate-600 hover:bg-slate-700'
                }`}
                onClick={() => setCurrentAngle(item.angle)}
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-3">
                    <Camera className="text-blue-400" size={24} />
                    <div>
                      <p className="text-white font-semibold">
                        {idx + 1}. {item.angle}
                      </p>
                      <div className="flex gap-3 mt-1">
                        <span className={`text-xs px-2 py-1 rounded ${
                          item.priority === 'critical' ? 'bg-red-700 text-red-100' :
                          item.priority === 'high' ? 'bg-orange-700 text-orange-100' :
                          'bg-yellow-700 text-yellow-100'
                        }`}>
                          {item.priority.toUpperCase()}
                        </span>
                        <span className="text-xs text-slate-400">
                          신뢰도: {item.confidence.toFixed(0)}%
                        </span>
                      </div>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-green-400 font-bold">{item.coverage.toFixed(0)}%</p>
                    <p className="text-xs text-slate-400">현재 커버리지</p>
                  </div>
                </div>

                {/* 커버리지 진행바 */}
                <div className="mt-3">
                  <div className="flex justify-between text-xs text-slate-400 mb-1">
                    <span>커버리지</span>
                    <span>{item.coverage.toFixed(0)}% / {item.targetCoverage}%</span>
                  </div>
                  <div className="w-full h-2 bg-slate-700 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-blue-500 to-cyan-400 transition-all"
                      style={{ width: `${(item.coverage / item.targetCoverage) * 100}%` }}
                    />
                  </div>
                </div>
              </div>
            ))}
        </div>
      </div>

      {/* 현재 선택된 각도의 상세 지시사항 */}
      {currentAngle && (
        <AngleDetailedGuidance angle={currentAngle} guidance={guidance} />
      )}

      {/* 누락된 특징점 */}
      {guidance.missing_features.length > 0 && (
        <div className="bg-red-900 border border-red-700 rounded-lg p-6">
          <div className="flex items-start gap-3">
            <AlertCircle className="text-red-300 flex-shrink-0 mt-1" size={24} />
            <div>
              <h4 className="text-white font-semibold mb-2">누락된 특징점</h4>
              <ul className="space-y-1">
                {guidance.missing_features.map((feature, idx) => (
                  <li key={idx} className="text-red-200 text-sm">
                    • {feature}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* 완성도 */}
      {guidance.completion_percentage >= 95 && (
        <div className="bg-green-900 border border-green-700 rounded-lg p-6">
          <div className="flex items-center gap-3">
            <CheckCircle className="text-green-300" size={28} />
            <div>
              <h4 className="text-white font-semibold">거의 완료!</h4>
              <p className="text-green-200 text-sm mt-1">
                3D 메시 생성을 시작할 수 있습니다.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// 각도별 상세 지시사항
function AngleDetailedGuidance({ angle, guidance }: {
  angle: string;
  guidance: RecordingGuidance;
}) {
  const angleInstructions: Record<string, string[]> = {
    'Front (0°)': [
      '❌ 현재 위치에서 정면을 보고 있습니다',
      '📍 카메라를 눈높이에서 유지하세요',
      '👁️ 양쪽 눈과 코가 명확하게 보여야 합니다',
      '💡 조명이 정면에서 들어오도록 하세요',
      '⏱️ 약 5-10초 녹화하세요'
    ],
    'Left (45°)': [
      '↪️ 왼쪽으로 45도 회전하세요',
      '👂 왼쪽 귀가 잘 보여야 합니다',
      '🔄 천천히 회전하며 촬영하세요',
      '💡 왼쪽에서 조명이 들어오도록 하세요',
      '⏱️ 약 5-10초 녹화하세요'
    ],
    'Right (45°)': [
      '↙️ 오른쪽으로 45도 회전하세요',
      '👂 오른쪽 귀가 잘 보여야 합니다',
      '🔄 천천히 회전하며 촬영하세요',
      '💡 오른쪽에서 조명이 들어오도록 하세요',
      '⏱️ 약 5-10초 녹화하세요'
    ],
    'Top (45° down)': [
      '⬆️ 카메라를 위에서 45도 아래로 향하게 하세요',
      '🧠 머리 윗부분(crown)이 잘 보여야 합니다',
      '💡 위에서 조명이 들어오도록 하세요',
      '⏱️ 약 5-10초 녹화하세요'
    ],
    'Bottom (45° up)': [
      '⬇️ 카메라를 아래에서 45도 위로 향하게 하세요',
      '🧔 턱과 목이 잘 보여야 합니다',
      '💡 아래에서 조명이 들어오도록 하세요',
      '⏱️ 약 5-10초 녹화하세요'
    ]
  };

  const instructions = angleInstructions[angle] || [];

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-lg p-6">
      <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
        <Eye className="text-cyan-400" size={24} />
        {angle} 촬영 방법
      </h3>
      <div className="space-y-3">
        {instructions.map((instruction, idx) => (
          <div key={idx} className="flex items-start gap-3 p-3 bg-slate-800 rounded-lg">
            <div className="flex-shrink-0 text-cyan-400 font-semibold w-6 text-center">
              {idx + 1}
            </div>
            <p className="text-slate-200">{instruction}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
```

---

# 파트 2: Python 사전 뷰 (Top/Bottom/Facade)

## 2-1. 멀티플롯 뷰어

```python
# apps/backend/app/services/preview_viewer.py

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from mpl_toolkits.mplot3d import Axes3D
from pathlib import Path
import open3d as o3d
from typing import Tuple
import io
import base64

class PreviewViewer:
    """
    3D 메시의 멀티 각도 뷰 생성
    - Top view (위에서 본 모습)
    - Bottom view (아래에서 본 모습)
    - Front facade (정면)
    - Side view (측면)
    """
    
    @staticmethod
    def generate_multiview_preview(
        point_cloud_path: str,
        mesh_path: str = None,
        figsize: Tuple[int, int] = (16, 12)
    ) -> str:
        """
        포인트 클라우드/메시의 4각도 뷰 생성
        
        Returns:
            Base64 encoded PNG image
        """
        
        # 포인트 클라우드 로드
        pcd = o3d.io.read_point_cloud(point_cloud_path)
        points = np.asarray(pcd.points)
        
        # 메시 로드 (선택)
        mesh = None
        if mesh_path and Path(mesh_path).exists():
            mesh = o3d.io.read_triangle_mesh(mesh_path)
        
        # 2x2 subplot 생성
        fig = plt.figure(figsize=figsize, facecolor='#0f172a')
        
        # 1️⃣ Top View (Z축에서 내려다봄)
        ax1 = fig.add_subplot(2, 2, 1)
        ax1.set_facecolor('#1e293b')
        
        # XY 평면에 투영
        ax1.scatter(points[:, 0], points[:, 1], c=points[:, 2], 
                   cmap='viridis', s=1, alpha=0.6)
        ax1.set_xlabel('X', color='white')
        ax1.set_ylabel('Y', color='white')
        ax1.set_title('Top View (위에서 본 모습)', color='white', fontsize=12, fontweight='bold')
        ax1.grid(True, alpha=0.3, color='gray')
        plt.setp(ax1.get_xticklabels(), color='white')
        plt.setp(ax1.get_yticklabels(), color='white')
        
        # 2️⃣ Bottom View (Z축 반대쪽)
        ax2 = fig.add_subplot(2, 2, 2)
        ax2.set_facecolor('#1e293b')
        
        # XY 평면에 투영 (y축 반전)
        ax2.scatter(points[:, 0], -points[:, 1], c=points[:, 2], 
                   cmap='plasma', s=1, alpha=0.6)
        ax2.set_xlabel('X', color='white')
        ax2.set_ylabel('-Y (Flipped)', color='white')
        ax2.set_title('Bottom View (아래에서 본 모습)', color='white', fontsize=12, fontweight='bold')
        ax2.grid(True, alpha=0.3, color='gray')
        plt.setp(ax2.get_xticklabels(), color='white')
        plt.setp(ax2.get_yticklabels(), color='white')
        
        # 3️⃣ Front Facade (YZ 평면 - 정면)
        ax3 = fig.add_subplot(2, 2, 3)
        ax3.set_facecolor('#1e293b')
        
        # YZ 평면에 투영
        ax3.scatter(points[:, 1], points[:, 2], c=points[:, 0], 
                   cmap='coolwarm', s=1, alpha=0.6)
        ax3.set_xlabel('Y (Width)', color='white')
        ax3.set_ylabel('Z (Height)', color='white')
        ax3.set_title('Front Facade (정면)', color='white', fontsize=12, fontweight='bold')
        ax3.grid(True, alpha=0.3, color='gray')
        plt.setp(ax3.get_xticklabels(), color='white')
        plt.setp(ax3.get_yticklabels(), color='white')
        
        # 4️⃣ Side View (XZ 평면 - 측면)
        ax4 = fig.add_subplot(2, 2, 4)
        ax4.set_facecolor('#1e293b')
        
        # XZ 평면에 투영
        ax4.scatter(points[:, 0], points[:, 2], c=points[:, 1], 
                   cmap='Spectral', s=1, alpha=0.6)
        ax4.set_xlabel('X (Depth)', color='white')
        ax4.set_ylabel('Z (Height)', color='white')
        ax4.set_title('Side View (측면)', color='white', fontsize=12, fontweight='bold')
        ax4.grid(True, alpha=0.3, color='gray')
        plt.setp(ax4.get_xticklabels(), color='white')
        plt.setp(ax4.get_yticklabels(), color='white')
        
        plt.tight_layout()
        
        # Base64로 인코딩
        buf = io.BytesIO()
        plt.savefig(buf, format='png', facecolor='#0f172a', dpi=100, bbox_inches='tight')
        buf.seek(0)
        image_base64 = base64.b64encode(buf.read()).decode('utf-8')
        plt.close(fig)
        
        return f"data:image/png;base64,{image_base64}"
    
    @staticmethod
    def generate_3d_rotatable_preview(
        point_cloud_path: str,
        output_path: str = None
    ):
        """
        회전 가능한 3D 뷰 생성 (matplotlib 3D)
        """
        
        pcd = o3d.io.read_point_cloud(point_cloud_path)
        points = np.asarray(pcd.points)
        colors = np.asarray(pcd.colors) if len(pcd.colors) > 0 else None
        
        fig = plt.figure(figsize=(12, 10), facecolor='#0f172a')
        ax = fig.add_subplot(111, projection='3d', facecolor='#1e293b')
        
        # 포인트 클라우드 플롯
        if colors is not None:
            ax.scatter(points[:, 0], points[:, 1], points[:, 2], 
                      c=colors, s=2, alpha=0.7)
        else:
            ax.scatter(points[:, 0], points[:, 1], points[:, 2], 
                      c=points[:, 2], cmap='viridis', s=2, alpha=0.7)
        
        # 축 설정
        ax.set_xlabel('X', color='white')
        ax.set_ylabel('Y', color='white')
        ax.set_zlabel('Z', color='white')
        ax.set_title('3D Point Cloud Preview', color='white', fontsize=14, fontweight='bold')
        
        # 틱 색상
        plt.setp(ax.get_xticklabels(), color='white')
        plt.setp(ax.get_yticklabels(), color='white')
        plt.setp(ax.get_zticklabels(), color='white')
        
        # 그리드
        ax.grid(True, alpha=0.3, color='gray')
        
        if output_path:
            plt.savefig(output_path, facecolor='#0f172a', dpi=150, bbox_inches='tight')
            plt.close(fig)
            return output_path
        else:
            buf = io.BytesIO()
            plt.savefig(buf, format='png', facecolor='#0f172a', dpi=150, bbox_inches='tight')
            buf.seek(0)
            return base64.b64encode(buf.read()).decode('utf-8')
    
    @staticmethod
    def generate_coverage_heatmap(
        point_cloud_path: str,
        face_landmarks: list = None
    ) -> str:
        """
        커버리지 히트맵 생성 (정면 뷰)
        얼굴 부위별로 어느 정도 캡처되었는지 시각화
        """
        
        pcd = o3d.io.read_point_cloud(point_cloud_path)
        points = np.asarray(pcd.points)
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 6), facecolor='#0f172a')
        
        # 1️⃣ 밀도 히트맵
        ax1 = axes[0]
        ax1.set_facecolor('#1e293b')
        
        # 2D 히스토그램 (density)
        h, xedges, yedges = np.histogram2d(
            points[:, 1], points[:, 2], bins=50
        )
        
        extent = [xedges[0], xedges[-1], yedges[0], yedges[-1]]
        im1 = ax1.imshow(h.T, extent=extent, origin='lower', 
                        cmap='hot', aspect='auto', alpha=0.8)
        ax1.set_xlabel('Y (Width)', color='white')
        ax1.set_ylabel('Z (Height)', color='white')
        ax1.set_title('Point Density Heatmap', color='white', fontweight='bold')
        plt.colorbar(im1, ax=ax1, label='Point Count')
        
        # 2️⃣ 커버리지 분석 (Y-Z 평면)
        ax2 = axes[1]
        ax2.set_facecolor('#1e293b')
        
        # 그리드별 커버리지
        h_coverage, _, _ = np.histogram2d(
            points[:, 1], points[:, 2], bins=30
        )
        h_coverage = (h_coverage > 0).astype(int) * 100  # 0 or 100%
        
        extent2 = [xedges[0], xedges[-1], yedges[0], yedges[-1]]
        im2 = ax2.imshow(h_coverage.T, extent=extent2, origin='lower',
                        cmap='RdYlGn', aspect='auto', vmin=0, vmax=100)
        ax2.set_xlabel('Y (Width)', color='white')
        ax2.set_ylabel('Z (Height)', color='white')
        ax2.set_title('Coverage Map (0-100%)', color='white', fontweight='bold')
        cbar = plt.colorbar(im2, ax=ax2, label='Coverage %')
        
        plt.tight_layout()
        
        buf = io.BytesIO()
        plt.savefig(buf, format='png', facecolor='#0f172a', dpi=120, bbox_inches='tight')
        buf.seek(0)
        image_base64 = base64.b64encode(buf.read()).decode('utf-8')
        plt.close(fig)
        
        return f"data:image/png;base64,{image_base64}"
```

## 2-2. FastAPI 엔드포인트

```python
# apps/backend/app/api/routes/preview.py

from fastapi import APIRouter, HTTPException
from app.services.preview_viewer import PreviewViewer
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/scan/{scan_id}/preview/multiview")
async def get_multiview_preview(scan_id: int):
    """
    스캔의 멀티뷰 미리보기 생성
    Top, Bottom, Front, Side views
    """
    try:
        # MongoDB에서 포인트 클라우드 경로 조회
        # (구현 생략 - DB에서 가져오기)
        
        preview_image = PreviewViewer.generate_multiview_preview(
            point_cloud_path=f"/data/scans/{scan_id}/pointcloud.ply"
        )
        
        logger.info(f"✅ Multiview preview generated for scan {scan_id}")
        
        return {
            "scan_id": scan_id,
            "preview_image": preview_image,
            "views": ["top", "bottom", "front_facade", "side"],
            "timestamp": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"❌ Preview generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/scan/{scan_id}/preview/coverage-heatmap")
async def get_coverage_heatmap(scan_id: int):
    """
    커버리지 히트맵 생성
    """
    try:
        heatmap_image = PreviewViewer.generate_coverage_heatmap(
            point_cloud_path=f"/data/scans/{scan_id}/pointcloud.ply"
        )
        
        return {
            "scan_id": scan_id,
            "heatmap_image": heatmap_image,
            "interpretation": "Red = Dense, Yellow = Moderate, Green = Sparse"
        }
    
    except Exception as e:
        logger.error(f"❌ Heatmap generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
```

---

# 파트 3: Blender 자동화 + 상호작용형 뷰어

## 3-1. Blender Python 스크립트

```python
# apps/backend/blender_scripts/interactive_mesh_viewer.py

import bpy
import bmesh
from mathutils import Euler, Vector
import json
import sys
from pathlib import Path

class InteractiveMeshViewer:
    """
    Blender에서 상호작용형 메시 뷰어
    - X/Y 축 회전
    - 토글 가능한 표시
    - 실시간 각도 정보
    """
    
    def __init__(self, mesh_path: str):
        self.mesh_path = mesh_path
        self.object = None
        self.rotations = {'x': 0, 'y': 0, 'z': 0}
        self.is_visible = True
        
    def setup_scene(self):
        """기본 씬 설정"""
        # 모든 기본 객체 삭제
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete()
        
        # 메시 임포트
        if self.mesh_path.endswith('.obj'):
            bpy.ops.import_scene.obj(filepath=self.mesh_path)
        elif self.mesh_path.endswith('.ply'):
            bpy.ops.import_mesh.ply(filepath=self.mesh_path)
        elif self.mesh_path.endswith('.stl'):
            bpy.ops.import_mesh.stl(filepath=self.mesh_path)
        
        # 임포트된 객체 선택
        self.object = bpy.context.selected_objects[0]
        self.object.name = "ScannedMesh"
        
        # 카메라 설정
        camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
        camera.location = (0, -5, 2)
        camera.rotation_euler = (1.1, 0, 0)
        bpy.context.collection.objects.link(camera)
        bpy.context.scene.camera = camera
        
        # 조명 설정
        light = bpy.data.objects.new("Light", bpy.data.lights.new(name="Light", type='SUN'))
        light.location = (5, 5, 5)
        light.data.energy = 1.5
        bpy.context.collection.objects.link(light)
        
        # 렌더링 설정
        bpy.context.scene.render.engine = 'EEVEE'
        bpy.context.scene.render.resolution_x = 1920
        bpy.context.scene.render.resolution_y = 1080
        
    def rotate_x(self, degrees: float):
        """X 축 회전"""
        self.rotations['x'] += degrees
        euler = Euler((
            self.rotations['x'] * 0.0174533,  # rad 변환
            self.rotations['y'] * 0.0174533,
            self.rotations['z'] * 0.0174533
        ), 'XYZ')
        self.object.rotation_euler = euler
        self.print_orientation()
    
    def rotate_y(self, degrees: float):
        """Y 축 회전"""
        self.rotations['y'] += degrees
        euler = Euler((
            self.rotations['x'] * 0.0174533,
            self.rotations['y'] * 0.0174533,
            self.rotations['z'] * 0.0174533
        ), 'XYZ')
        self.object.rotation_euler = euler
        self.print_orientation()
    
    def rotate_z(self, degrees: float):
        """Z 축 회전"""
        self.rotations['z'] += degrees
        euler = Euler((
            self.rotations['x'] * 0.0174533,
            self.rotations['y'] * 0.0174533,
            self.rotations['z'] * 0.0174533
        ), 'XYZ')
        self.object.rotation_euler = euler
        self.print_orientation()
    
    def reset_rotation(self):
        """회전 초기화"""
        self.rotations = {'x': 0, 'y': 0, 'z': 0}
        self.object.rotation_euler = (0, 0, 0)
        print("✅ Rotation reset to 0°")
    
    def toggle_visibility(self):
        """메시 표시/숨기기"""
        self.is_visible = not self.is_visible
        self.object.hide_render = not self.is_visible
        self.object.hide_viewport = not self.is_visible
        status = "VISIBLE" if self.is_visible else "HIDDEN"
        print(f"🔄 Mesh is now {status}")
    
    def print_orientation(self):
        """현재 방향 출력"""
        print(f"📐 Current Orientation:")
        print(f"   X Axis: {self.rotations['x']:.1f}°")
        print(f"   Y Axis: {self.rotations['y']:.1f}°")
        print(f"   Z Axis: {self.rotations['z']:.1f}°")
    
    def render_preview(self, output_path: str):
        """현재 각도에서 렌더링"""
        bpy.context.scene.render.filepath = output_path
        bpy.ops.render.render(write_still=True)
        print(f"📸 Rendered to {output_path}")
    
    def export_rotated_mesh(self, output_path: str, format: str = 'obj'):
        """회전된 메시 export"""
        # 메시 객체 선택
        bpy.context.view_layer.objects.active = self.object
        self.object.select_set(True)
        
        if format == 'obj':
            bpy.ops.export_scene.obj(filepath=output_path, use_selection=True)
        elif format == 'ply':
            bpy.ops.export_mesh.ply(filepath=output_path, use_selection=True)
        elif format == 'stl':
            bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)
        
        print(f"💾 Exported to {output_path}")

# 스크립트 실행
if __name__ == "__main__":
    mesh_path = sys.argv[-1]  # Blender에서 전달
    
    viewer = InteractiveMeshViewer(mesh_path)
    viewer.setup_scene()
    
    # 상호작용 루프
    while True:
        print("\n📦 Blender Mesh Viewer")
        print("=" * 40)
        print("Commands:")
        print("  rx <degrees>  - Rotate around X axis")
        print("  ry <degrees>  - Rotate around Y axis")
        print("  rz <degrees>  - Rotate around Z axis")
        print("  reset         - Reset to original orientation")
        print("  toggle        - Toggle mesh visibility")
        print("  render <path> - Render current view")
        print("  export <path> - Export rotated mesh")
        print("  quit          - Exit")
        print("=" * 40)
        
        command = input("> ").strip().split()
        
        if not command:
            continue
        
        cmd = command[0]
        
        if cmd == 'rx' and len(command) > 1:
            viewer.rotate_x(float(command[1]))
        elif cmd == 'ry' and len(command) > 1:
            viewer.rotate_y(float(command[1]))
        elif cmd == 'rz' and len(command) > 1:
            viewer.rotate_z(float(command[1]))
        elif cmd == 'reset':
            viewer.reset_rotation()
        elif cmd == 'toggle':
            viewer.toggle_visibility()
        elif cmd == 'render' and len(command) > 1:
            viewer.render_preview(command[1])
        elif cmd == 'export' and len(command) > 1:
            format_type = command[2] if len(command) > 2 else 'obj'
            viewer.export_rotated_mesh(command[1], format_type)
        elif cmd == 'quit':
            print("Goodbye!")
            break
        else:
            print("❌ Unknown command")
```

## 3-2. Python을 이용한 배치 처리 스크립트

```python
# apps/backend/scripts/batch_blender_processing.py

import bpy
import subprocess
import json
from pathlib import Path
from typing import List, Dict

class BatchBlenderProcessor:
    """
    여러 메시에 대한 배치 처리
    각 각도에서 렌더링 및 메시 생성
    """
    
    def __init__(self, blender_executable: str = "blender"):
        self.blender_exec = blender_executable
    
    def process_mesh_multiangle(
        self,
        input_mesh: str,
        output_dir: str,
        angles: List[Dict[str, float]] = None
    ) -> Dict:
        """
        메시를 여러 각도에서 처리
        
        angles: [
            {"x": 0, "y": 0, "z": 0, "name": "front"},
            {"x": 45, "y": 45, "z": 0, "name": "iso"},
            ...
        ]
        """
        
        if angles is None:
            angles = [
                {"x": 0, "y": 0, "z": 0, "name": "front"},
                {"x": 0, "y": 90, "z": 0, "name": "side"},
                {"x": 90, "y": 0, "z": 0, "name": "top"},
                {"x": 45, "y": 45, "z": 0, "name": "isometric"},
            ]
        
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        results = {
            "input_mesh": input_mesh,
            "renderings": [],
            "exports": []
        }
        
        for angle in angles:
            print(f"\n🔄 Processing angle: {angle['name']}")
            print(f"   X: {angle['x']}°, Y: {angle['y']}°, Z: {angle['z']}°")
            
            # Blender 파이썬 스크립트 생성
            blender_script = f"""
import bpy
from mathutils import Euler

# 메시 로드
bpy.ops.import_scene.obj(filepath=r'{input_mesh}')
mesh_obj = bpy.context.selected_objects[0]

# 회전 설정
euler = Euler((
    {angle['x']} * 0.0174533,
    {angle['y']} * 0.0174533,
    {angle['z']} * 0.0174533
), 'XYZ')
mesh_obj.rotation_euler = euler

# 렌더링
output_path = r'{output_dir}/render_{angle['name']}.png'
bpy.context.scene.render.filepath = output_path
bpy.ops.render.render(write_still=True)

# Export
export_path = r'{output_dir}/mesh_{angle['name']}.obj'
bpy.context.view_layer.objects.active = mesh_obj
bpy.ops.export_scene.obj(filepath=export_path, use_selection=True)

print(f"✅ Completed: {angle['name']}")
"""
            
            script_path = output_dir / f"script_{angle['name']}.py"
            script_path.write_text(blender_script)
            
            # Blender 실행
            result = subprocess.run(
                [self.blender_exec, "--background", "--python", str(script_path)],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                results["renderings"].append({
                    "angle": angle['name'],
                    "image": str(output_dir / f"render_{angle['name']}.png"),
                    "status": "success"
                })
                results["exports"].append({
                    "angle": angle['name'],
                    "mesh": str(output_dir / f"mesh_{angle['name']}.obj"),
                    "status": "success"
                })
            else:
                print(f"❌ Error: {result.stderr}")
        
        return results
```

---

# 파트 4: React 상호작용형 뷰어

## 4-1. 3D 메시 뷰어 (Three.js)

```typescript
// apps/frontend/src/components/InteractiveMeshViewer.tsx

import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { OBJLoader } from 'three/examples/jsm/loaders/OBJLoader.js';
import { RotateCw, Eye, Download } from 'lucide-react';

interface MeshViewerProps {
  meshPath: string;
  autoRotate?: boolean;
}

export default function InteractiveMeshViewer({ meshPath, autoRotate = false }: MeshViewerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const sceneRef = useRef<THREE.Scene | null>(null);
  const cameraRef = useRef<THREE.Camera | null>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const controlsRef = useRef<OrbitControls | null>(null);
  const meshRef = useRef<THREE.Group | null>(null);

  const [rotation, setRotation] = useState({ x: 0, y: 0, z: 0 });
  const [isVisible, setIsVisible] = useState(true);
  const [info, setInfo] = useState<string>('');

  useEffect(() => {
    if (!containerRef.current) return;

    // Scene 생성
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0f172a);
    sceneRef.current = scene;

    // Camera 설정
    const width = containerRef.current.clientWidth;
    const height = containerRef.current.clientHeight;
    const camera = new THREE.PerspectiveCamera(75, width / height, 0.1, 1000);
    camera.position.set(0, 0, 5);
    cameraRef.current = camera;

    // Renderer 생성
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(window.devicePixelRatio);
    containerRef.current.appendChild(renderer.domElement);
    rendererRef.current = renderer;

    // Controls
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.05;
    controls.autoRotate = autoRotate;
    controls.autoRotateSpeed = 4;
    controlsRef.current = controls;

    // 조명
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.7);
    scene.add(ambientLight);

    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
    directionalLight.position.set(5, 5, 5);
    scene.add(directionalLight);

    // 메시 로드
    const loader = new OBJLoader();
    loader.load(meshPath, (group) => {
      meshRef.current = group;
      scene.add(group);

      // 메시 정보 출력
      let vertexCount = 0;
      let triangleCount = 0;

      group.traverse((child) => {
        if (child instanceof THREE.Mesh) {
          vertexCount += child.geometry.attributes.position.count;
          triangleCount += child.geometry.index
            ? child.geometry.index.count / 3
            : child.geometry.attributes.position.count / 3;

          // Material 설정
          child.material = new THREE.MeshPhongMaterial({
            color: 0x888888,
            emissive: 0x222222,
            shininess: 100
          });
        }
      });

      setInfo(`Vertices: ${vertexCount.toLocaleString()} | Triangles: ${Math.floor(triangleCount).toLocaleString()}`);
    });

    // 애니메이션 루프
    const animate = () => {
      requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    // 리사이즈 처리
    const handleResize = () => {
      if (!containerRef.current) return;
      const w = containerRef.current.clientWidth;
      const h = containerRef.current.clientHeight;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      containerRef.current?.removeChild(renderer.domElement);
    };
  }, [meshPath, autoRotate]);

  // 회전 함수
  const rotateAxis = (axis: 'x' | 'y' | 'z', degrees: number) => {
    if (!meshRef.current) return;

    const newRotation = { ...rotation };
    newRotation[axis] += degrees;
    setRotation(newRotation);

    meshRef.current.rotation.x = (newRotation.x * Math.PI) / 180;
    meshRef.current.rotation.y = (newRotation.y * Math.PI) / 180;
    meshRef.current.rotation.z = (newRotation.z * Math.PI) / 180;
  };

  const resetRotation = () => {
    setRotation({ x: 0, y: 0, z: 0 });
    if (meshRef.current) {
      meshRef.current.rotation.set(0, 0, 0);
    }
  };

  const toggleVisibility = () => {
    if (meshRef.current) {
      meshRef.current.visible = !isVisible;
      setIsVisible(!isVisible);
    }
  };

  const downloadScreenshot = () => {
    if (!rendererRef.current) return;
    const link = document.createElement('a');
    link.href = rendererRef.current.domElement.toDataURL('image/png');
    link.download = `mesh_${Date.now()}.png`;
    link.click();
  };

  return (
    <div className="space-y-4">
      <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden" style={{ height: '600px' }}>
        <div ref={containerRef} style={{ width: '100%', height: '100%' }} />
      </div>

      {/* 제어 패널 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* X 축 회전 */}
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <h4 className="text-white font-semibold mb-3 flex items-center gap-2">
            <RotateCw size={18} className="text-blue-400" />
            X Axis
          </h4>
          <div className="space-y-2">
            <input
              type="range"
              min="-180"
              max="180"
              value={rotation.x}
              onChange={(e) => rotateAxis('x', parseFloat(e.target.value) - rotation.x)}
              className="w-full"
            />
            <p className="text-sm text-slate-400">{rotation.x.toFixed(1)}°</p>
            <div className="flex gap-2">
              <button
                onClick={() => rotateAxis('x', -45)}
                className="flex-1 px-3 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm"
              >
                -45°
              </button>
              <button
                onClick={() => rotateAxis('x', 45)}
                className="flex-1 px-3 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm"
              >
                +45°
              </button>
            </div>
          </div>
        </div>

        {/* Y 축 회전 */}
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <h4 className="text-white font-semibold mb-3 flex items-center gap-2">
            <RotateCw size={18} className="text-green-400" />
            Y Axis
          </h4>
          <div className="space-y-2">
            <input
              type="range"
              min="-180"
              max="180"
              value={rotation.y}
              onChange={(e) => rotateAxis('y', parseFloat(e.target.value) - rotation.y)}
              className="w-full"
            />
            <p className="text-sm text-slate-400">{rotation.y.toFixed(1)}°</p>
            <div className="flex gap-2">
              <button
                onClick={() => rotateAxis('y', -45)}
                className="flex-1 px-3 py-2 bg-green-600 hover:bg-green-700 text-white rounded text-sm"
              >
                -45°
              </button>
              <button
                onClick={() => rotateAxis('y', 45)}
                className="flex-1 px-3 py-2 bg-green-600 hover:bg-green-700 text-white rounded text-sm"
              >
                +45°
              </button>
            </div>
          </div>
        </div>

        {/* Z 축 회전 */}
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <h4 className="text-white font-semibold mb-3 flex items-center gap-2">
            <RotateCw size={18} className="text-red-400" />
            Z Axis
          </h4>
          <div className="space-y-2">
            <input
              type="range"
              min="-180"
              max="180"
              value={rotation.z}
              onChange={(e) => rotateAxis('z', parseFloat(e.target.value) - rotation.z)}
              className="w-full"
            />
            <p className="text-sm text-slate-400">{rotation.z.toFixed(1)}°</p>
            <div className="flex gap-2">
              <button
                onClick={() => rotateAxis('z', -45)}
                className="flex-1 px-3 py-2 bg-red-600 hover:bg-red-700 text-white rounded text-sm"
              >
                -45°
              </button>
              <button
                onClick={() => rotateAxis('z', 45)}
                className="flex-1 px-3 py-2 bg-red-600 hover:bg-red-700 text-white rounded text-sm"
              >
                +45°
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* 액션 버튼 */}
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex gap-3 flex-wrap">
        <button
          onClick={resetRotation}
          className="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white rounded-lg font-medium transition-colors"
        >
          🔄 Reset Rotation
        </button>

        <button
          onClick={toggleVisibility}
          className="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white rounded-lg font-medium transition-colors flex items-center gap-2"
        >
          <Eye size={18} />
          {isVisible ? 'Hide' : 'Show'} Mesh
        </button>

        <button
          onClick={downloadScreenshot}
          className="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white rounded-lg font-medium transition-colors flex items-center gap-2"
        >
          <Download size={18} />
          Screenshot
        </button>
      </div>

      {/* 정보 표시 */}
      {info && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <p className="text-slate-300 text-sm">{info}</p>
        </div>
      )}
    </div>
  );
}
```

---

# 파트 5: 최종 통합 페이지

```typescript
// apps/frontend/src/pages/AdvancedScan3DComplete.tsx

import React, { useState } from 'react';
import SmartRecordingGuide from '../components/SmartRecordingGuide';
import InteractiveMeshViewer from '../components/InteractiveMeshViewer';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { BarChart3, Eye, FileText } from 'lucide-react';

export default function AdvancedScan3DComplete() {
  const [activeTab, setActiveTab] = useState('guidance');
  const [scanId, setScanId] = useState<number | null>(null);

  return (
    <div className="min-h-screen bg-slate-950 p-6">
      <header className="mb-8">
        <h1 className="text-4xl font-bold text-white">🎬 Advanced 3D Scanning Suite</h1>
        <p className="text-slate-400 mt-2">
          Intelligent guidance + Multi-view preview + Interactive mesh viewer
        </p>
      </header>

      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
        <TabsList className="bg-slate-900 border border-slate-800">
          <TabsTrigger value="guidance" className="flex items-center gap-2">
            <BarChart3 size={18} />
            스캔 가이드
          </TabsTrigger>
          <TabsTrigger value="preview" className="flex items-center gap-2">
            <Eye size={18} />
            멀티 뷰 미리보기
          </TabsTrigger>
          <TabsTrigger value="viewer" className="flex items-center gap-2">
            <FileText size={18} />
            상호작용형 뷰어
          </TabsTrigger>
        </TabsList>

        <TabsContent value="guidance" className="space-y-6">
          <SmartRecordingGuide />
        </TabsContent>

        <TabsContent value="preview" className="space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-6">
            <h2 className="text-2xl font-bold text-white mb-4">멀티뷰 미리보기</h2>
            <p className="text-slate-400 mb-6">
              Top, Bottom, Front, Side 네 개 각도에서 동시에 포인트 클라우드를 확인합니다.
            </p>
            <div className="bg-slate-800 rounded-lg p-4 h-96 flex items-center justify-center">
              <img
                src={`/api/scan/${scanId}/preview/multiview`}
                alt="multiview preview"
                className="max-w-full h-full object-contain rounded"
              />
            </div>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-lg p-6">
            <h2 className="text-2xl font-bold text-white mb-4">커버리지 히트맵</h2>
            <div className="bg-slate-800 rounded-lg p-4 h-96 flex items-center justify-center">
              <img
                src={`/api/scan/${scanId}/preview/coverage-heatmap`}
                alt="coverage heatmap"
                className="max-w-full h-full object-contain rounded"
              />
            </div>
          </div>
        </TabsContent>

        <TabsContent value="viewer" className="space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-6">
            <h2 className="text-2xl font-bold text-white mb-4">상호작용형 3D 뷰어</h2>
            <p className="text-slate-400 mb-6">
              X/Y/Z 축을 따라 자유롭게 회전시키고 스크린샷을 다운로드할 수 있습니다.
            </p>
            {scanId && (
              <InteractiveMeshViewer 
                meshPath={`/api/files/scan/${scanId}/mesh.obj`}
                autoRotate={false}
              />
            )}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
```

---

**완벽합니다! 🎉 완전한 3D 스캔 어시스턴트 시스템 완성!**

## ✨ 핵심 기능

✅ **스마트 녹화 가이드** - 얼마나 더 필요한지 자동 분석  
✅ **각도 제안** - 우선순위별 추천 촬영 각도  
✅ **사전 뷰** - Python Multiplot (Top/Bottom/Front/Side)  
✅ **커버리지 히트맵** - 밀도 시각화  
✅ **상호작용형 뷰어** - X/Y/Z 축 회전 + 토글 + 스크린샷  
✅ **Blender 자동화** - 배치 처리 및 렌더링  

**지금 바로 스캔하세요!** 🚀
