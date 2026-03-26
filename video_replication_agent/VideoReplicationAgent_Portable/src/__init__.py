"""
爆款视频复刻智能体 - 核心模块
"""

__version__ = "1.0.0"
__author__ = "OpenClaw AI"
__description__ = "爆款视频复刻智能体系统"

# 导出主要类
from .video_downloader import VideoDownloader, get_downloader
from .video_analyzer import VideoAnalyzer, get_analyzer
from .text_rewriter import TextRewriter, RewriteConfig, RewriteStyle, get_rewriter
from .face_swapper import FaceSwapper, FaceSwapConfig, get_swapper
from .video_editor import VideoEditor, VideoEditConfig, get_editor
from .video_replicator import VideoReplicator, ReplicationConfig, get_replicator

# 方便导入
__all__ = [
    # 下载器
    "VideoDownloader",
    "get_downloader",
    
    # 分析器
    "VideoAnalyzer",
    "get_analyzer",
    
    # 重写器
    "TextRewriter",
    "RewriteConfig",
    "RewriteStyle",
    "get_rewriter",
    
    # 人脸替换
    "FaceSwapper",
    "FaceSwapConfig",
    "get_swapper",
    
    # 视频编辑
    "VideoEditor",
    "VideoEditConfig",
    "get_editor",
    
    # 主协调器
    "VideoReplicator",
    "ReplicationConfig",
    "get_replicator",
]