"""
工具函数模块
"""

import os
import sys
import json
import time
import hashlib
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

from loguru import logger


def get_timestamp() -> str:
    """获取当前时间戳"""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def create_unique_filename(prefix: str, suffix: str = "") -> str:
    """创建唯一文件名"""
    timestamp = get_timestamp()
    if suffix and not suffix.startswith("."):
        suffix = f".{suffix}"
    return f"{prefix}_{timestamp}{suffix}"


def calculate_file_hash(filepath: str, algorithm: str = "md5") -> str:
    """计算文件哈希值"""
    hash_func = getattr(hashlib, algorithm)()
    
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_func.update(chunk)
    
    return hash_func.hexdigest()


def format_duration(seconds: float) -> str:
    """格式化时长"""
    if seconds < 60:
        return f"{seconds:.1f}秒"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}分钟"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}小时"


def format_file_size(size_bytes: int) -> str:
    """格式化文件大小"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


def safe_delete(filepath: str, max_retries: int = 3) -> bool:
    """安全删除文件"""
    for i in range(max_retries):
        try:
            if os.path.exists(filepath):
                if os.path.isdir(filepath):
                    import shutil
                    shutil.rmtree(filepath)
                else:
                    os.remove(filepath)
                logger.debug(f"已删除: {filepath}")
                return True
        except Exception as e:
            logger.warning(f"删除失败 ({i+1}/{max_retries}): {filepath} - {e}")
            time.sleep(0.1)
    
    return False


def ensure_directory(directory: str) -> bool:
    """确保目录存在"""
    try:
        os.makedirs(directory, exist_ok=True)
        return True
    except Exception as e:
        logger.error(f"创建目录失败: {directory} - {e}")
        return False


def load_json(filepath: str, default: Any = None) -> Any:
    """加载JSON文件"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"加载JSON失败: {filepath} - {e}")
        return default


def save_json(data: Any, filepath: str, indent: int = 2) -> bool:
    """保存JSON文件"""
    try:
        ensure_directory(os.path.dirname(filepath))
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)
        return True
    except Exception as e:
        logger.error(f"保存JSON失败: {filepath} - {e}")
        return False


def get_video_info(video_path: str) -> Dict:
    """获取视频基本信息"""
    try:
        import cv2
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {}
        
        info = {
            'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fps': cap.get(cv2.CAP_PROP_FPS),
            'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            'duration': cap.get(cv2.CAP_PROP_FRAME_COUNT) / max(1, cap.get(cv2.CAP_PROP_FPS)),
            'codec': int(cap.get(cv2.CAP_PROP_FOURCC)),
            'file_size': os.path.getsize(video_path) if os.path.exists(video_path) else 0
        }
        
        cap.release()
        return info
        
    except Exception as e:
        logger.error(f"获取视频信息失败: {e}")
        return {}


def resize_image(image_path: str, target_size: tuple, output_path: Optional[str] = None) -> str:
    """调整图片大小"""
    try:
        import cv2
        import numpy as np
        
        # 读取图片
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"无法读取图片: {image_path}")
        
        # 调整大小
        resized = cv2.resize(img, target_size, interpolation=cv2.INTER_AREA)
        
        # 保存图片
        if output_path is None:
            output_path = image_path
        
        cv2.imwrite(output_path, resized)
        return output_path
        
    except Exception as e:
        logger.error(f"调整图片大小失败: {e}")
        return image_path


def extract_audio_from_video(video_path: str, output_path: Optional[str] = None) -> str:
    """从视频中提取音频"""
    try:
        from moviepy.editor import VideoFileClip
        
        if output_path is None:
            output_path = os.path.splitext(video_path)[0] + ".mp3"
        
        with VideoFileClip(video_path) as video:
            video.audio.write_audiofile(output_path, verbose=False, logger=None)
        
        return output_path
        
    except Exception as e:
        logger.error(f"提取音频失败: {e}")
        return ""


def merge_audio_video(video_path: str, audio_path: str, output_path: str) -> bool:
    """合并音频和视频"""
    try:
        from moviepy.editor import VideoFileClip, AudioFileClip
        
        # 加载视频和音频
        video = VideoFileClip(video_path)
        audio = AudioFileClip(audio_path)
        
        # 设置音频时长与视频一致
        if audio.duration > video.duration:
            audio = audio.subclip(0, video.duration)
        
        # 合并并保存
        final_video = video.set_audio(audio)
        final_video.write_videofile(
            output_path,
            codec='libx264',
            audio_codec='aac',
            verbose=False,
            logger=None
        )
        
        # 关闭剪辑
        video.close()
        audio.close()
        final_video.close()
        
        return True
        
    except Exception as e:
        logger.error(f"合并音频视频失败: {e}")
        return False


def get_system_info() -> Dict:
    """获取系统信息"""
    import platform
    import psutil
    
    info = {
        'platform': platform.system(),
        'platform_version': platform.version(),
        'architecture': platform.machine(),
        'processor': platform.processor(),
        'python_version': platform.python_version(),
        'cpu_count': psutil.cpu_count(),
        'memory_total': psutil.virtual_memory().total,
        'memory_available': psutil.virtual_memory().available,
    }
    
    # 尝试获取GPU信息
    try:
        import torch
        info['torch_version'] = torch.__version__
        info['cuda_available'] = torch.cuda.is_available()
        if info['cuda_available']:
            info['cuda_version'] = torch.version.cuda
            info['gpu_count'] = torch.cuda.device_count()
            info['gpu_names'] = [torch.cuda.get_device_name(i) for i in range(info['gpu_count'])]
    except ImportError:
        info['torch_available'] = False
    
    return info


def validate_url(url: str) -> bool:
    """验证URL格式"""
    import re
    
    # 简单的URL验证
    url_pattern = re.compile(
        r'^(https?://)?'  # http:// or https://
        r'([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+'  # domain
        r'[a-zA-Z]{2,}'  # top level domain
        r'(:\d+)?'  # port
        r'(/.*)?$'  # path
    )
    
    return bool(url_pattern.match(url))


def validate_image_file(filepath: str) -> bool:
    """验证图片文件"""
    if not os.path.exists(filepath):
        return False
    
    # 检查文件扩展名
    valid_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
    ext = os.path.splitext(filepath)[1].lower()
    
    if ext not in valid_extensions:
        return False
    
    # 检查文件大小（最大10MB）
    max_size = 10 * 1024 * 1024  # 10MB
    if os.path.getsize(filepath) > max_size:
        return False
    
    return True


def validate_video_file(filepath: str) -> bool:
    """验证视频文件"""
    if not os.path.exists(filepath):
        return False
    
    # 检查文件扩展名
    valid_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.webm'}
    ext = os.path.splitext(filepath)[1].lower()
    
    if ext not in valid_extensions:
        return False
    
    # 检查文件大小（最大500MB）
    max_size = 500 * 1024 * 1024  # 500MB
    if os.path.getsize(filepath) > max_size:
        return False
    
    return True


def cleanup_old_files(directory: str, max_age_hours: int = 24) -> int:
    """清理旧文件"""
    if not os.path.exists(directory):
        return 0
    
    current_time = time.time()
    max_age_seconds = max_age_hours * 3600
    deleted_count = 0
    
    for root, dirs, files in os.walk(directory):
        for file in files:
            filepath = os.path.join(root, file)
            
            # 检查文件年龄
            try:
                file_age = current_time - os.path.getmtime(filepath)
                if file_age > max_age_seconds:
                    safe_delete(filepath)
                    deleted_count += 1
            except Exception:
                pass
    
    logger.info(f"清理了 {deleted_count} 个旧文件")
    return deleted_count


class PerformanceTimer:
    """性能计时器"""
    
    def __init__(self, name: str = "操作"):
        self.name = name
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        logger.debug(f"开始 {self.name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.time()
        elapsed = self.end_time - self.start_time
        logger.debug(f"完成 {self.name}, 耗时: {elapsed:.2f}秒")
    
    def elapsed(self) -> float:
        """获取经过的时间"""
        if self.start_time is None:
            return 0.0
        if self.end_time is None:
            return time.time() - self.start_time
        return self.end_time - self.start_time