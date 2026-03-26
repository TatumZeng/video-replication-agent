"""
视频复刻协调器
整合所有模块，完成完整的视频复刻流程
"""

import os
import time
from pathlib import Path
from typing import Dict, Optional
from dataclasses import dataclass

from loguru import logger

from .video_downloader import get_downloader
from .video_analyzer import get_analyzer
from .text_rewriter import get_rewriter, RewriteConfig, RewriteStyle
from .face_swapper import get_swapper, FaceSwapConfig
from .video_editor import get_editor, VideoEditConfig
from config import OUTPUT_DIR, TEMP_DIR


@dataclass
class ReplicationConfig:
    """复刻配置"""
    # 下载配置
    download_video: bool = True
    
    # 分析配置
    analyze_video: bool = True
    
    # 文案重写配置
    rewrite_text: bool = True
    rewrite_style: RewriteStyle = RewriteStyle.CASUAL
    
    # 人脸替换配置
    swap_faces: bool = True
    face_swap_config: Optional[FaceSwapConfig] = None
    
    # 视频编辑配置
    edit_video: bool = True
    video_edit_config: Optional[VideoEditConfig] = None
    
    # 输出配置
    output_format: str = "mp4"
    keep_temp_files: bool = False


class VideoReplicator:
    """视频复刻器"""
    
    def __init__(self):
        self.downloader = get_downloader()
        self.analyzer = get_analyzer()
        self.rewriter = get_rewriter(use_local_model=True)
        self.swapper = get_swapper()
        self.editor = get_editor()
        
        # 创建输出目录
        OUTPUT_DIR.mkdir(exist_ok=True)
        TEMP_DIR.mkdir(exist_ok=True)
    
    def replicate(
        self,
        video_url: str,
        user_image: str,
        output_path: Optional[str] = None,
        config: Optional[ReplicationConfig] = None
    ) -> Dict:
        """
        复刻视频
        
        Args:
            video_url: 目标视频链接
            user_image: 用户图片路径
            output_path: 输出视频路径（可选）
            config: 复刻配置
            
        Returns:
            Dict: 复刻结果
        """
        if config is None:
            config = ReplicationConfig()
        
        start_time = time.time()
        
        try:
            logger.info("=" * 60)
            logger.info("开始视频复刻流程")
            logger.info(f"目标视频: {video_url}")
            logger.info(f"用户图片: {user_image}")
            logger.info("=" * 60)
            
            # 步骤1: 下载视频
            if config.download_video:
                logger.info("步骤1: 下载视频")
                video_info = self._download_video(video_url)
            else:
                # 使用本地视频文件
                video_info = {
                    'video_path': video_url,
                    'title': Path(video_url).stem,
                    'description': '',
                    'temp_dir': None
                }
            
            # 步骤2: 分析视频
            if config.analyze_video:
                logger.info("步骤2: 分析视频")
                analysis_result = self._analyze_video(video_info['video_path'])
            else:
                analysis_result = {}
            
            # 步骤3: 重写文案
            if config.rewrite_text:
                logger.info("步骤3: 重写文案")
                rewrite_result = self._rewrite_text(
                    analysis_result.get('audio_text', ''),
                    config.rewrite_style
                )
            else:
                rewrite_result = {}
            
            # 步骤4: 替换人脸
            if config.swap_faces:
                logger.info("步骤4: 替换人脸")
                face_swap_result = self._swap_faces(
                    user_image,
                    video_info['video_path'],
                    config.face_swap_config
                )
            else:
                face_swap_result = {'swapped_video_path': video_info['video_path']}
            
            # 步骤5: 编辑视频
            if config.edit_video:
                logger.info("步骤5: 编辑视频")
                final_result = self._edit_video(
                    face_swap_result['swapped_video_path'],
                    output_path,
                    rewrite_result,
                    config.video_edit_config
                )
            else:
                # 直接使用替换后的视频
                if output_path:
                    import shutil
                    shutil.copy2(face_swap_result['swapped_video_path'], output_path)
                    final_result = {'output_path': output_path}
                else:
                    final_result = {'output_path': face_swap_result['swapped_video_path']}
            
            # 步骤6: 清理临时文件
            if not config.keep_temp_files:
                logger.info("步骤6: 清理临时文件")
                self._cleanup_temp_files(video_info.get('temp_dir'))
            
            # 计算处理时间
            processing_time = time.time() - start_time
            
            # 生成最终结果
            result = {
                'success': True,
                'output_path': final_result['output_path'],
                'processing_time': processing_time,
                'video_info': {
                    'original_title': video_info.get('title', ''),
                    'original_duration': analysis_result.get('video_info', {}).get('duration', 0),
                    'platform': video_info.get('platform', 'unknown')
                },
                'analysis': {
                    'faces_detected': analysis_result.get('frame_analysis', {}).get('face_statistics', {}).get('total_faces_detected', 0),
                    'audio_text_length': len(analysis_result.get('audio_text', ''))
                },
                'rewrite': {
                    'original_text': rewrite_result.get('original_text', ''),
                    'rewritten_text': rewrite_result.get('rewritten_text', ''),
                    'style': config.rewrite_style.value
                },
                'file_info': {
                    'size': os.path.getsize(final_result['output_path']) if os.path.exists(final_result['output_path']) else 0,
                    'format': config.output_format
                }
            }
            
            logger.success("=" * 60)
            logger.success("视频复刻完成!")
            logger.success(f"输出文件: {result['output_path']}")
            logger.success(f"处理时间: {processing_time:.2f}秒")
            logger.success("=" * 60)
            
            return result
            
        except Exception as e:
            logger.error("视频复刻失败!")
            logger.error(f"错误信息: {e}")
            
            # 清理临时文件
            self._cleanup_temp_files(None)
            
            return {
                'success': False,
                'error': str(e),
                'processing_time': time.time() - start_time
            }
    
    def _download_video(self, video_url: str) -> Dict:
        """下载视频"""
        try:
            video_info = self.downloader.download(video_url)
            return video_info
        except Exception as e:
            logger.error(f"视频下载失败: {e}")
            raise
    
    def _analyze_video(self, video_path: str) -> Dict:
        """分析视频"""
        try:
            # 初始化分析器
            self.analyzer.initialize_face_detection()
            
            # 分析视频
            analysis_result = self.analyzer.analyze(video_path)
            return analysis_result
        except Exception as e:
            logger.error(f"视频分析失败: {e}")
            raise
    
    def _rewrite_text(self, original_text: str, style: RewriteStyle) -> Dict:
        """重写文案"""
        try:
            if not original_text or len(original_text.strip()) < 10:
                logger.warning("原始文案太短或为空，跳过重写")
                return {
                    'original_text': original_text,
                    'rewritten_text': original_text,
                    'keywords': []
                }
            
            # 创建重写配置
            rewrite_config = RewriteConfig(style=style)
            
            # 重写文案
            rewrite_result = self.rewriter.rewrite(original_text, rewrite_config)
            return rewrite_result
        except Exception as e:
            logger.error(f"文案重写失败: {e}")
            # 返回原始文本
            return {
                'original_text': original_text,
                'rewritten_text': original_text,
                'keywords': [],
                'error': str(e)
            }
    
    def _swap_faces(
        self,
        user_image: str,
        video_path: str,
        swap_config: Optional[FaceSwapConfig]
    ) -> Dict:
        """替换人脸"""
        try:
            # 初始化人脸替换器
            self.swapper.initialize()
            
            # 创建输出路径
            output_filename = f"swapped_{Path(video_path).stem}.mp4"
            output_path = TEMP_DIR / output_filename
            
            # 设置默认配置
            if swap_config is None:
                swap_config = FaceSwapConfig()
            
            # 替换人脸
            result = self.swapper.swap_faces_in_video(
                source_image_path=user_image,
                target_video_path=video_path,
                output_video_path=str(output_path),
                config=swap_config
            )
            
            return {
                'swapped_video_path': str(output_path),
                'processed_frames': result.get('processed_frames', 0),
                'total_frames': result.get('total_frames', 0)
            }
            
        except Exception as e:
            logger.error(f"人脸替换失败: {e}")
            # 返回原始视频路径
            return {
                'swapped_video_path': video_path,
                'error': str(e)
            }
    
    def _edit_video(
        self,
        video_path: str,
        output_path: Optional[str],
        rewrite_result: Dict,
        edit_config: Optional[VideoEditConfig]
    ) -> Dict:
        """编辑视频"""
        try:
            # 创建输出路径
            if output_path is None:
                output_filename = f"replicated_{Path(video_path).stem}.mp4"
                output_path = OUTPUT_DIR / output_filename
            else:
                output_path = Path(output_path)
            
            # 设置默认配置
            if edit_config is None:
                edit_config = VideoEditConfig()
            
            # 准备字幕
            subtitles = []
            rewritten_text = rewrite_result.get('rewritten_text', '')
            
            if rewritten_text and edit_config.add_subtitles:
                # 简单的字幕分割：每10个字为一个字幕片段
                words = list(rewritten_text)
                chunk_size = 10
                
                for i in range(0, len(words), chunk_size):
                    chunk = ''.join(words[i:i + chunk_size])
                    if chunk.strip():
                        # 每个字幕显示3秒
                        start_time = i / chunk_size * 3
                        subtitles.append({
                            'text': chunk,
                            'start': start_time,
                            'end': start_time + 3
                        })
            
            # 编辑视频
            result = self.editor.edit_video(
                video_path=str(video_path),
                output_path=str(output_path),
                subtitles=subtitles,
                config=edit_config
            )
            
            return result
            
        except Exception as e:
            logger.error(f"视频编辑失败: {e}")
            raise
    
    def _cleanup_temp_files(self, temp_dir: Optional[str]):
        """清理临时文件"""
        try:
            # 清理下载器的临时目录
            if temp_dir and os.path.exists(temp_dir):
                import shutil
                shutil.rmtree(temp_dir)
                logger.debug(f"已清理临时目录: {temp_dir}")
            
            # 清理编辑器临时文件
            self.editor._cleanup_temp_files()
            
        except Exception as e:
            logger.warning(f"清理临时文件失败: {e}")
    
    def batch_replicate(
        self,
        video_urls: list,
        user_images: list,
        output_dir: str,
        config: Optional[ReplicationConfig] = None
    ) -> Dict:
        """
        批量复刻视频
        
        Args:
            video_urls: 视频链接列表
            user_images: 用户图片路径列表
            output_dir: 输出目录
            config: 复刻配置
            
        Returns:
            Dict: 批量处理结果
        """
        try:
            logger.info(f"开始批量处理 {len(video_urls)} 个视频")
            
            results = []
            successful = 0
            failed = 0
            
            # 创建输出目录
            output_path = Path(output_dir)
            output_path.mkdir(exist_ok=True)
            
            for i, (video_url, user_image) in enumerate(zip(video_urls, user_images)):
                logger.info(f"处理第 {i+1}/{len(video_urls)} 个视频")
                
                try:
                    # 为每个视频创建独立的输出路径
                    video_output_path = output_path / f"replicated_{i+1:03d}.mp4"
                    
                    # 复刻视频
                    result = self.replicate(
                        video_url=video_url,
                        user_image=user_image,
                        output_path=str(video_output_path),
                        config=config
                    )
                    
                    if result['success']:
                        successful += 1
                        logger.success(f"第 {i+1} 个视频处理成功")
                    else:
                        failed += 1
                        logger.error(f"第 {i+1} 个视频处理失败: {result.get('error', '未知错误')}")
                    
                    results.append(result)
                    
                except Exception as e:
                    failed += 1
                    logger.error(f"第 {i+1} 个视频处理异常: {e}")
                    results.append({
                        'success': False,
                        'error': str(e),
                        'video_url': video_url,
                        'user_image': user_image
                    })
            
            # 汇总结果
            summary = {
                'total': len(video_urls),
                'successful': successful,
                'failed': failed,
                'success_rate': successful / len(video_urls) if video_urls else 0,
                'results': results
            }
            
            logger.info("=" * 60)
            logger.info("批量处理完成!")
            logger.info(f"总计: {summary['total']} 个视频")
            logger.info(f"成功: {summary['successful']} 个")
            logger.info(f"失败: {summary['failed']} 个")
            logger.info(f"成功率: {summary['success_rate']:.2%}")
            logger.info("=" * 60)
            
            return summary
            
        except Exception as e:
            logger.error(f"批量处理失败: {e}")
            raise


# 单例模式
_replicator_instance = None

def get_replicator() -> VideoReplicator:
    """获取复刻器实例"""
    global _replicator_instance
    if _replicator_instance is None:
        _replicator_instance = VideoReplicator()
    return _replicator_instance


if __name__ == "__main__":
    # 测试代码
    replicator = VideoReplicator()
    
    # 测试配置
    test_config = ReplicationConfig(
        rewrite_style=RewriteStyle.HUMOROUS,
        keep_temp_files=True
    )
    
    # 需要实际的测试数据
    test_url = "https://www.douyin.com/video/123"
    test_image = "test_user.jpg"
    
    if Path(test_image).exists():
        try:
            result = replicator.replicate(
                video_url=test_url,
                user_image=test_image,
                config=test_config
            )
            
            if result['success']:
                print(f"复刻成功: {result['output_path']}")
            else:
                print(f"复刻失败: {result['error']}")
        except Exception as e:
            print(f"测试失败: {e}")
    else:
        print(f"测试图片不存在: {test_image}")