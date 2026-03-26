"""
视频分析模块
分析视频内容：人脸检测、场景分析、音频提取等
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import json
import tempfile

from loguru import logger
import insightface
from insightface.app import FaceAnalysis
from moviepy.editor import VideoFileClip
import speech_recognition as sr

from config import MODEL_CONFIG, VIDEO_CONFIG


class VideoAnalyzer:
    """视频分析器"""
    
    def __init__(self):
        self.face_app = None
        self.recognizer = sr.Recognizer()
        
    def initialize_face_detection(self):
        """初始化人脸检测"""
        try:
            if self.face_app is None:
                self.face_app = FaceAnalysis(
                    name=MODEL_CONFIG["face_detection"]["model_path"].split('/')[-1],
                    providers=[MODEL_CONFIG["face_detection"]["provider"]]
                )
                self.face_app.prepare(
                    ctx_id=0,
                    det_size=MODEL_CONFIG["face_detection"]["det_size"]
                )
                logger.info("人脸检测模型初始化完成")
        except Exception as e:
            logger.error(f"人脸检测模型初始化失败: {e}")
            raise
    
    def analyze(self, video_path: str) -> Dict:
        """
        分析视频内容
        
        Args:
            video_path: 视频文件路径
            
        Returns:
            Dict: 分析结果
        """
        try:
            logger.info(f"开始分析视频: {video_path}")
            
            # 初始化人脸检测
            self.initialize_face_detection()
            
            # 获取视频基本信息
            video_info = self._get_video_info(video_path)
            
            # 分析视频帧
            frame_analysis = self._analyze_frames(video_path, video_info)
            
            # 提取音频并识别
            audio_text = self._extract_and_recognize_audio(video_path)
            
            # 分析场景
            scene_analysis = self._analyze_scenes(video_path)
            
            # 综合结果
            analysis_result = {
                'video_info': video_info,
                'frame_analysis': frame_analysis,
                'audio_text': audio_text,
                'scene_analysis': scene_analysis,
                'summary': self._generate_summary(video_info, frame_analysis, audio_text)
            }
            
            logger.success(f"视频分析完成")
            logger.info(f"检测到{len(frame_analysis['faces'])}个人脸")
            logger.info(f"音频识别文本长度: {len(audio_text)}字符")
            
            return analysis_result
            
        except Exception as e:
            logger.error(f"视频分析失败: {e}")
            raise
    
    def _get_video_info(self, video_path: str) -> Dict:
        """获取视频基本信息"""
        try:
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                raise ValueError(f"无法打开视频文件: {video_path}")
            
            info = {
                'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                'fps': cap.get(cv2.CAP_PROP_FPS),
                'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                'duration': int(cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS)),
                'codec': int(cap.get(cv2.CAP_PROP_FOURCC)),
                'format': Path(video_path).suffix.lower()
            }
            
            cap.release()
            return info
            
        except Exception as e:
            logger.error(f"获取视频信息失败: {e}")
            raise
    
    def _analyze_frames(self, video_path: str, video_info: Dict) -> Dict:
        """分析视频帧"""
        try:
            cap = cv2.VideoCapture(video_path)
            frame_interval = max(1, int(video_info['fps']))  # 每秒分析一帧
            
            faces = []
            frame_count = 0
            analyzed_frames = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_count += 1
                
                # 按间隔分析帧
                if frame_count % frame_interval == 0:
                    # 检测人脸
                    frame_faces = self._detect_faces_in_frame(frame, frame_count)
                    faces.extend(frame_faces)
                    
                    analyzed_frames += 1
                    if analyzed_frames % 10 == 0:
                        logger.debug(f"已分析{analyzed_frames}帧，检测到{len(faces)}个人脸")
            
            cap.release()
            
            # 统计人脸信息
            face_stats = self._analyze_face_statistics(faces)
            
            return {
                'total_frames_analyzed': analyzed_frames,
                'faces': faces,
                'face_statistics': face_stats,
                'main_faces': self._identify_main_faces(faces)
            }
            
        except Exception as e:
            logger.error(f"分析视频帧失败: {e}")
            raise
    
    def _detect_faces_in_frame(self, frame: np.ndarray, frame_number: int) -> List[Dict]:
        """在单帧中检测人脸"""
        try:
            # 转换颜色空间
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # 检测人脸
            faces = self.face_app.get(rgb_frame)
            
            detected_faces = []
            for i, face in enumerate(faces):
                # 获取人脸边界框
                bbox = face.bbox.astype(int)
                
                # 获取人脸特征
                detected_faces.append({
                    'frame_number': frame_number,
                    'face_id': i,
                    'bbox': bbox.tolist(),
                    'confidence': face.det_score,
                    'landmarks': face.kps.tolist() if hasattr(face, 'kps') else [],
                    'embedding': face.embedding.tolist() if hasattr(face, 'embedding') else [],
                    'age': face.age if hasattr(face, 'age') else None,
                    'gender': face.gender if hasattr(face, 'gender') else None,
                    'pose': face.pose.tolist() if hasattr(face, 'pose') else []
                })
            
            return detected_faces
            
        except Exception as e:
            logger.error(f"检测人脸失败: {e}")
            return []
    
    def _analyze_face_statistics(self, faces: List[Dict]) -> Dict:
        """分析人脸统计信息"""
        if not faces:
            return {}
        
        # 按人脸ID分组（简单的基于位置的分组）
        face_groups = {}
        for face in faces:
            # 简单的分组逻辑：如果人脸在相似位置出现多次，认为是同一个人
            bbox_key = f"{face['bbox'][0]//50}_{face['bbox'][1]//50}"
            if bbox_key not in face_groups:
                face_groups[bbox_key] = []
            face_groups[bbox_key].append(face)
        
        # 计算统计信息
        total_faces = len(faces)
        unique_faces = len(face_groups)
        
        # 计算平均置信度
        avg_confidence = sum(f['confidence'] for f in faces) / total_faces
        
        # 找到主要人脸（出现次数最多的）
        main_face_group = max(face_groups.values(), key=len)
        main_face_appearances = len(main_face_group)
        
        return {
            'total_faces_detected': total_faces,
            'unique_faces_estimated': unique_faces,
            'average_confidence': avg_confidence,
            'main_face_appearances': main_face_appearances,
            'face_groups_count': unique_faces
        }
    
    def _identify_main_faces(self, faces: List[Dict]) -> List[Dict]:
        """识别主要人脸"""
        if not faces:
            return []
        
        # 简单的基于出现频率的识别
        face_groups = {}
        for face in faces:
            bbox_key = f"{face['bbox'][0]//50}_{face['bbox'][1]//50}"
            if bbox_key not in face_groups:
                face_groups[bbox_key] = {
                    'count': 0,
                    'faces': [],
                    'avg_bbox': [0, 0, 0, 0]
                }
            face_groups[bbox_key]['count'] += 1
            face_groups[bbox_key]['faces'].append(face)
        
        # 计算平均边界框
        for key, group in face_groups.items():
            bboxes = np.array([f['bbox'] for f in group['faces']])
            group['avg_bbox'] = bboxes.mean(axis=0).astype(int).tolist()
        
        # 按出现次数排序
        sorted_groups = sorted(face_groups.items(), key=lambda x: x[1]['count'], reverse=True)
        
        main_faces = []
        for i, (key, group) in enumerate(sorted_groups[:3]):  # 取前3个主要人脸
            sample_face = group['faces'][0]
            main_faces.append({
                'face_id': i,
                'appearance_count': group['count'],
                'avg_bbox': group['avg_bbox'],
                'sample_confidence': sample_face['confidence'],
                'sample_landmarks': sample_face['landmarks']
            })
        
        return main_faces
    
    def _extract_and_recognize_audio(self, video_path: str) -> str:
        """提取并识别音频"""
        try:
            # 使用moviepy提取音频
            with VideoFileClip(video_path) as video:
                # 创建临时音频文件
                with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_audio:
                    audio_path = temp_audio.name
                    video.audio.write_audiofile(audio_path, verbose=False, logger=None)
            
            # 识别语音
            with sr.AudioFile(audio_path) as source:
                audio = self.recognizer.record(source)
                
                try:
                    # 尝试使用Google语音识别（需要网络）
                    text = self.recognizer.recognize_google(audio, language='zh-CN')
                except sr.UnknownValueError:
                    text = ""
                    logger.warning("无法识别音频内容")
                except sr.RequestError as e:
                    text = ""
                    logger.warning(f"语音识别服务错误: {e}")
            
            # 清理临时文件
            import os
            os.unlink(audio_path)
            
            return text
            
        except Exception as e:
            logger.error(f"音频识别失败: {e}")
            return ""
    
    def _analyze_scenes(self, video_path: str) -> Dict:
        """分析视频场景"""
        try:
            cap = cv2.VideoCapture(video_path)
            scene_changes = []
            prev_frame = None
            frame_count = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_count += 1
                
                # 每10帧分析一次
                if frame_count % 10 == 0:
                    if prev_frame is not None:
                        # 计算帧间差异
                        diff = cv2.absdiff(prev_frame, frame)
                        diff_mean = diff.mean()
                        
                        if diff_mean > 30:  # 阈值，可根据需要调整
                            scene_changes.append({
                                'frame': frame_count,
                                'time': frame_count / cap.get(cv2.CAP_PROP_FPS),
                                'change_intensity': float(diff_mean)
                            })
                    
                    prev_frame = frame.copy()
            
            cap.release()
            
            return {
                'scene_changes': scene_changes,
                'total_scenes': len(scene_changes) + 1,
                'avg_scene_duration': frame_count / max(1, len(scene_changes)) / cap.get(cv2.CAP_PROP_FPS)
            }
            
        except Exception as e:
            logger.error(f"场景分析失败: {e}")
            return {'scene_changes': [], 'total_scenes': 1, 'avg_scene_duration': 0}
    
    def _generate_summary(self, video_info: Dict, frame_analysis: Dict, audio_text: str) -> Dict:
        """生成分析摘要"""
        summary = {
            'duration_seconds': video_info['duration'],
            'resolution': f"{video_info['width']}x{video_info['height']}",
            'fps': video_info['fps'],
            'total_faces': frame_analysis['face_statistics'].get('total_faces_detected', 0),
            'unique_faces': frame_analysis['face_statistics'].get('unique_faces_estimated', 0),
            'audio_text_length': len(audio_text),
            'has_audio': len(audio_text) > 0,
            'scene_count': frame_analysis.get('scene_analysis', {}).get('total_scenes', 1),
            'main_content': audio_text[:200] + "..." if len(audio_text) > 200 else audio_text
        }
        
        return summary


# 单例模式
_analyzer_instance = None

def get_analyzer() -> VideoAnalyzer:
    """获取分析器实例"""
    global _analyzer_instance
    if _analyzer_instance is None:
        _analyzer_instance = VideoAnalyzer()
    return _analyzer_instance


if __name__ == "__main__":
    # 测试代码
    analyzer = VideoAnalyzer()
    
    # 需要实际视频文件进行测试
    test_video = "test_video.mp4"
    
    if Path(test_video).exists():
        try:
            result = analyzer.analyze(test_video)
            print(f"分析完成:")
            print(f"视频时长: {result['video_info']['duration']}秒")
            print(f"检测到人脸: {result['frame_analysis']['face_statistics']['total_faces_detected']}个")
            print(f"音频文本: {result['audio_text'][:100]}...")
        except Exception as e:
            print(f"分析失败: {e}")
    else:
        print(f"测试视频不存在: {test_video}")