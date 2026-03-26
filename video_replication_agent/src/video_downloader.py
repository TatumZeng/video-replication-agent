"""
视频下载模块
支持抖音、快手、TikTok等主流短视频平台
"""

import os
import re
import tempfile
from pathlib import Path
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse

import yt_dlp
from loguru import logger

from config import DOWNLOAD_CONFIG, INPUT_DIR, TEMP_DIR


class VideoDownloader:
    """视频下载器"""
    
    def __init__(self):
        self.ydl_opts = {
            'format': 'best[height<=1080]',  # 最高1080p
            'outtmpl': str(INPUT_DIR / '%(title)s.%(ext)s'),
            'quiet': False,
            'no_warnings': False,
            'extract_flat': False,
            'writeinfojson': True,
            'writethumbnail': True,
            'writesubtitles': False,
            'writeautomaticsub': False,
            'subtitleslangs': ['zh', 'en'],
            'socket_timeout': DOWNLOAD_CONFIG["timeout"],
            'retries': DOWNLOAD_CONFIG["max_retries"],
            'user_agent': DOWNLOAD_CONFIG["user_agent"],
            'cookiefile': None,  # 可以指定cookie文件
        }
    
    def download(self, url: str) -> Dict:
        """
        下载视频
        
        Args:
            url: 视频链接
            
        Returns:
            Dict: 包含视频信息和文件路径的字典
        """
        try:
            logger.info(f"开始下载视频: {url}")
            
            # 创建临时目录
            temp_dir = tempfile.mkdtemp(dir=TEMP_DIR)
            self.ydl_opts['outtmpl'] = os.path.join(temp_dir, '%(title)s.%(ext)s')
            
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                # 获取视频信息
                info = ydl.extract_info(url, download=True)
                
                # 找到下载的视频文件
                video_file = None
                for file in os.listdir(temp_dir):
                    if file.endswith(('.mp4', '.mkv', '.webm', '.flv', '.avi')):
                        video_file = os.path.join(temp_dir, file)
                        break
                
                if not video_file:
                    raise FileNotFoundError("未找到下载的视频文件")
                
                # 提取关键信息
                video_info = {
                    'url': url,
                    'title': info.get('title', '未知标题'),
                    'description': info.get('description', ''),
                    'duration': info.get('duration', 0),
                    'view_count': info.get('view_count', 0),
                    'like_count': info.get('like_count', 0),
                    'comment_count': info.get('comment_count', 0),
                    'uploader': info.get('uploader', '未知上传者'),
                    'upload_date': info.get('upload_date', ''),
                    'tags': info.get('tags', []),
                    'categories': info.get('categories', []),
                    'video_path': video_file,
                    'thumbnail_path': self._find_thumbnail(temp_dir),
                    'info_json_path': self._find_info_json(temp_dir),
                    'platform': self._detect_platform(url),
                    'temp_dir': temp_dir
                }
                
                logger.success(f"视频下载完成: {video_info['title']}")
                logger.info(f"视频时长: {video_info['duration']}秒")
                logger.info(f"视频路径: {video_info['video_path']}")
                
                return video_info
                
        except Exception as e:
            logger.error(f"视频下载失败: {e}")
            raise
    
    def _find_thumbnail(self, directory: str) -> Optional[str]:
        """查找缩略图文件"""
        for file in os.listdir(directory):
            if file.endswith(('.jpg', '.jpeg', '.png', '.webp')):
                return os.path.join(directory, file)
        return None
    
    def _find_info_json(self, directory: str) -> Optional[str]:
        """查找信息JSON文件"""
        for file in os.listdir(directory):
            if file.endswith('.info.json'):
                return os.path.join(directory, file)
        return None
    
    def _detect_platform(self, url: str) -> str:
        """检测视频平台"""
        parsed_url = urlparse(url)
        domain = parsed_url.netloc.lower()
        
        platform_patterns = {
            'douyin': ['douyin.com', 'iesdouyin.com'],
            'kuaishou': ['kuaishou.com', 'kwai.com'],
            'tiktok': ['tiktok.com'],
            'bilibili': ['bilibili.com'],
            'youtube': ['youtube.com', 'youtu.be'],
            'instagram': ['instagram.com'],
            'twitter': ['twitter.com', 'x.com']
        }
        
        for platform, patterns in platform_patterns.items():
            for pattern in patterns:
                if pattern in domain:
                    return platform
        
        return 'unknown'
    
    def extract_audio(self, video_path: str, output_path: Optional[str] = None) -> str:
        """
        从视频中提取音频
        
        Args:
            video_path: 视频文件路径
            output_path: 输出音频路径（可选）
            
        Returns:
            str: 音频文件路径
        """
        try:
            if output_path is None:
                output_path = os.path.join(
                    os.path.dirname(video_path),
                    f"{Path(video_path).stem}.mp3"
                )
            
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': output_path,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'quiet': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # 使用file://协议处理本地文件
                ydl.download([f'file://{video_path}'])
            
            logger.info(f"音频提取完成: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"音频提取失败: {e}")
            raise
    
    def cleanup(self, temp_dir: str):
        """清理临时文件"""
        try:
            import shutil
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
                logger.debug(f"已清理临时目录: {temp_dir}")
        except Exception as e:
            logger.warning(f"清理临时文件失败: {e}")


# 单例模式
_downloader_instance = None

def get_downloader() -> VideoDownloader:
    """获取下载器实例"""
    global _downloader_instance
    if _downloader_instance is None:
        _downloader_instance = VideoDownloader()
    return _downloader_instance


if __name__ == "__main__":
    # 测试代码
    downloader = VideoDownloader()
    test_url = "https://www.douyin.com/video/123"  # 测试用URL
    
    try:
        info = downloader.download(test_url)
        print(f"下载成功: {info['title']}")
    except Exception as e:
        print(f"下载失败: {e}")