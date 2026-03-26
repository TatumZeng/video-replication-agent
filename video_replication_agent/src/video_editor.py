"""
视频编辑模块
使用MoviePy进行视频编辑、添加字幕、音频处理等
"""

import os
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from loguru import logger
from moviepy.editor import (
    VideoFileClip, AudioFileClip, CompositeVideoClip,
    TextClip, ImageClip, ColorClip, concatenate_videoclips
)
from moviepy.video.fx.all import resize, crop, speedx
import numpy as np

from config import VIDEO_CONFIG


@dataclass
class VideoEditConfig:
    """视频编辑配置"""
    add_subtitles: bool = True  # 添加字幕
    subtitle_font: str = "SimHei"  # 字幕字体
    subtitle_fontsize: int = 40  # 字幕字号
    subtitle_color: str = "white"  # 字幕颜色
    subtitle_bg_color: str = "black"  # 字幕背景色
    subtitle_position: str = "bottom"  # 字幕位置
    add_watermark: bool = False  # 添加水印
    watermark_text: str = "复刻视频"  # 水印文字
    adjust_audio: bool = True  # 调整音频
    target_duration: Optional[float] = None  # 目标时长
    output_format: str = "mp4"  # 输出格式
    quality: str = "high"  # 视频质量


class VideoEditor:
    """视频编辑器"""
    
    def __init__(self):
        self.temp_files = []
    
    def edit_video(
        self,
        video_path: str,
        output_path: str,
        subtitles: Optional[List[Dict]] = None,
        audio_path: Optional[str] = None,
        config: Optional[VideoEditConfig] = None
    ) -> Dict:
        """
        编辑视频
        
        Args:
            video_path: 输入视频路径
            output_path: 输出视频路径
            subtitles: 字幕列表，每个元素为{'text': '字幕', 'start': 开始时间, 'end': 结束时间}
            audio_path: 新音频路径（可选）
            config: 编辑配置
            
        Returns:
            Dict: 编辑结果
        """
        if config is None:
            config = VideoEditConfig()
        
        try:
            logger.info(f"开始编辑视频: {video_path}")
            
            # 加载视频
            video_clip = VideoFileClip(video_path)
            original_duration = video_clip.duration
            
            # 调整视频时长
            if config.target_duration and config.target_duration > 0:
                video_clip = self._adjust_duration(video_clip, config.target_duration)
            
            # 处理音频
            if audio_path and os.path.exists(audio_path):
                video_clip = self._replace_audio(video_clip, audio_path, config)
            elif config.adjust_audio:
                video_clip = self._adjust_audio(video_clip)
            
            # 添加字幕
            if config.add_subtitles and subtitles:
                video_clip = self._add_subtitles(video_clip, subtitles, config)
            
            # 添加水印
            if config.add_watermark:
                video_clip = self._add_watermark(video_clip, config)
            
            # 调整分辨率
            video_clip = self._adjust_resolution(video_clip)
            
            # 写入输出文件
            logger.info(f"正在写入输出文件: {output_path}")
            
            # 设置输出参数
            output_params = self._get_output_params(config)
            
            # 写入视频
            video_clip.write_videofile(
                output_path,
                codec='libx264',
                audio_codec='aac',
                **output_params
            )
            
            # 关闭视频剪辑
            video_clip.close()
            
            # 清理临时文件
            self._cleanup_temp_files()
            
            result = {
                'success': True,
                'output_path': output_path,
                'original_duration': original_duration,
                'final_duration': video_clip.duration,
                'resolution': f"{video_clip.w}x{video_clip.h}",
                'file_size': os.path.getsize(output_path) if os.path.exists(output_path) else 0
            }
            
            logger.success(f"视频编辑完成: {output_path}")
            logger.info(f"文件大小: {result['file_size'] / 1024 / 1024:.2f} MB")
            
            return result
            
        except Exception as e:
            logger.error(f"视频编辑失败: {e}")
            # 清理临时文件
            self._cleanup_temp_files()
            raise
    
    def _adjust_duration(self, clip, target_duration: float):
        """调整视频时长"""
        current_duration = clip.duration
        
        if current_duration <= target_duration:
            # 视频太短，需要延长
            return self._extend_video(clip, target_duration)
        else:
            # 视频太长，需要缩短
            return self._shorten_video(clip, target_duration)
    
    def _extend_video(self, clip, target_duration: float):
        """延长视频（通过循环或添加黑帧）"""
        if clip.duration >= target_duration:
            return clip
        
        # 计算需要循环的次数
        loops = int(np.ceil(target_duration / clip.duration))
        
        # 创建循环视频列表
        clips_to_concat = [clip] * loops
        
        # 拼接视频
        extended_clip = concatenate_videoclips(clips_to_concat)
        
        # 裁剪到目标时长
        if extended_clip.duration > target_duration:
            extended_clip = extended_clip.subclip(0, target_duration)
        
        return extended_clip
    
    def _shorten_video(self, clip, target_duration: float):
        """缩短视频"""
        if clip.duration <= target_duration:
            return clip
        
        # 简单的裁剪：从中间截取
        start_time = (clip.duration - target_duration) / 2
        shortened_clip = clip.subclip(start_time, start_time + target_duration)
        
        return shortened_clip
    
    def _replace_audio(self, video_clip, audio_path: str, config: VideoEditConfig):
        """替换音频"""
        try:
            audio_clip = AudioFileClip(audio_path)
            
            # 调整音频时长以匹配视频
            if audio_clip.duration > video_clip.duration:
                audio_clip = audio_clip.subclip(0, video_clip.duration)
            elif audio_clip.duration < video_clip.duration:
                # 循环音频
                loops = int(np.ceil(video_clip.duration / audio_clip.duration))
                audio_clips = [audio_clip] * loops
                audio_clip = concatenate_videoclips(audio_clips, method="compose")
                audio_clip = audio_clip.subclip(0, video_clip.duration)
            
            # 设置音频音量
            if config.adjust_audio:
                audio_clip = audio_clip.volumex(1.2)  # 提高音量
            
            # 替换音频
            video_clip = video_clip.set_audio(audio_clip)
            
            # 关闭音频剪辑
            audio_clip.close()
            
            return video_clip
            
        except Exception as e:
            logger.warning(f"替换音频失败: {e}")
            return video_clip
    
    def _adjust_audio(self, video_clip):
        """调整音频"""
        if video_clip.audio is None:
            return video_clip
        
        try:
            # 简单的音频增强
            audio = video_clip.audio
            audio = audio.volumex(1.1)  # 稍微提高音量
            
            return video_clip.set_audio(audio)
            
        except Exception as e:
            logger.warning(f"调整音频失败: {e}")
            return video_clip
    
    def _add_subtitles(self, video_clip, subtitles: List[Dict], config: VideoEditConfig):
        """添加字幕"""
        try:
            subtitle_clips = []
            
            for i, subtitle in enumerate(subtitles):
                text = subtitle.get('text', '')
                start = subtitle.get('start', 0)
                end = subtitle.get('end', start + 3)
                
                if not text or end <= start:
                    continue
                
                # 创建字幕剪辑
                subtitle_clip = TextClip(
                    text,
                    fontsize=config.subtitle_fontsize,
                    font=config.subtitle_font,
                    color=config.subtitle_color,
                    bg_color=config.subtitle_bg_color,
                    size=(video_clip.w * 0.9, None),  # 宽度为视频宽度的90%
                    method='caption'
                )
                
                # 设置位置
                position = self._get_subtitle_position(config.subtitle_position, video_clip, subtitle_clip)
                
                # 设置时长和位置
                subtitle_clip = subtitle_clip.set_start(start).set_end(end).set_position(position)
                
                subtitle_clips.append(subtitle_clip)
            
            if subtitle_clips:
                # 合成视频和字幕
                video_clip = CompositeVideoClip([video_clip] + subtitle_clips)
            
            return video_clip
            
        except Exception as e:
            logger.warning(f"添加字幕失败: {e}")
            return video_clip
    
    def _get_subtitle_position(self, position: str, video_clip, subtitle_clip) -> Tuple[str, int]:
        """获取字幕位置"""
        video_width, video_height = video_clip.size
        subtitle_width, subtitle_height = subtitle_clip.size
        
        if position == "top":
            return ('center', video_height * 0.1)  # 顶部10%位置
        elif position == "middle":
            return ('center', (video_height - subtitle_height) / 2)
        elif position == "bottom":
            return ('center', video_height * 0.85)  # 底部15%位置
        else:
            return ('center', video_height * 0.85)  # 默认底部
    
    def _add_watermark(self, video_clip, config: VideoEditConfig):
        """添加水印"""
        try:
            # 创建文字水印
            watermark = TextClip(
                config.watermark_text,
                fontsize=20,
                color='white',
                bg_color='rgba(0,0,0,0.3)',
                size=(100, 30)
            )
            
            # 设置水印位置（右下角）
            watermark = watermark.set_position(('right', 'bottom')).set_duration(video_clip.duration)
            
            # 合成水印
            video_clip = CompositeVideoClip([video_clip, watermark])
            
            return video_clip
            
        except Exception as e:
            logger.warning(f"添加水印失败: {e}")
            return video_clip
    
    def _adjust_resolution(self, video_clip):
        """调整分辨率"""
        target_width, target_height = VIDEO_CONFIG["target_resolution"]
        current_width, current_height = video_clip.size
        
        # 计算缩放比例
        width_ratio = target_width / current_width
        height_ratio = target_height / current_height
        scale_ratio = min(width_ratio, height_ratio)
        
        if scale_ratio != 1.0:
            # 缩放视频
            new_width = int(current_width * scale_ratio)
            new_height = int(current_height * scale_ratio)
            
            video_clip = resize(video_clip, (new_width, new_height))
            
            # 如果需要，添加黑边
            if new_width < target_width or new_height < target_height:
                video_clip = self._add_black_borders(video_clip, target_width, target_height)
        
        return video_clip
    
    def _add_black_borders(self, video_clip, target_width: int, target_height: int):
        """添加黑边"""
        current_width, current_height = video_clip.size
        
        # 计算黑边大小
        border_left = (target_width - current_width) // 2
        border_right = target_width - current_width - border_left
        border_top = (target_height - current_height) // 2
        border_bottom = target_height - current_height - border_top
        
        # 创建黑边剪辑
        black_clip = ColorClip(
            size=(target_width, target_height),
            color=(0, 0, 0),
            duration=video_clip.duration
        )
        
        # 将视频放在黑边中间
        video_clip = video_clip.set_position((border_left, border_top))
        
        # 合成视频和黑边
        final_clip = CompositeVideoClip([black_clip, video_clip])
        
        return final_clip
    
    def _get_output_params(self, config: VideoEditConfig) -> Dict:
        """获取输出参数"""
        quality_settings = {
            'low': {'bitrate': '1000k', 'preset': 'ultrafast'},
            'medium': {'bitrate': '2500k', 'preset': 'fast'},
            'high': {'bitrate': '5000k', 'preset': 'medium'},
            'veryhigh': {'bitrate': '8000k', 'preset': 'slow'}
        }
        
        settings = quality_settings.get(config.quality, quality_settings['high'])
        
        return {
            'bitrate': settings['bitrate'],
            'preset': settings['preset'],
            'threads': 4,
            'ffmpeg_params': ['-movflags', '+faststart']  # 优化网络播放
        }
    
    def _create_temp_file(self, suffix: str = ".mp4") -> str:
        """创建临时文件"""
        temp_file = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
        temp_path = temp_file.name
        temp_file.close()
        
        self.temp_files.append(temp_path)
        return temp_path
    
    def _cleanup_temp_files(self):
        """清理临时文件"""
        for temp_file in self.temp_files:
            try:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
            except Exception as e:
                logger.warning(f"清理临时文件失败 {temp_file}: {e}")
        
        self.temp_files.clear()
    
    def merge_videos(
        self,
        video_paths: List[str],
        output_path: str,
        transition_duration: float = 0.5
    ) -> Dict:
        """
        合并多个视频
        
        Args:
            video_paths: 视频路径列表
            output_path: 输出路径
            transition_duration: 转场时长（秒）
            
        Returns:
            Dict: 合并结果
        """
        try:
            logger.info(f"开始合并{len(video_paths)}个视频")
            
            clips = []
            for i, video_path in enumerate(video_paths):
                logger.debug(f"加载视频 {i+1}/{len(video_paths)}: {video_path}")
                
                clip = VideoFileClip(video_path)
                
                # 调整分辨率一致
                if clips:
                    clip = resize(clip, clips[0].size)
                
                clips.append(clip)
            
            # 合并视频
            if transition_duration > 0 and len(clips) > 1:
                final_clip = concatenate_videoclips(clips, method="compose", padding=transition_duration)
            else:
                final_clip = concatenate_videoclips(clips)
            
            # 写入输出文件
            final_clip.write_videofile(
                output_path,
                codec='libx264',
                audio_codec='aac',
                bitrate='5000k'
            )
            
            # 关闭所有剪辑
            for clip in clips:
                clip.close()
            final_clip.close()
            
            result = {
                'success': True,
                'output_path': output_path,
                'total_videos': len(video_paths),
                'total_duration': final_clip.duration,
                'file_size': os.path.getsize(output_path) if os.path.exists(output_path) else 0
            }
            
            logger.success(f"视频合并完成: {output_path}")
            
            return result
            
        except Exception as e:
            logger.error(f"视频合并失败: {e}")
            raise
    
    def extract_frames(
        self,
        video_path: str,
        output_dir: str,
        frame_rate: float = 1.0
    ) -> Dict:
        """
        提取视频帧
        
        Args:
            video_path: 视频路径
            output_dir: 输出目录
            frame_rate: 每秒提取帧数
            
        Returns:
            Dict: 提取结果
        """
        try:
            logger.info(f"开始提取视频帧: {video_path}")
            
            # 创建输出目录
            os.makedirs(output_dir, exist_ok=True)
            
            clip = VideoFileClip(video_path)
            fps = clip.fps
            interval = int(fps / frame_rate) if frame_rate > 0 else 1
            
            frame_count = 0
            saved_count = 0
            
            for i, frame in enumerate(clip.iter_frames()):
                if i % interval == 0:
                    # 保存帧
                    frame_path = os.path.join(output_dir, f"frame_{saved_count:06d}.jpg")
                    import imageio
                    imageio.imwrite(frame_path, frame)
                    
                    saved_count += 1
                    if saved_count % 10 == 0:
                        logger.debug(f"已保存{saved_count}帧")
                
                frame_count += 1
            
            clip.close()
            
            result = {
                'success': True,
                'output_dir': output_dir,
                'total_frames': frame_count,
                'saved_frames': saved_count,
                'frame_rate': frame_rate
            }
            
            logger.success(f"视频帧提取完成，保存了{saved_count}帧到{output_dir}")
            
            return result
            
        except Exception as e:
            logger.error(f"视频帧提取失败: {e}")
            raise


# 单例模式
_editor_instance = None

def get_editor() -> VideoEditor:
