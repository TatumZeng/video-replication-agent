"""
系统监控脚本
实时监控系统状态和性能
"""

import os
import sys
import time
import json
import threading
import psutil
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import argparse

from loguru import logger

# 添加父目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_loader import get_config


class SystemMonitor:
    """系统监控器"""
    
    def __init__(self, config=None):
        self.config = config or get_config()
        self.monitoring = False
        self.monitor_thread = None
        self.metrics_history = []
        self.max_history_size = 1000  # 最大历史记录数
        
        # 监控配置
        self.update_interval = 5  # 秒
        self.alert_thresholds = {
            "cpu_percent": 90.0,
            "memory_percent": 85.0,
            "disk_percent": 90.0,
            "temperature": 80.0,  # 摄氏度
            "process_count": 500
        }
        
        # 告警状态
        self.alerts = {}
        self.alert_cooldown = 300  # 告警冷却时间（秒）
        
    def start_monitoring(self):
        """开始监控"""
        if self.monitoring:
            logger.warning("监控已在运行中")
            return
        
        logger.info("启动系统监控...")
        self.monitoring = True
        
        # 启动监控线程
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        
        logger.info(f"系统监控已启动，更新间隔: {self.update_interval}秒")
    
    def stop_monitoring(self):
        """停止监控"""
        if not self.monitoring:
            logger.warning("监控未在运行")
            return
        
        logger.info("停止系统监控...")
        self.monitoring = False
        
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)
        
        logger.info("系统监控已停止")
    
    def _monitor_loop(self):
        """监控循环"""
        while self.monitoring:
            try:
                # 收集指标
                metrics = self.collect_metrics()
                
                # 保存到历史
                self.metrics_history.append(metrics)
                if len(self.metrics_history) > self.max_history_size:
                    self.metrics_history.pop(0)
                
                # 检查告警
                self.check_alerts(metrics)
                
                # 记录指标（可选）
                if self.config.debug:
                    self._log_metrics(metrics)
                
            except Exception as e:
                logger.error(f"收集指标失败: {e}")
            
            # 等待下一次收集
            time.sleep(self.update_interval)
    
    def collect_metrics(self) -> Dict[str, Any]:
        """收集系统指标"""
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "system": {},
            "process": {},
            "network": {},
            "disk": {},
            "gpu": {},
            "application": {}
        }
        
        try:
            # 系统指标
            metrics["system"] = {
                "cpu_percent": psutil.cpu_percent(interval=0.1),
                "cpu_percent_per_core": psutil.cpu_percent(interval=0.1, percpu=True),
                "cpu_count": psutil.cpu_count(),
                "cpu_freq": self._get_cpu_freq(),
                "memory_total_gb": psutil.virtual_memory().total / (1024**3),
                "memory_available_gb": psutil.virtual_memory().available / (1024**3),
                "memory_percent": psutil.virtual_memory().percent,
                "swap_total_gb": psutil.swap_memory().total / (1024**3) if hasattr(psutil, 'swap_memory') else 0,
                "swap_used_gb": psutil.swap_memory().used / (1024**3) if hasattr(psutil, 'swap_memory') else 0,
                "swap_percent": psutil.swap_memory().percent if hasattr(psutil, 'swap_memory') else 0,
                "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat() if hasattr(psutil, 'boot_time') else None,
                "users": len(psutil.users()) if hasattr(psutil, 'users') else 0
            }
            
            # 进程指标
            current_process = psutil.Process()
            metrics["process"] = {
                "pid": current_process.pid,
                "name": current_process.name(),
                "status": current_process.status(),
                "cpu_percent": current_process.cpu_percent(interval=0.1),
                "memory_percent": current_process.memory_percent(),
                "memory_rss_mb": current_process.memory_info().rss / (1024**2),
                "memory_vms_mb": current_process.memory_info().vms / (1024**2),
                "threads": current_process.num_threads(),
                "open_files": len(current_process.open_files()) if hasattr(current_process, 'open_files') else 0,
                "connections": len(current_process.connections()) if hasattr(current_process, 'connections') else 0,
                "create_time": datetime.fromtimestamp(current_process.create_time()).isoformat(),
                "total_processes": len(psutil.pids())
            }
            
            # 网络指标
            net_io = psutil.net_io_counters()
            metrics["network"] = {
                "bytes_sent_mb": net_io.bytes_sent / (1024**2),
                "bytes_recv_mb": net_io.bytes_recv / (1024**2),
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv,
                "errin": net_io.errin,
                "errout": net_io.errout,
                "dropin": net_io.dropin,
                "dropout": net_io.dropout
            }
            
            # 磁盘指标
            disk_usage = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            metrics["disk"] = {
                "total_gb": disk_usage.total / (1024**3),
                "used_gb": disk_usage.used / (1024**3),
                "free_gb": disk_usage.free / (1024**3),
                "percent": disk_usage.percent,
                "read_mb": disk_io.read_bytes / (1024**2) if hasattr(disk_io, 'read_bytes') else 0,
                "write_mb": disk_io.write_bytes / (1024**2) if hasattr(disk_io, 'write_bytes') else 0,
                "read_count": disk_io.read_count if hasattr(disk_io, 'read_count') else 0,
                "write_count": disk_io.write_count if hasattr(disk_io, 'write_count') else 0
            }
            
            # GPU指标（如果可用）
            metrics["gpu"] = self._get_gpu_metrics()
            
            # 应用特定指标
            metrics["application"] = self._get_application_metrics()
            
        except Exception as e:
            logger.error(f"收集指标时出错: {e}")
            metrics["error"] = str(e)
        
        return metrics
    
    def _get_cpu_freq(self) -> Dict:
        """获取CPU频率"""
        try:
            freq = psutil.cpu_freq()
            if freq:
                return {
                    "current_mhz": freq.current,
                    "min_mhz": freq.min,
                    "max_mhz": freq.max
                }
        except:
            pass
        return {}
    
    def _get_gpu_metrics(self) -> Dict:
        """获取GPU指标"""
        metrics = {"available": False}
        
        try:
            # 尝试使用pynvml（NVIDIA）
            import pynvml
            pynvml.nvmlInit()
            
            device_count = pynvml.nvmlDeviceGetCount()
            if device_count > 0:
                metrics["available"] = True
                metrics["device_count"] = device_count
                metrics["devices"] = []
                
                for i in range(device_count):
                    handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                    
                    # 获取GPU信息
                    name = pynvml.nvmlDeviceGetName(handle)
                    memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                    utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
                    temperature = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                    
                    device_metrics = {
                        "index": i,
                        "name": name.decode() if isinstance(name, bytes) else name,
                        "memory_total_mb": memory_info.total / (1024**2),
                        "memory_used_mb": memory_info.used / (1024**2),
                        "memory_free_mb": memory_info.free / (1024**2),
                        "memory_percent": (memory_info.used / memory_info.total) * 100,
                        "gpu_utilization": utilization.gpu,
                        "memory_utilization": utilization.memory,
                        "temperature_c": temperature
                    }
                    
                    metrics["devices"].append(device_metrics)
            
            pynvml.nvmlShutdown()
            
        except ImportError:
            # 尝试使用torch（PyTorch）
            try:
                import torch
                if torch.cuda.is_available():
                    metrics["available"] = True
                    metrics["device_count"] = torch.cuda.device_count()
                    metrics["devices"] = []
                    
                    for i in range(torch.cuda.device_count()):
                        device_metrics = {
                            "index": i,
                            "name": torch.cuda.get_device_name(i),
                            "memory_allocated_mb": torch.cuda.memory_allocated(i) / (1024**2),
                            "memory_reserved_mb": torch.cuda.memory_reserved(i) / (1024**2),
                            "memory_cached_mb": torch.cuda.memory_reserved(i) / (1024**2)  # 近似值
                        }
                        
                        metrics["devices"].append(device_metrics)
                        
            except:
                pass
        
        except Exception as e:
            logger.debug(f"获取GPU指标失败: {e}")
        
        return metrics
    
    def _get_application_metrics(self) -> Dict:
        """获取应用特定指标"""
        metrics = {
            "config_loaded": self.config is not None,
            "models_loaded": False,
            "api_running": False,
            "gui_running": False,
            "tasks_running": 0,
            "tasks_completed": 0,
            "tasks_failed": 0
        }
        
        try:
            # 检查模型目录
            models_dir = Path(self.config.storage.models_dir)
            if models_dir.exists():
                model_files = list(models_dir.rglob("*.onnx")) + list(models_dir.rglob("*.pth"))
                metrics["models_loaded"] = len(model_files) > 0
                metrics["model_count"] = len(model_files)
            
            # 检查API是否运行（通过端口）
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex(('127.0.0.1', self.config.api_port))
            metrics["api_running"] = result == 0
            sock.close()
            
            # 检查任务状态（从日志文件）
            logs_dir = Path(self.config.storage.logs_dir)
            if logs_dir.exists():
                # 这里可以添加更复杂的任务状态检查
                pass
            
        except Exception as e:
            logger.debug(f"获取应用指标失败: {e}")
        
        return metrics
    
    def check_alerts(self, metrics: Dict):
        """检查告警"""
        current_time = time.time()
        
        # CPU告警
        cpu_percent = metrics["system"].get("cpu_percent", 0)
        if cpu_percent > self.alert_thresholds["cpu_percent"]:
            self._trigger_alert("high_cpu", f"CPU使用率过高: {cpu_percent:.1f}%", current_time)
        
        # 内存告警
        memory_percent = metrics["system"].get("memory_percent", 0)
        if memory_percent > self.alert_thresholds["memory_percent"]:
            self._trigger_alert("high_memory", f"内存使用率过高: {memory_percent:.1f}%", current_time)
        
        # 磁盘告警
        disk_percent = metrics["disk"].get("percent", 0)
        if disk_percent > self.alert_thresholds["disk_percent"]:
            self._trigger_alert("high_disk", f"磁盘使用率过高: {disk_percent:.1f}%", current_time)
        
        # GPU温度告警
        gpu_devices = metrics["gpu"].get("devices", [])
        for device in gpu_devices:
            temperature = device.get("temperature_c", 0)
            if temperature > self.alert_thresholds["temperature"]:
                self._trigger_alert("high_gpu_temp", 
                                  f"GPU {device.get('index')} 温度过高: {temperature:.1f}°C", 
                                  current_time)
    
    def _trigger_alert(self, alert_id: str, message: str, timestamp: float):
        """触发告警"""
        # 检查冷却时间
        last_alert = self.alerts.get(alert_id)
        if last_alert and (timestamp - last_alert["timestamp"]) < self.alert_cooldown:
            return
        
        # 记录告警
        self.alerts[alert_id] = {
            "message": message,
            "timestamp": timestamp,
            "count": last_alert["count"] + 1 if last_alert else 1
        }
        
        # 记录日志
        logger.warning(f"⚠️ 告警: {message}")
        
        # 这里可以添加其他告警通知方式，如邮件、短信等
    
    def _log_metrics(self, metrics: Dict):
        """记录指标到日志"""
        # 只记录关键指标
        key_metrics = {
            "timestamp": metrics["timestamp"],
            "cpu": metrics["system"].get("cpu_percent", 0),
            "memory": metrics["system"].get("memory_percent", 0),
            "disk": metrics["disk"].get("percent", 0),
            "process_memory_mb": metrics["process"].get("memory_rss_mb", 0)
        }
        
        logger.debug(f"系统指标: {key_metrics}")
    
    def get_summary(self) -> Dict:
        """获取监控摘要"""
        if not self.metrics_history:
            return {"status": "no_data"}
        
        latest = self.metrics_history[-1]
        oldest = self.metrics_history[0] if len(self.metrics_history) > 10 else latest
        
        # 计算平均值
        avg_cpu = sum(m["system"].get("cpu_percent", 0) for m in self.metrics_history) / len(self.metrics_history)
        avg_memory = sum(m["system"].get("memory_percent", 0) for m in self.metrics_history) / len(self.metrics_history)
        
        summary = {
            "status": "monitoring" if self.monitoring else "stopped",
            "timestamp": latest["timestamp"],
            "current": {
                "cpu_percent": latest["system"].get("cpu_percent", 0),
                "memory_percent": latest["system"].get("memory_percent", 0),
                "disk_percent": latest["disk"].get("percent", 0),
                "process_memory_mb": latest["process"].get("memory_rss_mb", 0)
            },
            "averages": {
                "cpu_percent": avg_cpu,
                "memory_percent": avg_memory
            },
            "history_size": len(self.metrics_history),
            "alerts": len(self.alerts),
            "update_interval": self.update_interval
        }
        
        return summary
    
    def save_report(self, filepath: Optional[str] = None):
        """保存监控报告"""
        if not filepath:
            report_dir = Path(self.config.storage.logs_dir) / "monitor_reports"
            report_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = report_dir / f"monitor_report_{timestamp}.json"
        
        report = {
            "summary": self.get_summary(),
            "config": {
                "update_interval": self.update_interval,
                "alert_thresholds": self.alert_thresholds
            },
            "current_metrics": self.metrics_history[-1] if self.metrics_history else {},
            "recent_alerts": list(self.alerts.values()),
            "metrics_count": len(self.metrics_history)
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"监控报告保存到: {filepath}")
        return filepath
    
    def print_dashboard(self):
        """打印监控仪表板"""
        if not self.metrics_history:
            print("没有监控数据")
            return
        
        latest = self.metrics_history[-1]
        
        print("\n" + "=" * 60)
        print("系统监控仪表板")
        print("=" * 60)
        
        print(f"\n📊 系统状态:")
        print(f"  时间: {latest['timestamp']}")
        print(f"  状态: {'运行中' if self.monitoring else '已停止'}")
        print(f