"""
人脸替换模块
使用InsightFace或ROOP进行人脸替换
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import onnxruntime as ort
from dataclasses import dataclass

from loguru import logger
import insightface
from insightface.app import FaceAnalysis
from insightface.model_zoo import get_model

from config import MODEL_CONFIG


@dataclass
class FaceSwapConfig:
    """人脸替换配置"""
    similarity_threshold: float = 0.5  # 相似度阈值
    blend_ratio: float = 0.8  # 融合比例
    smooth_boundary: bool = True  # 平滑边界
    adjust_lighting: bool = True  # 调整光照
    preserve_expressions: bool = True  # 保留表情
    max_faces: int = 5  # 最大人脸数


class FaceSwapper:
    """人脸替换器"""
    
    def __init__(self):
        self.face_app = None
        self.swap_model = None
        self.initialized = False
    
    def initialize(self):
        """初始化模型"""
        try:
            if not self.initialized:
                # 初始化人脸检测
                self.face_app = FaceAnalysis(
                    name=MODEL_CONFIG["face_detection"]["model_path"].split('/')[-1],
                    providers=[MODEL_CONFIG["face_detection"]["provider"]]
                )
                self.face_app.prepare(
                    ctx_id=0,
                    det_size=MODEL_CONFIG["face_detection"]["det_size"]
                )
                
                # 初始化人脸替换模型
                swap_model_path = MODEL_CONFIG["face_swap"]["model_path"]
                if Path(swap_model_path).exists():
                    self.swap_model = get_model(swap_model_path)
                    self.swap_model.prepare(ctx_id=0)
                else:
                    logger.warning(f"人脸替换模型不存在: {swap_model_path}")
                    logger.info("将使用InsightFace内置的人脸交换功能")
                
                self.initialized = True
                logger.success("人脸替换模型初始化完成")
                
        except Exception as e:
            logger.error(f"人脸替换模型初始化失败: {e}")
            raise
    
    def swap_faces_in_image(
        self,
        source_image: np.ndarray,
        target_image: np.ndarray,
        source_face_index: int = 0,
        target_face_index: int = 0,
        config: Optional[FaceSwapConfig] = None
    ) -> np.ndarray:
        """
        在图片中替换人脸
        
        Args:
            source_image: 源图片（提供人脸的图片）
            target_image: 目标图片（要被替换的图片）
            source_face_index: 源图片中人脸的索引
            target_face_index: 目标图片中人脸的索引
            config: 替换配置
            
        Returns:
            np.ndarray: 替换后的图片
        """
        if config is None:
            config = FaceSwapConfig()
        
        try:
            if not self.initialized:
                self.initialize()
            
            logger.info("开始人脸替换")
            
            # 检测人脸
            source_faces = self.face_app.get(source_image)
            target_faces = self.face_app.get(target_image)
            
            if not source_faces:
                raise ValueError("源图片中未检测到人脸")
            if not target_faces:
                raise ValueError("目标图片中未检测到人脸")
            
            # 选择指定的人脸
            if source_face_index >= len(source_faces):
                logger.warning(f"源图片人脸索引{source_face_index}超出范围，使用第0个人脸")
                source_face_index = 0
            
            if target_face_index >= len(target_faces):
                logger.warning(f"目标图片人脸索引{target_face_index}超出范围，使用第0个人脸")
                target_face_index = 0
            
            source_face = source_faces[source_face_index]
            target_face = target_faces[target_face_index]
            
            logger.info(f"使用源图片第{source_face_index}个人脸")
            logger.info(f"替换目标图片第{target_face_index}个人脸")
            
            # 执行人脸替换
            if self.swap_model is not None:
                # 使用专门的换脸模型
                result_image = self._swap_with_model(
                    source_image, target_image, source_face, target_face, config
                )
            else:
                # 使用InsightFace内置的换脸功能
                result_image = self._swap_with_insightface(
                    source_image, target_image, source_face, target_face, config
                )
            
            logger.success("人脸替换完成")
            return result_image
            
        except Exception as e:
            logger.error(f"人脸替换失败: {e}")
            raise
    
    def _swap_with_model(
        self,
        source_image: np.ndarray,
        target_image: np.ndarray,
        source_face,
        target_face,
        config: FaceSwapConfig
    ) -> np.ndarray:
        """使用换脸模型进行替换"""
        try:
            # 获取人脸特征
            source_embedding = source_face.embedding
            target_embedding = target_face.embedding
            
            # 使用模型进行人脸交换
            result_image = self.swap_model.get(
                target_image,
                target_face,
                source_face,
                paste_back=True
            )
            
            # 后处理
            if config.blend_ratio < 1.0:
                result_image = self._blend_faces(
                    target_image, result_image, target_face.bbox, config.blend_ratio
                )
            
            if config.smooth_boundary:
                result_image = self._smooth_boundary(result_image, target_face.bbox)
            
            if config.adjust_lighting:
                result_image = self._adjust_lighting(result_image, target_image, target_face.bbox)
            
            return result_image
            
        except Exception as e:
            logger.error(f"模型换脸失败: {e}")
            # 回退到简单方法
            return self._simple_face_swap(source_image, target_image, source_face, target_face, config)
    
    def _swap_with_insightface(
        self,
        source_image: np.ndarray,
        target_image: np.ndarray,
        source_face,
        target_face,
        config: FaceSwapConfig
    ) -> np.ndarray:
        """使用InsightFace内置功能进行替换"""
        try:
            # 简单的面部替换：将源人脸区域粘贴到目标图像
            result_image = target_image.copy()
            
            # 获取人脸区域
            src_bbox = source_face.bbox.astype(int)
            tgt_bbox = target_face.bbox.astype(int)
            
            # 提取源人脸区域
            src_face = source_image[src_bbox[1]:src_bbox[3], src_bbox[0]:src_bbox[2]]
            
            # 调整大小以匹配目标区域
            tgt_height = tgt_bbox[3] - tgt_bbox[1]
            tgt_width = tgt_bbox[2] - tgt_bbox[0]
            
            if src_face.size > 0:
                src_face_resized = cv2.resize(src_face, (tgt_width, tgt_height))
                
                # 创建掩码
                mask = self._create_face_mask(src_face_resized.shape)
                
                # 应用融合
                if config.blend_ratio < 1.0:
                    src_face_resized = cv2.addWeighted(
                        src_face_resized,
                        config.blend_ratio,
                        target_image[tgt_bbox[1]:tgt_bbox[3], tgt_bbox[0]:tgt_bbox[2]],
                        1 - config.blend_ratio,
                        0
                    )
                
                # 将人脸粘贴到目标图像
                for c in range(3):  # 对每个颜色通道
                    result_image[tgt_bbox[1]:tgt_bbox[3], tgt_bbox[0]:tgt_bbox[2], c] = \
                        result_image[tgt_bbox[1]:tgt_bbox[3], tgt_bbox[0]:tgt_bbox[2], c] * (1 - mask) + \
                        src_face_resized[:, :, c] * mask
            
            return result_image
            
        except Exception as e:
            logger.error(f"InsightFace换脸失败: {e}")
            return self._simple_face_swap(source_image, target_image, source_face, target_face, config)
    
    def _simple_face_swap(
        self,
        source_image: np.ndarray,
        target_image: np.ndarray,
        source_face,
        target_face,
        config: FaceSwapConfig
    ) -> np.ndarray:
        """简单的人脸替换（备用方法）"""
        result_image = target_image.copy()
        
        # 获取人脸关键点
        if hasattr(source_face, 'kps') and hasattr(target_face, 'kps'):
            src_kps = source_face.kps
            tgt_kps = target_face.kps
            
            # 使用仿射变换将源人脸对齐到目标人脸
            transformation = cv2.estimateAffinePartial2D(
                src_kps[:3],  # 使用前3个关键点（眼睛和鼻子）
                tgt_kps[:3]
            )[0]
            
            if transformation is not None:
                # 提取源人脸区域
                src_bbox = source_face.bbox.astype(int)
                src_face = source_image[src_bbox[1]:src_bbox[3], src_bbox[0]:src_bbox[2]]
                
                # 应用变换
                transformed_face = cv2.warpAffine(
                    src_face,
                    transformation,
                    (target_image.shape[1], target_image.shape[0])
                )
                
                # 创建掩码
                mask = np.zeros_like(target_image[:, :, 0])
                tgt_bbox = target_face.bbox.astype(int)
                cv2.rectangle(mask, (tgt_bbox[0], tgt_bbox[1]), (tgt_bbox[2], tgt_bbox[3]), 255, -1)
                
                # 高斯模糊掩码边缘
                mask = cv2.GaussianBlur(mask, (51, 51), 0)
                mask = mask / 255.0
                
                # 融合图像
                for c in range(3):
                    result_image[:, :, c] = \
                        result_image[:, :, c] * (1 - mask) + \
                        transformed_face[:, :, c] * mask
        
        return result_image
    
    def _create_face_mask(self, shape: Tuple[int, int]) -> np.ndarray:
        """创建人脸掩码（椭圆形）"""
        h, w = shape[:2]
        mask = np.zeros((h, w), dtype=np.float32)
        
        # 创建椭圆形掩码
        center_x, center_y = w // 2, h // 2
        radius_x, radius_y = w // 2, h // 2
        
        y, x = np.ogrid[:h, :w]
        ellipse_mask = ((x - center_x) / radius_x) ** 2 + ((y - center_y) / radius_y) ** 2 <= 1
        mask[ellipse_mask] = 1.0
        
        # 模糊边缘
        mask = cv2.GaussianBlur(mask, (21, 21), 0)
        
        return mask
    
    def _blend_faces(
        self,
        original: np.ndarray,
        swapped: np.ndarray,
        bbox: List[int],
        blend_ratio: float
    ) -> np.ndarray:
        """融合人脸区域"""
        result = swapped.copy()
        x1, y1, x2, y2 = bbox
        
        # 只融合人脸区域
        face_region_original = original[y1:y2, x1:x2]
        face_region_swapped = swapped[y1:y2, x1:x2]
        
        if face_region_original.shape == face_region_swapped.shape:
            blended_face = cv2.addWeighted(
                face_region_swapped,
                blend_ratio,
                face_region_original,
                1 - blend_ratio,
                0
            )
            result[y1:y2, x1:x2] = blended_face
        
        return result
    
    def _smooth_boundary(self, image: np.ndarray, bbox: List[int]) -> np.ndarray:
        """平滑边界"""
        result = image.copy()
        x1, y1, x2, y2 = bbox
        
        # 扩展边界区域
        expand = 10
        x1 = max(0, x1 - expand)
        y1 = max(0, y1 - expand)
        x2 = min(image.shape[1], x2 + expand)
        y2 = min(image.shape[0], y2 + expand)
        
        # 创建掩码
        mask = np.zeros(image.shape[:2], dtype=np.float32)
        cv2.rectangle(mask, (x1, y1), (x2, y2), 1.0, -1)
        
        # 模糊掩码
        mask = cv2.GaussianBlur(mask, (51, 51), 0)
        
        # 应用掩码
        for c in range(3):
            result[:, :, c] = image[:, :, c] * mask
        
        return result
    
    def _adjust_lighting(
        self,
        swapped_image: np.ndarray,
        original_image: np.ndarray,
        bbox: List[int]
    ) -> np.ndarray:
        """调整光照"""
        result = swapped_image.copy()
        x1, y1, x2, y2 = bbox
        
        # 提取人脸区域
        swapped_face = swapped_image[y1:y2, x1:x2]
        original_face = original_image[y1:y2, x1:x2]
        
        if swapped_face.size > 0 and original_face.size > 0:
            # 计算颜色直方图匹配
            for c in range(3):
                swapped_channel = swapped_face[:, :, c]
                original_channel = original_face[:, :, c]
                
                # 计算均值和标准差
                swapped_mean = np.mean(swapped_channel)
                swapped_std = np.std(swapped_channel)
                original_mean = np.mean(original_channel)
                original_std = np.std(original_channel)
                
                # 避免除零
                if swapped_std > 0:
                    # 颜色匹配
                    matched_channel = (swapped_channel - swapped_mean) * (original_std / swapped_std) + original_mean
                    matched_channel = np.clip(matched_channel, 0, 255).astype(np.uint8)
                    
                    result[y1:y2, x1:x2, c] = matched_channel
        
        return result
    
    def swap_faces_in_video(
        self,
        source_image_path: str,
        target_video_path: str,
        output_video_path: str,
        config: Optional[FaceSwapConfig] = None
    ) -> Dict:
        """
        在视频中替换人脸
        
        Args:
            source_image_path: 源图片路径（提供人脸）
            target_video_path: 目标视频路径
            output_video_path: 输出视频路径
            config: 替换配置
            
        Returns:
            Dict: 处理结果
        """
        if config is None:
            config = FaceSwapConfig()
        
        try:
            logger.info(f"开始处理视频: {target_video_path}")
            logger.info(f"使用源图片: {source_image_path}")
            
            # 读取源图片
            source_image = cv2.imread(source_image_path)
            if source_image is None:
                raise ValueError(f"无法读取源图片: {source_image_path}")
            
            # 打开视频
            cap = cv2.VideoCapture(target_video_path)
            if not cap.isOpened():
                raise ValueError(f"无法打开视频: {target_video_path}")
            
            # 获取视频信息
            fps = cap.get(cv2.CAP_PROP_FPS)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # 创建视频写入器
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))
            
            logger.info(f"视频信息: {width}x{height}, {fps}fps, {total_frames}帧")
            
            frame_count = 0
            processed_frames = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_count += 1
                
                # 每N帧处理一次（为了性能）
                process_frame = (frame_count % max(1, int(fps / 5))) == 0
                
                if process_frame:
                    try:
                        # 替换人脸
                        result_frame = self.swap_faces_in_image(
                            source_image, frame, config=config
                        )
                        out.write(result_frame)
                        processed_frames += 1
                        
                        if processed_frames % 10 == 0:
                            logger.debug(f"已处理{processed_frames}帧 ({frame_count}/{total_frames})")
                            
                    except Exception as e:
                        logger.warning(f"第{frame_count}帧处理失败: {e}")
                        out.write(frame)  # 写入原始帧
                else:
                    out.write(frame)  # 写入原始帧
            
            # 释放资源
            cap.release()
            out.release()
            
            result = {
                'success': True,
                'output_path': output_video_path,
                'total_frames': frame_count,
                'processed_frames