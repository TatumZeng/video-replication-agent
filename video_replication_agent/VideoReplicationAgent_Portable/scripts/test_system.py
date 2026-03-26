"""
系统测试和验证脚本
"""

import os
import sys
import time
import json
import tempfile
from pathlib import Path
import argparse
from typing import Dict, List, Optional, Tuple

from loguru import logger

# 添加父目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_loader import get_config


class SystemTester:
    """系统测试器"""
    
    def __init__(self):
        self.config = get_config()
        self.test_results = {}
        self.start_time = time.time()
        
    def run_all_tests(self) -> bool:
        """运行所有测试"""
        logger.info("开始系统测试...")
        
        tests = [
            ("环境检查", self.test_environment),
            ("依赖检查", self.test_dependencies),
            ("配置检查", self.test_configuration),
            ("模型检查", self.test_models),
            ("视频下载测试", self.test_video_download),
            ("人脸检测测试", self.test_face_detection),
            ("文案重写测试", self.test_text_rewriting),
            ("视频处理测试", self.test_video_processing),
            ("API服务测试", self.test_api_service),
            ("性能基准测试", self.test_performance),
            ("内存使用测试", self.test_memory_usage),
            ("磁盘空间测试", self.test_disk_space)
        ]
        
        total_tests = len(tests)
        passed_tests = 0
        
        print("\n" + "=" * 60)
        print("爆款视频复刻智能体 - 系统测试")
        print("=" * 60)
        
        for i, (test_name, test_func) in enumerate(tests, 1):
            print(f"\n[{i}/{total_tests}] {test_name}...")
            
            try:
                result = test_func()
                self.test_results[test_name] = result
                
                if result.get("status") == "PASS":
                    print(f"  ✓ {test_name}: 通过")
                    passed_tests += 1
                else:
                    print(f"  ✗ {test_name}: 失败 - {result.get('message', '未知错误')}")
                    
            except Exception as e:
                print(f"  ✗ {test_name}: 异常 - {e}")
                self.test_results[test_name] = {
                    "status": "ERROR",
                    "message": str(e)
                }
        
        # 计算测试结果
        elapsed_time = time.time() - self.start_time
        success_rate = passed_tests / total_tests if total_tests > 0 else 0
        
        print("\n" + "=" * 60)
        print("测试完成")
        print("=" * 60)
        
        print(f"\n测试统计:")
        print(f"  总测试数: {total_tests}")
        print(f"  通过数: {passed_tests}")
        print(f"  失败数: {total_tests - passed_tests}")
        print(f"  成功率: {success_rate:.1%}")
        print(f"  耗时: {elapsed_time:.1f}秒")
        
        # 生成测试报告
        report = self.generate_test_report()
        
        print(f"\n详细报告已保存到: {report['report_file']}")
        
        if success_rate >= 0.8:
            print("\n🎉 系统测试通过！系统可以正常运行。")
            return True
        else:
            print("\n⚠️ 系统测试未完全通过，请检查失败的项目。")
            return False
    
    def test_environment(self) -> Dict:
        """测试环境"""
        result = {
            "status": "PASS",
            "checks": []
        }
        
        try:
            import platform
            
            # Python版本
            python_version = platform.python_version()
            result["checks"].append({
                "check": "Python版本",
                "value": python_version,
                "status": "PASS" if sys.version_info >= (3, 8) else "FAIL",
                "requirement": ">= 3.8"
            })
            
            # 操作系统
            os_name = platform.system()
            result["checks"].append({
                "check": "操作系统",
                "value": os_name,
                "status": "PASS",
                "requirement": "Windows/Linux/macOS"
            })
            
            # 工作目录
            cwd = os.getcwd()
            result["checks"].append({
                "check": "工作目录",
                "value": cwd,
                "status": "PASS",
                "requirement": "可写目录"
            })
            
            # 检查失败项
            failed_checks = [c for c in result["checks"] if c["status"] == "FAIL"]
            if failed_checks:
                result["status"] = "FAIL"
                result["message"] = f"{len(failed_checks)} 项环境检查失败"
            
            return result
            
        except Exception as e:
            return {
                "status": "ERROR",
                "message": str(e)
            }
    
    def test_dependencies(self) -> Dict:
        """测试依赖"""
        result = {
            "status": "PASS",
            "checks": []
        }
        
        dependencies = [
            ("torch", "深度学习框架"),
            ("torchvision", "计算机视觉"),
            ("opencv-python", "OpenCV"),
            ("moviepy", "视频编辑"),
            ("yt-dlp", "视频下载"),
            ("insightface", "人脸识别"),
            ("onnxruntime", "模型推理"),
            ("transformers", "自然语言处理"),
            ("PyQt6", "图形界面"),
            ("fastapi", "Web框架"),
            ("uvicorn", "ASGI服务器"),
            ("loguru", "日志记录"),
            ("psutil", "系统监控")
        ]
        
        try:
            import importlib
            
            for package_name, description in dependencies:
                try:
                    importlib.import_module(package_name.replace('-', '_'))
                    result["checks"].append({
                        "check": description,
                        "package": package_name,
                        "status": "PASS"
                    })
                except ImportError:
                    result["checks"].append({
                        "check": description,
                        "package": package_name,
                        "status": "FAIL"
                    })
            
            # 检查失败项
            failed_checks = [c for c in result["checks"] if c["status"] == "FAIL"]
            if failed_checks:
                result["status"] = "FAIL"
                result["message"] = f"缺少 {len(failed_checks)} 个依赖包"
                result["missing_packages"] = [c["package"] for c in failed_checks]
            
            return result
            
        except Exception as e:
            return {
                "status": "ERROR",
                "message": str(e)
            }
    
    def test_configuration(self) -> Dict:
        """测试配置"""
        result = {
            "status": "PASS",
            "checks": []
        }
        
        try:
            # 检查配置实例
            config = self.config
            
            result["checks"].append({
                "check": "配置加载",
                "value": "成功",
                "status": "PASS"
            })
            
            # 检查必要配置项
            required_configs = [
                ("app_name", "应用名称"),
                ("app_version", "应用版本"),
                ("base_dir", "基础目录"),
                ("storage.data_dir", "数据目录"),
                ("storage.models_dir", "模型目录")
            ]
            
            for config_path, description in required_configs:
                try:
                    # 获取配置值
                    value = config
                    for part in config_path.split('.'):
                        value = getattr(value, part)
                    
                    result["checks"].append({
                        "check": description,
                        "value": str(value),
                        "status": "PASS"
                    })
                except AttributeError:
                    result["checks"].append({
                        "check": description,
                        "value": "未设置",
                        "status": "FAIL"
                    })
            
            # 验证配置
            if config.validate():
                result["checks"].append({
                    "check": "配置验证",
                    "value": "通过",
                    "status": "PASS"
                })
            else:
                result["checks"].append({
                    "check": "配置验证",
                    "value": "失败",
                    "status": "FAIL"
                })
            
            # 检查失败项
            failed_checks = [c for c in result["checks"] if c["status"] == "FAIL"]
            if failed_checks:
                result["status"] = "FAIL"
                result["message"] = f"{len(failed_checks)} 项配置检查失败"
            
            return result
            
        except Exception as e:
            return {
                "status": "ERROR",
                "message": str(e)
            }
    
    def test_models(self) -> Dict:
        """测试模型"""
        result = {
            "status": "PASS",
            "checks": []
        }
        
        try:
            # 检查模型文件
            models_to_check = [
                ("人脸检测模型", self.config.models.face_detection["model_path"]),
                ("人脸替换模型", self.config.models.face_swap["model_path"])
            ]
            
            for model_name, model_path in models_to_check:
                path = Path(model_path)
                if path.exists():
                    size_mb = path.stat().st_size / (1024 * 1024)
                    result["checks"].append({
                        "check": model_name,
                        "path": str(path),
                        "size_mb": f"{size_mb:.1f}",
                        "status": "PASS"
                    })
                else:
                    result["checks"].append({
                        "check": model_name,
                        "path": str(path),
                        "status": "FAIL"
                    })
            
            # 测试模型加载
            try:
                import insightface
                
                # 测试人脸检测模型
                face_app = insightface.app.FaceAnalysis(
                    name=self.config.models.face_detection["model_name"],
                    providers=[self.config.models.face_detection["provider"]]
                )
                face_app.prepare(ctx_id=0)
                
                result["checks"].append({
                    "check": "模型加载",
                    "value": "成功",
                    "status": "PASS"
                })
                
            except Exception as e:
                result["checks"].append({
                    "check": "模型加载",
                    "value": f"失败: {e}",
                    "status": "FAIL"
                })
            
            # 检查失败项
            failed_checks = [c for c in result["checks"] if c["status"] == "FAIL"]
            if failed_checks:
                result["status"] = "FAIL"
                result["message"] = f"{len(failed_checks)} 项模型检查失败"
            
            return result
            
        except Exception as e:
            return {
                "status": "ERROR",
                "message": str(e)
            }
    
    def test_video_download(self) -> Dict:
        """测试视频下载"""
        result = {
            "status": "SKIP",  # 默认跳过，需要网络
            "checks": []
        }
        
        # 检查网络连接
        if not self._check_network():
            result["message"] = "网络不可用，跳过视频下载测试"
            return result
        
        try:
            from src.video_downloader import VideoDownloader
            
            downloader = VideoDownloader()
            
            # 测试下载器初始化
            result["checks"].append({
                "check": "下载器初始化",
                "value": "成功",
                "status": "PASS"
            })
            
            # 测试支持的平台
            supported_platforms = downloader.get_supported_platforms()
            result["checks"].append({
                "check": "支持平台",
                "value": ", ".join(supported_platforms),
                "status": "PASS"
            })
            
            result["status"] = "PASS"
            return result
            
        except Exception as e:
            return {
                "status": "ERROR",
                "message": str(e)
            }
    
    def test_face_detection(self) -> Dict:
        """测试人脸检测"""
        result = {
            "status": "PASS",
            "checks": []
        }
        
        try:
            import cv2
            import numpy as np
            
            # 创建测试图像
            test_image = np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8)
            
            # 测试OpenCV
            gray = cv2.cvtColor(test_image, cv2.COLOR_BGR2GRAY)
            result["checks"].append({
                "check": "OpenCV图像处理",
                "value": "成功",
                "status": "PASS"
            })
            
            # 测试人脸检测（如果模型可用）
            try:
                from src.face_swapper import FaceSwapper
                swapper = FaceSwapper()
                swapper.initialize()
                
                faces = swapper.face_app.get(test_image)
                result["checks"].append({
                    "check": "人脸检测",
                    "value": f"检测到 {len(faces)} 个人脸",
                    "status": "PASS"
                })
                
            except Exception as e:
                result["checks"].append({
                    "check": "人脸检测",
                    "value": f"失败: {e}",
                    "status": "FAIL"
                })
            
            # 检查失败项
            failed_checks = [c for c in result["checks"] if c["status"] == "FAIL"]
            if failed_checks:
                result["status"] = "FAIL"
                result["message"] = f"{len(failed_checks)} 项人脸检测检查失败"
            
            return result
            
        except Exception as e:
            return {
                "status": "ERROR",
                "message": str(e)
            }
    
    def test_text_rewriting(self) -> Dict:
        """测试文案重写"""
        result = {
            "status": "PASS",
            "checks": []
        }
        
        try:
            from src.text_rewriter import TextRewriter
            
            rewriter = TextRewriter(use_local_model=True)
            
            # 测试初始化
            result["checks"].append({
                "check": "文案重写器初始化",
                "value": "成功",
                "status": "PASS"
            })
            
            # 测试支持的模型
            supported_models = rewriter.get_supported_models()
            result["checks"].append({
                "check": "支持模型",
                "value": ", ".join(supported_models),
                "status": "PASS"
            })
            
            # 测试简单文本处理
            test_text = "这是一个测试文案。"
            try:
                result_text = rewriter.rewrite(test_text)
                result["checks"].append({
                    "check": "文本重写",
                    "value": f"成功: {result_text[:50]}...",
                    "status": "PASS"
                })
            except Exception as e:
                result["checks"].append({
                    "check": "文本重写",
                    "value": f"失败: {e}",
                    "status": "FAIL"
                })
            
            # 检查失败项
            failed_checks = [c for c in result["checks"] if c["status"] == "FAIL"]
            if failed_checks:
                result["status"] = "FAIL"
                result["message"] = f"{len(failed_checks)} 项文案重写检查失败"
            
            return result
            
        except Exception as e:
            return {
                "status": "ERROR",
                "message": str(e)
            }
    
    def test_video_processing(self) -> Dict:
        """测试视频处理"""
        result = {
            "status": "PASS",
            "checks": []
        }
        
        try:
            from moviepy.editor import ColorClip
            
            # 创建测试视频
            with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
                temp_video = tmp.name
            
            try:
                # 创建简单视频
                clip = ColorClip(size=(100, 100), color=(255, 0, 0), duration=1)
                clip.write_videofile(temp_video, fps=24, logger=None)
                
                result["checks"].append({
                    "check": "视频创建",
                    "value": "成功",
                    "status": "PASS"
                })
                
                # 测试视频读取
                from moviepy.editor import VideoFileClip
                with VideoFileClip(temp_video) as test_clip:
                    result["checks"].append({
                        "check": "视频读取",
                        "value": f"成功: {test_clip.w}x{test_clip.h}, {test_clip.fps}FPS",
                        "status": "PASS"
                    })
                
            finally:
                # 清理临时文件
                if os.path.exists(temp_video):
                    os.unlink(temp_video)
            
            return result
            
        except Exception as e:
            return {
                "status": "ERROR",
                "message": str(e)
            }
    
    def test_api_service(self) -> Dict:
        """测试API服务"""
        result = {
            "status": "PASS",
            "checks": []
        }
        
        try:
            from fastapi import FastAPI
            import uvicorn
            
            # 测试FastAPI
            app = FastAPI(title="Test API")
            
            @app.get("/test")
            def test_endpoint():
                return {"status": "ok"}
            
            result["checks"].append({
                "check": "FastAPI框架",
                "value": "可用",
                "status": "PASS"
            })
            
            # 测试API模块导入
            try:
                from api.server import app as main_app
                result["checks"].append({
                    "check": "API模块导入",
                    "value": "成功",
                    "status": "PASS"
                })
            except ImportError:
                result["checks"].append({
                    "check": "API模块导入",
                    "value": "失败",
                    "status": "FAIL"
                })
            
            # 检查失败项
            failed_checks = [c for c in result["checks"] if c["status"] == "FAIL"]
            if failed_checks:
                result["status"] = "FAIL"
                result["message"] = f"{len(failed_checks)} 项API服务检查失败"
            
            return result
            
        except Exception as e:
            return {
                "status": "ERROR",
                "message": str(e