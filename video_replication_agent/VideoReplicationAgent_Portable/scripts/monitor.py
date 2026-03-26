"""
系统监控和性能分析工具
"""

import os
import sys
import time
import json
import threading
import queue
from pathlib import Path
import argparse
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from collections import defaultdict

from loguru import logger

# 添加父目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_loader import get_config


class SystemMonitor:
    """系统监控器"""
    
    def __init__(self):
        self.config = get_config()
        self.monitoring = False
        self.metrics_queue = queue.Queue()
        self.metrics_history = defaultdict(list)
        self.start_time = time.time()
        
    def start_monitoring(self, interval: float = 1.0, duration: Optional[float] = None):
        """开始监控"""
        logger.info(f"开始系统监控，间隔: {interval}秒")
        
        self.monitoring = True
        self.metrics_history.clear()
        
        # 创建监控线程
        monitor_thread = threading.Thread(
            target=self._monitoring_loop,
            args=(interval, duration),
            daemon=True
        )
        monitor_thread.start()
        
        return monitor_thread
    
    def stop_monitoring(self):
        """停止监控"""
        logger.info("停止系统监控")
        self.monitoring = False
    
    def _monitoring_loop(self, interval: float, duration: Optional[float]):
        """监控循环"""
        end_time = time.time() + duration if duration else None
        
        while self.monitoring:
            if end_time and time.time() > end_time:
                break
            
            try:
                metrics = self.collect_metrics()
                timestamp = time.time()
                
                # 存储指标
                for key, value in metrics.items():
                    self.metrics_history[key].append((timestamp, value))
                
                # 添加到队列
                self.metrics_queue.put((timestamp, metrics))
                
                # 清理旧数据（保留最近1小时）
                cutoff = timestamp - 3600
                for key in list(self.metrics_history.keys()):
                    self.metrics_history[key] = [
                        (ts, val) for ts, val in self.metrics_history[key]
                        if ts >= cutoff
                    ]
                
            except Exception as e:
                logger.error(f"收集指标失败: {e}")
            
            time.sleep(interval)
    
    def collect_metrics(self) -> Dict[str, Any]:
        """收集系统指标"""
        metrics = {
            "timestamp": time.time(),
            "cpu": self._get_cpu_metrics(),
            "memory": self._get_memory_metrics(),
            "disk": self._get_disk_metrics(),
            "network": self._get_network_metrics(),
            "process": self._get_process_metrics(),
            "gpu": self._get_gpu_metrics(),
            "application": self._get_application_metrics()
        }
        
        return metrics
    
    def _get_cpu_metrics(self) -> Dict:
        """获取CPU指标"""
        try:
            import psutil
            
            cpu_percent = psutil.cpu_percent(interval=0.1)
            cpu_times = psutil.cpu_times_percent(interval=0.1)
            cpu_freq = psutil.cpu_freq()
            
            return {
                "percent": cpu_percent,
                "user": getattr(cpu_times, 'user', 0),
                "system": getattr(cpu_times, 'system', 0),
                "idle": getattr(cpu_times, 'idle', 0),
                "frequency_mhz": cpu_freq.current if cpu_freq else 0,
                "cores": psutil.cpu_count(logical=False),
                "logical_cores": psutil.cpu_count(logical=True),
                "load_avg": self._get_load_average()
            }
        except Exception as e:
            logger.warning(f"获取CPU指标失败: {e}")
            return {}
    
    def _get_memory_metrics(self) -> Dict:
        """获取内存指标"""
        try:
            import psutil
            
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            return {
                "total_gb": memory.total / (1024**3),
                "available_gb": memory.available / (1024**3),
                "used_gb": memory.used / (1024**3),
                "percent": memory.percent,
                "swap_total_gb": swap.total / (1024**3),
                "swap_used_gb": swap.used / (1024**3),
                "swap_percent": swap.percent
            }
        except Exception as e:
            logger.warning(f"获取内存指标失败: {e}")
            return {}
    
    def _get_disk_metrics(self) -> Dict:
        """获取磁盘指标"""
        try:
            import psutil
            
            disk_usage = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            
            return {
                "total_gb": disk_usage.total / (1024**3),
                "used_gb": disk_usage.used / (1024**3),
                "free_gb": disk_usage.free / (1024**3),
                "percent": disk_usage.percent,
                "read_bytes": disk_io.read_bytes if disk_io else 0,
                "write_bytes": disk_io.write_bytes if disk_io else 0,
                "read_count": disk_io.read_count if disk_io else 0,
                "write_count": disk_io.write_count if disk_io else 0
            }
        except Exception as e:
            logger.warning(f"获取磁盘指标失败: {e}")
            return {}
    
    def _get_network_metrics(self) -> Dict:
        """获取网络指标"""
        try:
            import psutil
            
            net_io = psutil.net_io_counters()
            
            return {
                "bytes_sent": net_io.bytes_sent,
                "bytes_recv": net_io.bytes_recv,
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv,
                "errin": net_io.errin,
                "errout": net_io.errout,
                "dropin": net_io.dropin,
                "dropout": net_io.dropout
            }
        except Exception as e:
            logger.warning(f"获取网络指标失败: {e}")
            return {}
    
    def _get_process_metrics(self) -> Dict:
        """获取进程指标"""
        try:
            import psutil
            
            current_process = psutil.Process()
            
            with current_process.oneshot():
                cpu_percent = current_process.cpu_percent()
                memory_info = current_process.memory_info()
                memory_percent = current_process.memory_percent()
                num_threads = current_process.num_threads()
                num_fds = current_process.num_fds() if hasattr(current_process, 'num_fds') else 0
                
                # 获取子进程信息
                children = current_process.children(recursive=True)
                
                return {
                    "pid": current_process.pid,
                    "name": current_process.name(),
                    "cpu_percent": cpu_percent,
                    "memory_rss_mb": memory_info.rss / (1024**2),
                    "memory_vms_mb": memory_info.vms / (1024**2),
                    "memory_percent": memory_percent,
                    "num_threads": num_threads,
                    "num_fds": num_fds,
                    "num_children": len(children),
                    "create_time": datetime.fromtimestamp(current_process.create_time()).isoformat() if current_process.create_time() else None
                }
        except Exception as e:
            logger.warning(f"获取进程指标失败: {e}")
            return {}
    
    def _get_gpu_metrics(self) -> Dict:
        """获取GPU指标"""
        try:
            import torch
            
            if not torch.cuda.is_available():
                return {"available": False}
            
            gpu_count = torch.cuda.device_count()
            gpu_metrics = []
            
            for i in range(gpu_count):
                try:
                    memory_allocated = torch.cuda.memory_allocated(i) / (1024**3)
                    memory_reserved = torch.cuda.memory_reserved(i) / (1024**3)
                    memory_total = torch.cuda.get_device_properties(i).total_memory / (1024**3)
                    
                    gpu_metrics.append({
                        "id": i,
                        "name": torch.cuda.get_device_name(i),
                        "memory_allocated_gb": memory_allocated,
                        "memory_reserved_gb": memory_reserved,
                        "memory_total_gb": memory_total,
                        "memory_percent": (memory_allocated / memory_total) * 100 if memory_total > 0 else 0,
                        "utilization": self._get_gpu_utilization(i)
                    })
                except Exception as e:
                    logger.warning(f"获取GPU {i} 指标失败: {e}")
            
            return {
                "available": True,
                "count": gpu_count,
                "devices": gpu_metrics
            }
        except ImportError:
            return {"available": False}
        except Exception as e:
            logger.warning(f"获取GPU指标失败: {e}")
            return {"available": False}
    
    def _get_application_metrics(self) -> Dict:
        """获取应用指标"""
        try:
            # 获取任务队列状态
            from src.video_replicator import VideoReplicator
            
            replicator = VideoReplicator()
            task_status = replicator.get_task_status()
            
            # 获取日志文件状态
            log_dir = Path(self.config.storage.logs_dir)
            log_files = list(log_dir.glob("*.log")) if log_dir.exists() else []
            
            # 获取模型状态
            models_status = self._get_models_status()
            
            return {
                "uptime_seconds": time.time() - self.start_time,
                "tasks": task_status,
                "log_files_count": len(log_files),
                "models": models_status,
                "config": {
                    "debug": self.config.debug,
                    "max_workers": self.config.max_workers,
                    "memory_limit": self.config.memory_limit
                }
            }
        except Exception as e:
            logger.warning(f"获取应用指标失败: {e}")
            return {}
    
    def _get_load_average(self) -> Optional[List[float]]:
        """获取系统负载"""
        try:
            import os
            if hasattr(os, 'getloadavg'):
                return list(os.getloadavg())
        except:
            pass
        return None
    
    def _get_gpu_utilization(self, device_id: int) -> float:
        """获取GPU利用率"""
        try:
            # 尝试使用pynvml获取GPU利用率
            import pynvml
            pynvml.nvmlInit()
            handle = pynvml.nvmlDeviceGetHandleByIndex(device_id)
            utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
            pynvml.nvmlShutdown()
            return utilization.gpu
        except:
            # 如果pynvml不可用，返回0
            return 0.0
    
    def _get_models_status(self) -> Dict:
        """获取模型状态"""
        models_dir = Path(self.config.storage.models_dir)
        
        if not models_dir.exists():
            return {"available": False}
        
        models = {}
        
        # 检查人脸检测模型
        face_detection_path = Path(self.config.models.face_detection["model_path"])
        models["face_detection"] = {
            "path": str(face_detection_path),
            "exists": face_detection_path.exists(),
            "size_mb": face_detection_path.stat().st_size / (1024**2) if face_detection_path.exists() else 0
        }
        
        # 检查人脸替换模型
        face_swap_path = Path(self.config.models.face_swap["model_path"])
        models["face_swap"] = {
            "path": str(face_swap_path),
            "exists": face_swap_path.exists(),
            "size_mb": face_swap_path.stat().st_size / (1024**2) if face_swap_path.exists() else 0
        }
        
        return models
    
    def get_recent_metrics(self, seconds: float = 60) -> List[Tuple[float, Dict]]:
        """获取最近N秒的指标"""
        cutoff = time.time() - seconds
        recent_metrics = []
        
        for key in self.metrics_history:
            for timestamp, value in self.metrics_history[key]:
                if timestamp >= cutoff:
                    # 这里需要重构数据结构
                    pass
        
        return recent_metrics
    
    def generate_report(self, output_file: Optional[str] = None) -> Dict:
        """生成监控报告"""
        logger.info("生成监控报告")
        
        # 收集当前指标
        current_metrics = self.collect_metrics()
        
        # 分析历史数据
        analysis = self._analyze_metrics()
        
        # 生成建议
        recommendations = self._generate_recommendations(current_metrics, analysis)
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "duration_seconds": time.time() - self.start_time,
            "current_metrics": current_metrics,
            "analysis": analysis,
            "recommendations": recommendations,
            "summary": self._generate_summary(current_metrics, analysis)
        }
        
        # 保存报告
        if output_file:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            
            logger.info(f"监控报告保存到: {output_path}")
        
        return report
    
    def _analyze_metrics(self) -> Dict:
        """分析指标数据"""
        analysis = {
            "cpu": {"avg_percent": 0, "max_percent": 0, "trend": "stable"},
            "memory": {"avg_percent": 0, "max_percent": 0, "trend": "stable"},
            "disk": {"avg_percent": 0, "max_percent": 0, "trend": "stable"},
            "alerts": []
        }
        
        # 这里可以添加更复杂的分析逻辑
        # 目前返回简单分析
        
        return analysis
    
    def _generate_recommendations(self, metrics: Dict, analysis: Dict) -> List[Dict]:
        """生成优化建议"""
        recommendations = []
        
        # CPU建议
        cpu_percent = metrics.get("cpu", {}).get("percent", 0)
        if cpu_percent > 80:
            recommendations.append({
                "area": "CPU",
                "priority": "high",
                "message": f"CPU使用率过高: {cpu_percent}%",
                "suggestion": "考虑减少并发任务或升级CPU"
            })
        elif cpu_percent > 60:
            recommendations.append({
                "area": "CPU",
                "priority": "medium",
                "message": f"CPU使用率较高: {cpu_percent}%",
                "suggestion": "监控CPU使用，考虑优化任务调度"
            })
        
        # 内存建议
        memory_percent = metrics.get("memory", {}).get("percent", 0)
        if memory_percent > 90:
            recommendations.append({
                "area": "内存",
                "priority": "high",
                "message": f"内存使用率过高: {memory_percent}%",
                "suggestion": "增加系统内存或减少内存使用"
            })
        elif memory_percent > 80:
            recommendations.append({
                "area": "内存",
                "priority": "medium",
                "message": f"内存使用率较高: {memory_percent}%",
                "suggestion": "监控内存使用，考虑优化内存管理"
            })
        
        # 磁盘建议
        disk_percent = metrics.get("disk", {}).get("percent", 0)
        if disk_percent > 90:
            recommendations.append({
                "area": "磁盘",
                "priority": "high",
                "message": f"磁盘使用率过高: {disk_percent}%",
                "suggestion": "清理临时文件或增加磁盘空间"
            })
        
        # GPU建议
        gpu_metrics = metrics.get("gpu", {})
        if gpu_metrics.get("available", False):
            for device in gpu_metrics.get("devices", []):
                memory_percent = device.get("memory_percent", 0)
                if memory_percent > 90:
                    recommendations.append({
                        "area": "GPU内存",
                        "priority": "high",
                        "message": f"GPU {device.get('id')} 内存使用率过高: {memory_percent:.1f}%",
                        "suggestion": "减少GPU内存使用或使用更大的GPU"
                    })
        
        return recommendations
    
    def _generate_summary(self, metrics: Dict, analysis: Dict) -> Dict:
        """生成摘要"""
        return {
            "status": "healthy",
            "cpu_usage": metrics.get("cpu", {}).get("percent", 0),
            "memory_usage": metrics.get("memory", {}).get("percent", 0),
            "disk_usage": metrics.get("disk", {}).get("percent", 0),
            "gpu_available": metrics.get("gpu", {}).get("available", False),
            "uptime_hours": (time.time() - self.start_time) / 3600,
            "recommendations_count": len(self._generate_recommendations(metrics, analysis))
        }
    
    def print_dashboard(self, refresh_interval: float = 1.0):
        """打印实时监控面板"""
        import curses
        
        def draw_dashboard(stdscr):
            curses.curs_set(0)
            stdscr.nodelay(1)
            stdscr.timeout(int(refresh_interval * 1000))
            
            while