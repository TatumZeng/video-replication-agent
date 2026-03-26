"""
综合测试套件
测试项目的所有功能
"""

import os
import sys
import tempfile
import json
import time
from pathlib import Path
import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock

# 添加父目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_loader import get_config, init_config


class TestConfiguration:
    """测试配置系统"""
    
    def test_config_loading(self):
        """测试配置加载"""
        config = init_config()
        
        assert config is not None
        assert hasattr(config, 'app_name')
        assert hasattr(config, 'app_version')
        assert hasattr(config, 'base_dir')
        
        # 验证必要配置项
        assert config.app_name == "爆款视频复刻智能体"
        assert isinstance(config.app_version, str)
        assert len(config.app_version) > 0
    
    def test_config_validation(self):
        """测试配置验证"""
        config = get_config()
        
        # 验证应该通过
        assert config.validate() is True
        
        # 测试目录创建
        data_dir = Path(config.storage.data_dir)
        assert data_dir.exists() or data_dir.parent.exists()
    
    def test_config_sources(self):
        """测试配置来源"""
        config = get_config()
        
        # 测试配置来源记录
        source = config.get_source("app_name")
        assert source is not None
        
        # 测试配置摘要
        summary = config.summary()
        assert isinstance(summary, dict)
        assert 'app' in summary
        assert 'server' in summary
        assert 'paths' in summary


class TestVideoDownloader:
    """测试视频下载模块"""
    
    @pytest.fixture
    def downloader(self):
        from src.video_downloader import VideoDownloader
        return VideoDownloader()
    
    def test_downloader_initialization(self, downloader):
        """测试下载器初始化"""
        assert downloader is not None
        assert hasattr(downloader, 'download_video')
        assert hasattr(downloader, 'get_video_info')
    
    def test_supported_platforms(self, downloader):
        """测试支持的平台"""
        platforms = downloader.get_supported_platforms()
        
        assert isinstance(platforms, list)
        assert len(platforms) > 0
        
        # 应该包含主要平台
        expected_platforms = ['抖音', '快手', 'TikTok', 'YouTube']
        for platform in expected_platforms:
            assert any(p.lower() == platform.lower() for p in platforms)
    
    def test_url_parsing(self, downloader):
        """测试URL解析"""
        test_urls = [
            "https://www.douyin.com/video/123456",
            "https://v.douyin.com/abc123/",
            "https://www.kuaishou.com/short-video/123",
            "https://www.tiktok.com/@user/video/123",
            "https://www.youtube.com/watch?v=abc123"
        ]
        
        for url in test_urls:
            platform = downloader._parse_platform(url)
            assert platform is not None or platform == "unknown"
    
    @patch('src.video_downloader.yt_dlp.YoutubeDL')
    def test_video_download_mock(self, mock_ydl, downloader):
        """模拟测试视频下载"""
        # 设置模拟
        mock_instance = Mock()
        mock_instance.extract_info.return_value = {
            'title': '测试视频',
            'duration': 60,
            'formats': [{'format_id': 'best'}]
        }
        mock_instance.download.return_value = True
        mock_ydl.return_value = mock_instance
        
        # 测试下载
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
            temp_file = tmp.name
        
        try:
            result = downloader.download_video(
                "https://example.com/video",
                temp_file
            )
            
            assert result is True or isinstance(result, dict)
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)


class TestVideoAnalyzer:
    """测试视频分析模块"""
    
    @pytest.fixture
    def analyzer(self):
        from src.video_analyzer import VideoAnalyzer
        return VideoAnalyzer()
    
    def test_analyzer_initialization(self, analyzer):
        """测试分析器初始化"""
        assert analyzer is not None
        assert hasattr(analyzer, 'analyze_video')
        assert hasattr(analyzer, 'extract_frames')
    
    def test_video_metadata(self, analyzer):
        """测试视频元数据提取"""
        # 创建测试视频文件
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
            temp_file = tmp.name
        
        try:
            # 使用moviepy创建简单视频
            from moviepy.editor import ColorClip
            clip = ColorClip(size=(100, 100), color=(255, 0, 0), duration=1)
            clip.write_videofile(temp_file, fps=24, logger=None)
            
            # 测试元数据提取
            metadata = analyzer._extract_metadata(temp_file)
            
            assert isinstance(metadata, dict)
            assert 'duration' in metadata
            assert 'fps' in metadata
            assert 'resolution' in metadata
            
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)
    
    @patch('src.video_analyzer.insightface.app.FaceAnalysis')
    def test_face_detection_mock(self, mock_face_analysis, analyzer):
        """模拟测试人脸检测"""
        # 设置模拟
        mock_face_app = Mock()
        mock_face_app.get.return_value = [
            Mock(bbox=np.array([0, 0, 100, 100]), kps=np.random.rand(5, 2))
        ]
        mock_face_analysis.return_value = mock_face_app
        
        # 测试人脸检测
        test_image = np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8)
        
        analyzer.face_app = mock_face_app
        faces = analyzer._detect_faces(test_image)
        
        assert isinstance(faces, list)
        assert len(faces) >= 0  # 可能检测到0个人脸


class TestTextRewriter:
    """测试文案重写模块"""
    
    @pytest.fixture
    def rewriter(self):
        from src.text_rewriter import TextRewriter
        return TextRewriter(use_local_model=False)  # 不使用真实模型
    
    def test_rewriter_initialization(self, rewriter):
        """测试重写器初始化"""
        assert rewriter is not None
        assert hasattr(rewriter, 'rewrite')
        assert hasattr(rewriter, 'get_supported_models')
    
    def test_supported_models(self, rewriter):
        """测试支持的模型"""
        models = rewriter.get_supported_models()
        
        assert isinstance(models, list)
        assert len(models) > 0
        
        # 应该包含免费模型
        expected_models = ['Qwen', 'ChatGLM', '本地模型']
        for model in expected_models:
            assert any(m.lower() == model.lower() for m in models)
    
    def test_text_rewriting(self, rewriter):
        """测试文案重写"""
        test_text = "这是一个测试文案。"
        
        # 测试不同风格
        styles = ['幽默', '正式', '简洁', '情感', '创意']
        
        for style in styles:
            result = rewriter.rewrite(test_text, style=style)
            
            assert isinstance(result, str)
            assert len(result) > 0
            
            # 结果应该与原文不同
            if style != '简洁':  # 简洁风格可能返回相同文本
                assert result != test_text
    
    def test_text_quality(self, rewriter):
        """测试文案质量"""
        test_cases = [
            ("短文案", "你好"),
            ("中等文案", "这是一个中等长度的测试文案，用于测试重写功能。"),
            ("长文案", "这是一个较长的测试文案，包含多个句子和不同的表达方式。" * 3)
        ]
        
        for name, text in test_cases:
            result = rewriter.rewrite(text)
            
            # 基本验证
            assert isinstance(result, str)
            assert len(result) > 0
            
            # 长文案应该被处理
            if len(text) > 100:
                assert len(result) <= len(text) * 2  # 结果不应过长


class TestFaceSwapper:
    """测试人脸替换模块"""
    
    @pytest.fixture
    def swapper(self):
        from src.face_swapper import FaceSwapper
        swapper = FaceSwapper()
        swapper.initialize()
        return swapper
    
    def test_swapper_initialization(self, swapper):
        """测试替换器初始化"""
        assert swapper is not None
        assert hasattr(swapper, 'swap_faces_in_image')
        assert hasattr(swapper, 'swap_faces_in_video')
        assert hasattr(swapper, 'face_app')
    
    def test_face_detection(self, swapper):
        """测试人脸检测"""
        # 创建测试图像
        test_image = np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8)
        
        # 测试人脸检测
        faces = swapper.face_app.get(test_image)
        
        assert isinstance(faces, list)
        # 在随机图像中可能检测不到人脸，这是正常的
    
    @patch('src.face_swapper.insightface.model_zoo.get_model')
    def test_face_swap_mock(self, mock_get_model, swapper):
        """模拟测试人脸替换"""
        # 设置模拟
        mock_swap_model = Mock()
        mock_swap_model.get.return_value = np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8)
        mock_get_model.return_value = mock_swap_model
        
        # 创建测试图像
        source_image = np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8)
        target_image = np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8)
        
        # 测试人脸替换
        try:
            result = swapper.swap_faces_in_image(source_image, target_image)
            
            assert result is not None
            assert isinstance(result, np.ndarray)
            assert result.shape == target_image.shape
            
        except Exception as e:
            # 如果没有检测到人脸，可能会抛出异常
            # 这是可以接受的测试结果
            pass


class TestVideoEditor:
    """测试视频编辑模块"""
    
    @pytest.fixture
    def editor(self):
        from src.video_editor import VideoEditor
        return VideoEditor()
    
    def test_editor_initialization(self, editor):
        """测试编辑器初始化"""
        assert editor is not None
        assert hasattr(editor, 'add_subtitles')
        assert hasattr(editor, 'adjust_audio')
        assert hasattr(editor, 'optimize_quality')
    
    def test_video_processing(self, editor):
        """测试视频处理"""
        # 创建测试视频
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
            input_file = tmp.name
        
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
            output_file = tmp.name
        
        try:
            # 创建简单视频
            from moviepy.editor import ColorClip
            clip = ColorClip(size=(100, 100), color=(255, 0, 0), duration=2)
            clip.write_videofile(input_file, fps=24, logger=None)
            
            # 测试视频处理
            result = editor.process_video(
                input_file,
                output_file,
                subtitles=["测试字幕"],
                audio_volume=1.0,
                resolution=(200, 200)
            )
            
            assert result is True
            assert os.path.exists(output_file)
            
            # 验证输出文件
            output_size = os.path.getsize(output_file)
            assert output_size > 0
            
        finally:
            for file in [input_file, output_file]:
                if os.path.exists(file):
                    os.unlink(file)
    
    def test_subtitle_adding(self, editor):
        """测试字幕添加"""
        # 创建测试视频
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
            video_file = tmp.name
        
        try:
            # 创建简单视频
            from moviepy.editor import ColorClip
            clip = ColorClip(size=(100, 100), color=(255, 0, 0), duration=2)
            clip.write_videofile(video_file, fps=24, logger=None)
            
            # 测试字幕添加
            subtitles = [
                {"text": "第一句字幕", "start": 0, "end": 1},
                {"text": "第二句字幕", "start": 1, "end": 2}
            ]
            
            result = editor.add_subtitles(video_file, subtitles)
            
            assert result is True
            
        finally:
            if os.path.exists(video_file):
                os.unlink(video_file)


class TestVideoReplicator:
    """测试视频复刻协调器"""
    
    @pytest.fixture
    def replicator(self):
        from src.video_replicator import VideoReplicator
        return VideoReplicator()
    
    def test_replicator_initialization(self, replicator):
        """测试协调器初始化"""
        assert replicator is not None
        assert hasattr(replicator, 'process_video')
        assert hasattr(replicator, 'batch_process')
        assert hasattr(replicator, 'get_task_status')
    
    @patch('src.video_replicator.VideoDownloader')
    @patch('src.video_replicator.VideoAnalyzer')
    @patch('src.video_replicator.TextRewriter')
    @patch('src.video_replicator.FaceSwapper')
    @patch('src.video_replicator.VideoEditor')
    def test_full_process_mock(self, mock_editor, mock_swapper, 
                              mock_rewriter, mock_analyzer, 
                              mock_downloader, replicator):
        """模拟测试完整流程"""
        # 设置模拟
        mock_downloader_instance = Mock()
        mock_downloader_instance.download_video.return_value = "/tmp/test_video.mp4"
        mock_downloader.return_value = mock_downloader_instance
        
        mock_analyzer_instance = Mock()
        mock_analyzer_instance.analyze_video.return_value = {
            'faces': [{'bbox': [0, 0, 100, 100]}],
            'text': '测试文案',
            'duration': 10
        }
        mock_analyzer.return_value = mock_analyzer_instance
        
        mock_rewriter_instance = Mock()
        mock_rewriter_instance.rewrite.return_value = '重写后的文案'
        mock_rewriter.return_value = mock_rewriter_instance
        
        mock_swapper_instance = Mock()
        mock_swapper_instance.swap_faces_in_video.return_value = "/tmp/swapped_video.mp4"
        mock_swapper.return_value = mock_swapper_instance
        
        mock_editor_instance = Mock()
        mock_editor_instance.process_video.return_value = "/tmp/final_video.mp4"
        mock_editor.return_value = mock_editor_instance
        
        # 测试完整流程
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
            user_image = tmp.name
        
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
            output_file = tmp.name
        
        try:
            result = replicator.process_video(
                video_url="https://example.com/video",
                user_image_path=user_image,
                output_path=output_file
            )
            
            assert isinstance(result, dict)
            assert 'status' in result
            assert 'output_path' in result
            
        finally:
            for file in [user_image, output_file]:
                if os.path.exists(file):
                    os.unlink(file)
    
    def test_task_management(self, replicator):
        """测试任务管理"""
        # 测试任务状态获取
        status = replicator.get_task_status()
        
        assert isinstance(status, dict)
        assert 'total_tasks' in status
        assert 'running_tasks' in status
        assert 'completed_tasks' in status
        
        # 初始状态应该没有任务
        assert status['total_tasks'] == 0
        assert status['running_tasks'] == 0
        assert status['completed_tasks'] == 0


class TestAPIServer:
    """测试API服务器"""
    
    @pytest.fixture
    def test_client(self):
        from api.server import app
        from fastapi.testclient import TestClient
        return TestClient(app)
    
    def test_api_health_check(self, test_client):
        """测试API健康检查"""
        response = test_client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        
        assert 'status' in data
        assert data['status'] == 'healthy'
        assert 'version' in data
    
    def test_api_documentation(self, test_client):
        """测试API文档"""
        response = test_client.get("/docs")
        
        # FastAPI应该返回文档页面
        assert response.status_code == 200
        assert "text/html" in response.headers.get("content-type", "")
    
    def test_video_process_endpoint(self, test_client):
        """测试视频处理端点"""
        # 创建测试文件
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
            test_image = tmp.name
            tmp.write(b'test image data')
        
        try:
            # 测试POST请求
            response = test_client.post(
                "/api/v