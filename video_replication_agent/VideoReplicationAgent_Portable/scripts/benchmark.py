"""
性能基准测试脚本
"""

import os
import sys
import time
import json
import tempfile
import statistics
from pathlib import Path
import argparse
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import concurrent.futures

from loguru import logger

# 添加父目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_loader import get_config


class PerformanceBenchmark:
    """性能基准测试"""
    
    def __init__(self):
        self.config = get_config()
        self.results = {}
        self.test_data = self._prepare_test_data()
        
    def _prepare_test_data(self) -> Dict:
        """准备测试数据"""
        import numpy as np
        
        # 创建测试图像
        test_images = {
            "small": np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8),
            "medium": np.random.randint(0, 255, (512, 512, 3), dtype=np.uint8),
            "large": np.random.randint(0, 255, (1024, 1024, 3), dtype=np.uint8)
        }
        
        # 创建测试视频文件
        test_videos = {}
        
        try:
            from moviepy.editor import ColorClip
            
            with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
                short_video = tmp.name
            
            # 创建短视频
            clip = ColorClip(size=(640, 360), color=(255, 0, 0), duration=2)
            clip.write_videofile(short_video, fps=24, logger=None)
            test_videos["short"] = short_video
            
        except Exception as e:
            logger.warning(f"创建测试视频失败: {e}")
        
        return {
            "images": test_images,
            "videos": test_videos
        }
    
    def run_all_benchmarks(self, iterations: int = 5) -> Dict:
        """运行所有基准测试"""
        logger.info(f"开始性能基准测试，迭代次数: {iterations}")
        
        benchmarks = [
            ("系统基准测试", self.benchmark_system),
            ("人脸检测基准测试", lambda: self.benchmark_face_detection(iterations)),
            ("人脸替换基准测试", lambda: self.benchmark_face_swap(iterations)),
            ("文案重写基准测试", lambda: self.benchmark_text_rewriting(iterations)),
            ("视频处理基准测试", lambda: self.benchmark_video_processing(iterations)),
            ("并发性能测试", lambda: self.benchmark_concurrency(iterations)),
            ("内存使用测试", self.benchmark_memory_usage),
            ("磁盘IO测试", self.benchmark_disk_io)
        ]
        
        print("\n" + "=" * 60)
        print("爆款视频复刻智能体 - 性能基准测试")
        print("=" * 60)
        
        for benchmark_name, benchmark_func in benchmarks:
            print(f"\n🔧 {benchmark_name}...")
            
            try:
                result = benchmark_func()
                self.results[benchmark_name] = result
                
                if result.get("status") == "success":
                    print(f"  ✓ 完成")
                    
                    # 显示关键指标
                    metrics = result.get("metrics", {})
                    for key, value in metrics.items():
                        if isinstance(value, (int, float)):
                            print(f"    {key}: {value}")
                else:
                    print(f"  ✗ 失败: {result.get('error', '未知错误')}")
                    
            except Exception as e:
                print(f"  ✗ 异常: {e}")
                self.results[benchmark_name] = {
                    "status": "error",
                    "error": str(e)
                }
        
        # 生成综合报告
        summary = self.generate_summary()
        
        print("\n" + "=" * 60)
        print("基准测试完成")
        print("=" * 60)
        
        self.print_summary(summary)
        
        return self.results
    
    def benchmark_system(self) -> Dict:
        """系统基准测试"""
        logger.info("运行系统基准测试")
        
        try:
            import psutil
            import platform
            
            metrics = {
                "cpu": {
                    "cores": psutil.cpu_count(logical=False),
                    "logical_cores": psutil.cpu_count(logical=True),
                    "frequency_mhz": psutil.cpu_freq().current if psutil.cpu_freq() else 0
                },
                "memory": {
                    "total_gb": psutil.virtual_memory().total / (1024**3),
                    "available_gb": psutil.virtual_memory().available / (1024**3)
                },
                "disk": {
                    "total_gb": psutil.disk_usage('/').total / (1024**3),
                    "free_gb": psutil.disk_usage('/').free / (1024**3)
                },
                "system": {
                    "os": platform.system(),
                    "os_version": platform.version(),
                    "python_version": platform.python_version(),
                    "architecture": platform.machine()
                }
            }
            
            # 测试CPU性能
            cpu_speed = self._benchmark_cpu_speed()
            metrics["cpu"]["speed_score"] = cpu_speed
            
            # 测试内存速度
            memory_speed = self._benchmark_memory_speed()
            metrics["memory"]["speed_mb_per_sec"] = memory_speed
            
            return {
                "status": "success",
                "metrics": metrics
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def benchmark_face_detection(self, iterations: int = 5) -> Dict:
        """人脸检测基准测试"""
        logger.info(f"运行人脸检测基准测试，迭代次数: {iterations}")
        
        try:
            from src.face_swapper import FaceSwapper
            
            swapper = FaceSwapper()
            swapper.initialize()
            
            test_image = self.test_data["images"]["medium"]
            
            times = []
            face_counts = []
            
            for i in range(iterations):
                start_time = time.time()
                
                faces = swapper.face_app.get(test_image)
                
                end_time = time.time()
                elapsed = end_time - start_time
                
                times.append(elapsed)
                face_counts.append(len(faces))
                
                logger.debug(f"迭代 {i+1}/{iterations}: {elapsed:.3f}秒, 检测到 {len(faces)} 个人脸")
            
            metrics = {
                "iterations": iterations,
                "avg_time_ms": statistics.mean(times) * 1000,
                "min_time_ms": min(times) * 1000,
                "max_time_ms": max(times) * 1000,
                "std_time_ms": statistics.stdev(times) * 1000 if len(times) > 1 else 0,
                "avg_faces": statistics.mean(face_counts),
                "fps": 1.0 / statistics.mean(times) if statistics.mean(times) > 0 else 0,
                "image_size": f"{test_image.shape[1]}x{test_image.shape[0]}"
            }
            
            return {
                "status": "success",
                "metrics": metrics
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def benchmark_face_swap(self, iterations: int = 5) -> Dict:
        """人脸替换基准测试"""
        logger.info(f"运行人脸替换基准测试，迭代次数: {iterations}")
        
        try:
            from src.face_swapper import FaceSwapper
            
            swapper = FaceSwapper()
            swapper.initialize()
            
            source_image = self.test_data["images"]["small"]
            target_image = self.test_data["images"]["small"]
            
            times = []
            
            for i in range(iterations):
                start_time = time.time()
                
                try:
                    result = swapper.swap_faces_in_image(source_image, target_image)
                    success = result is not None
                except Exception:
                    success = False
                
                end_time = time.time()
                elapsed = end_time - start_time
                
                times.append(elapsed)
                
                logger.debug(f"迭代 {i+1}/{iterations}: {elapsed:.3f}秒, 成功: {success}")
            
            if not times:
                return {
                    "status": "error",
                    "error": "所有人脸替换尝试都失败了"
                }
            
            metrics = {
                "iterations": iterations,
                "avg_time_ms": statistics.mean(times) * 1000,
                "min_time_ms": min(times) * 1000,
                "max_time_ms": max(times) * 1000,
                "std_time_ms": statistics.stdev(times) * 1000 if len(times) > 1 else 0,
                "fps": 1.0 / statistics.mean(times) if statistics.mean(times) > 0 else 0,
                "image_size": f"{source_image.shape[1]}x{source_image.shape[0]}"
            }
            
            return {
                "status": "success",
                "metrics": metrics
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def benchmark_text_rewriting(self, iterations: int = 5) -> Dict:
        """文案重写基准测试"""
        logger.info(f"运行文案重写基准测试，迭代次数: {iterations}")
        
        try:
            from src.text_rewriter import TextRewriter
            
            rewriter = TextRewriter(use_local_model=True)
            
            test_texts = [
                "这是一个测试文案。",
                "今天天气很好，适合出门散步。",
                "人工智能正在改变世界。",
                "视频创作变得越来越简单。",
                "科技让生活更美好。"
            ]
            
            times = []
            text_lengths = []
            
            for i in range(min(iterations, len(test_texts))):
                test_text = test_texts[i]
                
                start_time = time.time()
                
                try:
                    result = rewriter.rewrite(test_text)
                    success = result is not None and len(result) > 0
                except Exception:
                    success = False
                    result = ""
                
                end_time = time.time()
                elapsed = end_time - start_time
                
                times.append(elapsed)
                text_lengths.append(len(result))
                
                logger.debug(f"迭代 {i+1}/{iterations}: {elapsed:.3f}秒, 成功: {success}, 长度: {len(result)}")
            
            if not times:
                return {
                    "status": "error",
                    "error": "所有文案重写尝试都失败了"
                }
            
            metrics = {
                "iterations": len(times),
                "avg_time_ms": statistics.mean(times) * 1000,
                "min_time_ms": min(times) * 1000,
                "max_time_ms": max(times) * 1000,
                "std_time_ms": statistics.stdev(times) * 1000 if len(times) > 1 else 0,
                "avg_input_length": sum(len(t) for t in test_texts[:len(times)]) / len(times),
                "avg_output_length": statistics.mean(text_lengths),
                "tokens_per_second": statistics.mean(text_lengths) / statistics.mean(times) if statistics.mean(times) > 0 else 0
            }
            
            return {
                "status": "success",
                "metrics": metrics
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def benchmark_video_processing(self, iterations: int = 3) -> Dict:
        """视频处理基准测试"""
        logger.info(f"运行视频处理基准测试，迭代次数: {iterations}")
        
        try:
            from src.video_editor import VideoEditor
            
            editor = VideoEditor()
            
            if "short" not in self.test_data["videos"]:
                return {
                    "status": "error",
                    "error": "没有可用的测试视频"
                }
            
            input_video = self.test_data["videos"]["short"]
            
            times = []
            
            for i in range(iterations):
                with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
                    output_video = tmp.name
                
                try:
                    start_time = time.time()
                    
                    success = editor.process_video(
                        input_video,
                        output_video,
                        subtitles=["测试字幕"],
                        resolution=(640, 360)
                    )
                    
                    end_time = time.time()
                    elapsed = end_time - start_time
                    
                    times.append(elapsed)
                    
                    logger.debug(f"迭代 {i+1}/{iterations}: {elapsed:.3f}秒, 成功: {success}")
                    
                finally:
                    if os.path.exists(output_video):
                        os.unlink(output_video)
            
            if not times:
                return {
                    "status": "error",
                    "error": "所有视频处理尝试都失败了"
                }
            
            # 获取视频信息
            import cv2
            cap = cv2.VideoCapture(input_video)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            cap.release()
            
            duration = frame_count / fps if fps > 0 else 0
            
            metrics = {
                "iterations": len(times),
                "avg_time_ms": statistics.mean(times) * 1000,
                "min_time_ms": min(times) * 1000,
                "max_time_ms": max(times) * 1000,
                "video_duration_seconds": duration,
                "frame_count": frame_count,
                "fps": fps,
                "processing_speed": duration / statistics.mean(times) if statistics.mean(times) > 0 else 0
            }
            
            return {
                "status": "success",
                "metrics": metrics
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def benchmark_concurrency(self, max_workers: int = 4) -> Dict:
        """并发性能测试"""
        logger.info(f"运行并发性能测试，最大工作线程数: {max_workers}")
        
        try:
            import numpy as np
            
            def dummy_task(task_id: int, duration: float = 0.1) -> Tuple[int, float]:
                """模拟任务"""
                start = time.time()
                # 模拟一些计算
                data = np.random.rand(1000, 1000)
                result = np.sum(data)
                time.sleep(duration)  # 模拟处理时间
                end = time.time()
                return task_id, end - start
            
            # 测试不同并发级别
            concurrency_levels = [1, 2, 4, 8]
            results = {}
            
            for workers in concurrency_levels:
                if workers > max_workers:
                    continue
                
                logger.debug(f"测试并发级别: {workers} 个工作线程")
                
                task_count = workers * 5  # 每个工作线程5个任务
                tasks = [(i, 0.05) for i in range(task_count)]
                
                start_time = time.time()
                
                with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
                    futures = [executor.submit(dummy_task, *task) for task in tasks]
                    
                    task_times = []
                    for future in concurrent.futures.as_completed(futures):
                        task_id, task_time = future.result()
                        task_times.append(task_time)
                
                end_time = time.time()
                total_time = end_time - start_time
                
                results[workers] = {
                    "total_time_seconds": total_time,
                    "avg_task_time_ms": statistics.mean(task_times) * 1000,
                    "throughput_tasks_per_second": task_count / total_time if total_time > 0 else 0,
                    "efficiency": (sum(task_times) / (workers * total_time)) if total_time > 0 else 0
                }
            
            metrics = {
                "concurrency_levels": results,
                "recommended_workers": self._get_recommended_workers(results)
            }
            
            return {
                "status": "success",
                "metrics": metrics
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def benchmark_memory_usage(self) -> Dict:
        """内存使用测试"""
        logger.info("运行内存使用测试")
        
        try:
            import psutil
            import numpy as np
            
            process = psutil.Process()
            
            # 测试前内存使用
            memory_before = process.memory_info().rss / (1024**2)  # MB
            
            # 分配一些内存
            arrays = []
            for i in range(10):
                array = np.random.rand(1000, 1000)  # 约8MB
                arrays.append(array)
                time.sleep(0.01)
            
            # 测试后内存使用
            memory_after = process.memory_info().rss / (1024**2)  # MB
            
            # 清理
            del arrays
            
            # 强制垃圾回收
            import gc
            gc.collect()
            
            memory_final = process.memory_info().rss / (1024**2)  # MB
            
            metrics = {
                "memory_before_mb": memory_before,
                "memory_after_mb": memory_after,
                "memory_final_mb": memory_final,
                "memory_increase_mb": memory_after - memory_before,
                "memory_leak_mb": memory_final - memory_before
            }
            
            return {
                "status": "success",
                "metrics": metrics
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str