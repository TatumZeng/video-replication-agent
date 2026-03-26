"""
监控和日志管理模块
"""

import os
import time
import json
import threading
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import defaultdict

from loguru import logger
import psutil


@dataclass
class SystemMetrics:
    """系统指标"""
    timestamp: float
    cpu_percent: float
    memory_percent: float
    disk_usage_percent: float
    network_sent: float  # MB
    network_recv: float  # MB
    process_count: int
    thread_count: int


@dataclass
class ProcessMetrics:
    """进程指标"""
    pid: int
    name: str
    cpu_percent: float
    memory_percent: float
    memory_rss: int  # MB
    memory_vms: int  # MB
    thread_count: int
    create_time: float
    status: str


@dataclass
class TaskMetrics:
    """任务指标"""
    task_id: str
    task_type: str
    start_time: float
    end_time: Optional[float]
    duration: Optional[float]
    status: str  # running, completed, failed
    input_size: int  # MB
    output_size: int  # MB
    error_message: Optional[str]
    progress: float  # 0-100


class SystemMonitor:
    """系统监控器"""
    
    def __init__(self, interval: float = 5.0):
        self.interval = interval
        self.metrics_history: List[SystemMetrics] = []
        self.max_history = 1000
        self.running = False
        self.thread: Optional[threading.Thread] = None
        
        # 网络流量基准
        self.last_net_io = psutil.net_io_counters()
        self.last_net_time = time.time()
    
    def start(self):
        """启动监控"""
        if self.running:
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.thread.start()
        logger.info("系统监控已启动")
    
    def stop(self):
        """停止监控"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        logger.info("系统监控已停止")
    
    def _monitor_loop(self):
        """监控循环"""
        while self.running:
            try:
                metrics = self.collect_metrics()
                self.metrics_history.append(metrics)
                
                # 限制历史记录大小
                if len(self.metrics_history) > self.max_history:
                    self.metrics_history = self.metrics_history[-self.max_history:]
                
            except Exception as e:
                logger.error(f"收集系统指标失败: {e}")
            
            time.sleep(self.interval)
    
    def collect_metrics(self) -> SystemMetrics:
        """收集系统指标"""
        # CPU使用率
        cpu_percent = psutil.cpu_percent(interval=0.1)
        
        # 内存使用率
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        
        # 磁盘使用率
        disk = psutil.disk_usage('/')
        disk_usage_percent = disk.percent
        
        # 网络流量
        current_net_io = psutil.net_io_counters()
        current_time = time.time()
        
        time_diff = current_time - self.last_net_time
        if time_diff > 0:
            sent_mb = (current_net_io.bytes_sent - self.last_net_io.bytes_sent) / (1024 * 1024)
            recv_mb = (current_net_io.bytes_recv - self.last_net_io.bytes_recv) / (1024 * 1024)
            
            # 转换为MB/s
            sent_rate = sent_mb / time_diff
            recv_rate = recv_mb / time_diff
        else:
            sent_rate = recv_rate = 0.0
        
        self.last_net_io = current_net_io
        self.last_net_time = current_time
        
        # 进程和线程数
        process_count = len(psutil.pids())
        thread_count = threading.active_count()
        
        return SystemMetrics(
            timestamp=time.time(),
            cpu_percent=cpu_percent,
            memory_percent=memory_percent,
            disk_usage_percent=disk_usage_percent,
            network_sent=sent_rate,
            network_recv=recv_rate,
            process_count=process_count,
            thread_count=thread_count
        )
    
    def get_current_metrics(self) -> SystemMetrics:
        """获取当前指标"""
        return self.collect_metrics()
    
    def get_history(self, limit: int = 100) -> List[SystemMetrics]:
        """获取历史指标"""
        return self.metrics_history[-limit:] if self.metrics_history else []
    
    def get_summary(self, hours: float = 1.0) -> Dict:
        """获取摘要统计"""
        cutoff_time = time.time() - (hours * 3600)
        recent_metrics = [m for m in self.metrics_history if m.timestamp >= cutoff_time]
        
        if not recent_metrics:
            return {}
        
        return {
            'avg_cpu': sum(m.cpu_percent for m in recent_metrics) / len(recent_metrics),
            'max_cpu': max(m.cpu_percent for m in recent_metrics),
            'avg_memory': sum(m.memory_percent for m in recent_metrics) / len(recent_metrics),
            'max_memory': max(m.memory_percent for m in recent_metrics),
            'avg_network_sent': sum(m.network_sent for m in recent_metrics) / len(recent_metrics),
            'avg_network_recv': sum(m.network_recv for m in recent_metrics) / len(recent_metrics),
            'sample_count': len(recent_metrics),
            'time_range_hours': hours
        }
    
    def is_system_healthy(self) -> bool:
        """检查系统健康状态"""
        metrics = self.get_current_metrics()
        
        # 检查阈值
        warnings = []
        
        if metrics.cpu_percent > 90:
            warnings.append(f"CPU使用率过高: {metrics.cpu_percent:.1f}%")
        
        if metrics.memory_percent > 90:
            warnings.append(f"内存使用率过高: {metrics.memory_percent:.1f}%")
        
        if metrics.disk_usage_percent > 90:
            warnings.append(f"磁盘使用率过高: {metrics.disk_usage_percent:.1f}%")
        
        if warnings:
            logger.warning(f"系统健康检查警告: {', '.join(warnings)}")
            return False
        
        return True


class TaskMonitor:
    """任务监控器"""
    
    def __init__(self):
        self.tasks: Dict[str, TaskMetrics] = {}
        self.task_history: List[TaskMetrics] = []
        self.max_history = 1000
        self.lock = threading.Lock()
    
    def start_task(self, task_id: str, task_type: str, input_size: int = 0) -> str:
        """开始任务"""
        if not task_id:
            task_id = f"task_{int(time.time())}_{len(self.tasks)}"
        
        with self.lock:
            task = TaskMetrics(
                task_id=task_id,
                task_type=task_type,
                start_time=time.time(),
                end_time=None,
                duration=None,
                status="running",
                input_size=input_size,
                output_size=0,
                error_message=None,
                progress=0.0
            )
            
            self.tasks[task_id] = task
            logger.info(f"任务开始: {task_id} ({task_type})")
        
        return task_id
    
    def update_task_progress(self, task_id: str, progress: float, output_size: int = 0):
        """更新任务进度"""
        with self.lock:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                task.progress = max(0.0, min(100.0, progress))
                if output_size > 0:
                    task.output_size = output_size
    
    def complete_task(self, task_id: str, output_size: int = 0):
        """完成任务"""
        with self.lock:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                task.end_time = time.time()
                task.duration = task.end_time - task.start_time
                task.status = "completed"
                task.progress = 100.0
                if output_size > 0:
                    task.output_size = output_size
                
                # 移动到历史记录
                self.task_history.append(task)
                del self.tasks[task_id]
                
                # 限制历史记录大小
                if len(self.task_history) > self.max_history:
                    self.task_history = self.task_history[-self.max_history:]
                
                logger.info(f"任务完成: {task_id}, 耗时: {task.duration:.2f}秒")
    
    def fail_task(self, task_id: str, error_message: str):
        """任务失败"""
        with self.lock:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                task.end_time = time.time()
                task.duration = task.end_time - task.start_time
                task.status = "failed"
                task.error_message = error_message
                
                # 移动到历史记录
                self.task_history.append(task)
                del self.tasks[task_id]
                
                logger.error(f"任务失败: {task_id}, 错误: {error_message}")
    
    def get_task(self, task_id: str) -> Optional[TaskMetrics]:
        """获取任务信息"""
        with self.lock:
            return self.tasks.get(task_id)
    
    def get_running_tasks(self) -> List[TaskMetrics]:
        """获取运行中的任务"""
        with self.lock:
            return list(self.tasks.values())
    
    def get_task_history(self, limit: int = 100) -> List[TaskMetrics]:
        """获取任务历史"""
        with self.lock:
            return self.task_history[-limit:] if self.task_history else []
    
    def get_task_statistics(self, hours: float = 24.0) -> Dict:
        """获取任务统计"""
        cutoff_time = time.time() - (hours * 3600)
        
        with self.lock:
            recent_tasks = [t for t in self.task_history if t.start_time >= cutoff_time]
            
            if not recent_tasks:
                return {}
            
            completed_tasks = [t for t in recent_tasks if t.status == "completed"]
            failed_tasks = [t for t in recent_tasks if t.status == "failed"]
            
            return {
                'total_tasks': len(recent_tasks),
                'completed_tasks': len(completed_tasks),
                'failed_tasks': len(failed_tasks),
                'success_rate': len(completed_tasks) / len(recent_tasks) if recent_tasks else 0.0,
                'avg_duration': sum(t.duration or 0 for t in completed_tasks) / len(completed_tasks) if completed_tasks else 0.0,
                'total_input_size': sum(t.input_size for t in recent_tasks),
                'total_output_size': sum(t.output_size for t in recent_tasks),
                'time_range_hours': hours
            }


class LogManager:
    """日志管理器"""
    
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # 配置loguru
        logger.remove()  # 移除默认配置
        
        # 控制台输出
        logger.add(
            sys.stderr,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
            level="INFO"
        )
        
        # 文件输出
        logger.add(
            self.log_dir / "app_{time}.log",
            rotation="10 MB",
            retention="30 days",
            compression="zip",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            level="DEBUG"
        )
        
        # 错误日志单独文件
        logger.add(
            self.log_dir / "error_{time}.log",
            rotation="10 MB",
            retention="30 days",
            compression="zip",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            level="ERROR"
        )
    
    def get_log_files(self) -> List[Path]:
        """获取日志文件列表"""
        return list(self.log_dir.glob("*.log"))
    
    def get_recent_logs(self, lines: int = 100, level: Optional[str] = None) -> List[str]:
        """获取最近的日志"""
        log_files = self.get_log_files()
        if not log_files:
            return []
        
        # 按修改时间排序
        log_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        logs = []
        for log_file in log_files:
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    file_logs = f.readlines()
                
                if level:
                    file_logs = [log for log in file_logs if f"| {level.upper(): <8} |" in log]
                
                logs.extend(file_logs)
                
                if len(logs) >= lines:
                    break
                    
            except Exception as e:
                logger.error(f"读取日志文件失败 {log_file}: {e}")
        
        return logs[-lines:] if logs else []
    
    def clear_old_logs(self, days: int = 30):
        """清理旧日志"""
        cutoff_time = time.time() - (days * 24 * 3600)
        deleted_count = 0
        
        for log_file in self.get_log_files():
            try:
                if log_file.stat().st_mtime < cutoff_time:
                    log_file.unlink()
                    deleted_count += 1
            except Exception as e:
                logger.error(f"删除日志文件失败 {log_file}: {e}")
        
        logger.info(f"清理了 {deleted_count} 个旧日志文件")
        return deleted_count
    
    def export_logs(self, output_file: str, hours: float = 24.0):
        """导出日志"""
        cutoff_time = time.time() - (hours * 3600)
        exported_logs = []
        
        for log_file in self.get_log_files():
            try:
                # 检查文件时间
                if log_file.stat().st_mtime < cutoff_time:
                    continue
                
                with open(log_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        # 解析时间戳
                        try:
                            log_time_str = line.split(' | ')[0]
                            log_time = datetime.strptime(log_time_str, "%Y-%m-%d %H:%M:%S")
                            log_timestamp = log_time.timestamp()
                            
                            if log_timestamp >= cutoff_time:
                                exported_logs.append(line)
                        except (IndexError, ValueError):
                            exported_logs.append(line)
                            
            except Exception as e:
                logger.error(f"读取日志文件失败 {log_file}: {e}")
        
        # 保存到文件
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.writelines(exported_logs)
            
            logger.info(f"导出了 {len(exported_logs)} 条日志到 {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"导出日志失败: {e}")
            return False


# 全局监控实例
system_monitor = SystemMonitor()
task_monitor = TaskMonitor()
log_manager = LogManager()


def init_monitoring():
    """初始化监控"""
    system_monitor.start()
    logger.info("监控系统已初始化")


def shutdown_monitoring():
    """关闭监控"""
    system_monitor.stop()
    logger.info("监控系统已关闭")


def get_monitoring_data() -> Dict:
    """获取监控数据"""
    return {
        'system': {
            'current': asdict(system_monitor.get_current_metrics()),
            'summary': system_monitor.get_summary(hours=1),
            'healthy': system_monitor.is_system_healthy()
        },
        'tasks': {
            'running': [asdict(t) for t in task_monitor.get_running_tasks()],
            'statistics': task_monitor.get_task_statistics(hours=24)
        },
        'logs': {
            'recent_errors': log_manager.get_recent_logs(lines=20, level='error'),
            'log_files': [str(p) for p in log_manager.get_log_files()]
        }
    }


if __name__ == "__main__":
    # 测试监控系统
    init_monitoring()
    
    try:
        # 模拟一些任务
        task_id = task_monitor.start_task("test_task", "test")
        time.sleep(1)
        task_monitor.update_task_progress(task_id, 50.0)
        time.sleep(1)
        task_monitor.complete_task(task_id)
        
        # 显示监控数据
        import json
        print(json.dumps(get_monitoring_data(), indent=2, default=str))
        
        time.sleep(2)
        
    finally:
        shutdown_monitoring()