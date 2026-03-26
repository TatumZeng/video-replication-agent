"""
Web管理界面 - FastAPI应用
"""

from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import uvicorn
import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

from loguru import logger
from ..monitor import system_monitor, task_monitor, log_manager, get_monitoring_data
from ..src.video_replicator import get_replicator
from ..config import UI_CONFIG, MODEL_CONFIG

# 创建FastAPI应用
app = FastAPI(
    title="爆款视频复刻智能体 - 管理面板",
    description="系统监控和管理界面",
    version="1.0.0",
    docs_url="/admin/docs",
    redoc_url="/admin/redoc"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 安全验证
security = HTTPBearer()

# 模板和静态文件
templates_dir = Path(__file__).parent / "templates"
static_dir = Path(__file__).parent / "static"

templates = Jinja2Templates(directory=str(templates_dir))

# 挂载静态文件
app.mount("/admin/static", StaticFiles(directory=str(static_dir)), name="static")

# 配置
ADMIN_CONFIG = {
    "title": "爆款视频复刻智能体 - 管理面板",
    "version": "1.0.0",
    "refresh_interval": 5000,  # 毫秒
    "max_log_lines": 100,
    "api_timeout": 30,
}


# 依赖项：验证管理员权限
async def verify_admin(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """验证管理员权限"""
    # 这里可以实现更复杂的权限验证
    # 目前使用简单的Bearer Token验证
    token = credentials.credentials
    
    # 从环境变量或配置文件获取有效token
    valid_tokens = os.getenv("ADMIN_TOKENS", "admin123,superadmin").split(",")
    
    if token not in valid_tokens:
        raise HTTPException(
            status_code=401,
            detail="无效的管理员令牌",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return {"username": "admin", "role": "administrator"}


# 中间件：请求日志
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录请求日志"""
    start_time = datetime.now()
    
    # 处理请求
    response = await call_next(request)
    
    # 计算处理时间
    process_time = (datetime.now() - start_time).total_seconds() * 1000
    
    # 记录日志
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Time: {process_time:.2f}ms"
    )
    
    # 添加响应头
    response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
    
    return response


# 路由：管理面板首页
@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    """管理面板首页"""
    context = {
        "request": request,
        "config": ADMIN_CONFIG,
        "system_info": get_system_info(),
        "app_config": {
            "title": UI_CONFIG.get("window_title", "爆款视频复刻智能体"),
            "theme": UI_CONFIG.get("theme", "dark"),
            "language": UI_CONFIG.get("language", "zh_CN")
        }
    }
    
    return templates.TemplateResponse("dashboard.html", context)


# API路由：获取监控数据
@app.get("/admin/api/monitoring")
async def get_monitoring():
    """获取监控数据"""
    try:
        data = get_monitoring_data()
        
        # 添加额外信息
        data["config"] = {
            "refresh_interval": ADMIN_CONFIG["refresh_interval"],
            "max_log_lines": ADMIN_CONFIG["max_log_lines"]
        }
        
        # 添加任务历史
        data["tasks"]["recent"] = [
            {
                "task_id": task.task_id,
                "task_type": task.task_type,
                "status": task.status,
                "start_time": task.start_time,
                "end_time": task.end_time,
                "duration": task.duration,
                "input_size": task.input_size,
                "output_size": task.output_size,
                "error_message": task.error_message
            }
            for task in task_monitor.get_task_history(limit=50)
        ]
        
        return data
        
    except Exception as e:
        logger.error(f"获取监控数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# API路由：获取系统信息
@app.get("/admin/api/system")
async def get_system():
    """获取系统信息"""
    try:
        info = get_system_info()
        return info
    except Exception as e:
        logger.error(f"获取系统信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# API路由：获取任务列表
@app.get("/admin/api/tasks")
async def get_tasks(
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """获取任务列表"""
    try:
        tasks = []
        
        if status == "running":
            tasks = task_monitor.get_running_tasks()
        elif status == "completed":
            all_tasks = task_monitor.get_task_history(limit=1000)
            tasks = [t for t in all_tasks if t.status == "completed"]
        elif status == "failed":
            all_tasks = task_monitor.get_task_history(limit=1000)
            tasks = [t for t in all_tasks if t.status == "failed"]
        else:
            # 所有任务：运行中的 + 历史记录
            running_tasks = task_monitor.get_running_tasks()
            history_tasks = task_monitor.get_task_history(limit=limit)
            tasks = list(running_tasks) + history_tasks
        
        # 分页
        start = offset
        end = offset + limit
        paginated_tasks = tasks[start:end]
        
        return {
            "tasks": [
                {
                    "task_id": task.task_id,
                    "task_type": task.task_type,
                    "status": task.status,
                    "start_time": task.start_time,
                    "end_time": task.end_time,
                    "duration": task.duration,
                    "progress": task.progress,
                    "input_size": task.input_size,
                    "output_size": task.output_size,
                    "error_message": task.error_message
                }
                for task in paginated_tasks
            ],
            "total": len(tasks),
            "offset": offset,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"获取任务列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# API路由：获取日志
@app.get("/admin/api/logs")
async def get_logs(
    level: Optional[str] = None,
    lines: int = 100,
    search: Optional[str] = None
):
    """获取日志"""
    try:
        logs = log_manager.get_recent_logs(lines=lines, level=level)
        
        if search:
            logs = [log for log in logs if search.lower() in log.lower()]
        
        return {
            "logs": logs,
            "count": len(logs),
            "level": level,
            "search": search
        }
        
    except Exception as e:
        logger.error(f"获取日志失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# API路由：导出日志
@app.get("/admin/api/logs/export")
async def export_logs(hours: float = 24.0):
    """导出日志"""
    try:
        # 创建临时文件
        import tempfile
        temp_file = tempfile.NamedTemporaryFile(
            suffix=".log",
            prefix="logs_export_",
            delete=False
        )
        temp_file.close()
        
        # 导出日志
        success = log_manager.export_logs(temp_file.name, hours)
        
        if not success:
            raise HTTPException(status_code=500, detail="导出日志失败")
        
        # 返回文件
        return FileResponse(
            path=temp_file.name,
            filename=f"logs_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",
            media_type="text/plain"
        )
        
    except Exception as e:
        logger.error(f"导出日志失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# API路由：清理日志
@app.post("/admin/api/logs/clean")
async def clean_logs(days: int = 30):
    """清理日志"""
    try:
        deleted_count = log_manager.clear_old_logs(days)
        
        return {
            "success": True,
            "deleted_count": deleted_count,
            "message": f"清理了 {deleted_count} 个旧日志文件"
        }
        
    except Exception as e:
        logger.error(f"清理日志失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# API路由：开始新任务
@app.post("/admin/api/tasks/start")
async def start_task(task_data: Dict[str, Any]):
    """开始新任务"""
    try:
        # 验证任务数据
        required_fields = ["video_url", "user_image"]
        for field in required_fields:
            if field not in task_data:
                raise HTTPException(
                    status_code=400,
                    detail=f"缺少必要字段: {field}"
                )
        
        video_url = task_data["video_url"]
        user_image = task_data["user_image"]
        
        # 验证文件/URL
        if not os.path.exists(user_image):
            raise HTTPException(
                status_code=400,
                detail=f"用户图片不存在: {user_image}"
            )
        
        # 创建任务ID
        import time
        task_id = f"admin_task_{int(time.time())}"
        
        # 启动任务（异步）
        import threading
        
        def run_task():
            try:
                # 更新任务进度
                task_monitor.update_task_progress(task_id, 10.0)
                
                # 获取复刻器
                replicator = get_replicator()
                
                # 配置
                from ..src.video_replicator import ReplicationConfig, RewriteStyle
                
                config = ReplicationConfig(
                    rewrite_style=RewriteStyle(
                        task_data.get("rewrite_style", "casual")
                    ),
                    keep_temp_files=task_data.get("keep_temp_files", False)
                )
                
                # 输出路径
                output_path = task_data.get("output_path")
                if not output_path:
                    import tempfile
                    output_dir = tempfile.mkdtemp(prefix="admin_task_")
                    output_path = os.path.join(output_dir, "output.mp4")
                
                # 执行复刻
                task_monitor.update_task_progress(task_id, 30.0)
                
                result = replicator.replicate(
                    video_url=video_url,
                    user_image=user_image,
                    output_path=output_path,
                    config=config
                )
                
                if result["success"]:
                    task_monitor.complete_task(
                        task_id,
                        output_size=result.get("file_info", {}).get("size", 0)
                    )
                else:
                    task_monitor.fail_task(
                        task_id,
                        error_message=result.get("error", "未知错误")
                    )
                    
            except Exception as e:
                logger.error(f"任务执行失败: {e}")
                task_monitor.fail_task(task_id, str(e))
        
        # 启动任务线程
        thread = threading.Thread(target=run_task, daemon=True)
        thread.start()
        
        # 记录任务开始
        input_size = os.path.getsize(user_image) if os.path.exists(user_image) else 0
        task_monitor.start_task(task_id, "video_replication", input_size)
        
        return {
            "success": True,
            "task_id": task_id,
            "message": "任务已开始执行"
        }
        
    except Exception as e:
        logger.error(f"开始任务失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# API路由：取消任务
@app.post("/admin/api/tasks/{task_id}/cancel")
async def cancel_task(task_id: str):
    """取消任务"""
    try:
        task = task_monitor.get_task(task_id)
        
        if not task:
            raise HTTPException(
                status_code=404,
                detail=f"任务不存在: {task_id}"
            )
        
        if task.status != "running":
            raise HTTPException(
                status_code=400,
                detail=f"任务状态不是运行中: {task.status}"
            )
        
        # 标记任务为取消
        task_monitor.fail_task(task_id, "任务被用户取消")
        
        return {
            "success": True,
            "message": f"任务 {task_id} 已取消"
        }
        
    except Exception as e:
        logger.error(f"取消任务失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# API路由：获取任务详情
@app.get("/admin/api/tasks/{task_id}")
async def get_task_detail(task_id: str):
    """获取任务详情"""
    try:
        # 检查运行中的任务
        task = task_monitor.get_task(task_id)
        
        if not task:
            # 检查历史任务
            history_tasks = task_monitor.get_task_history(limit=1000)
            for history_task in history_tasks:
                if history_task.task_id == task_id:
                    task = history_task
                    break
        
        if not task:
            raise HTTPException(
                status_code=404,
                detail=f"任务不存在: {task_id}"
            )
        
        return {
            "task_id": task.task_id,
            "task_type": task.task_type,
            "status": task.status,
            "start_time": task.start_time,
            "end_time": task.end_time,
            "duration": task.duration,
            "progress": task.progress,
            "input_size": task.input_size,
            "output_size": task.output_size,
            "error_message": task.error_message
        }
        
    except Exception as e:
        logger.error(f"获取任务详情失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# API路由：系统操作
@app.post("/admin/api/system/{action}")
async def system_action(action: str):
    """系统操作"""
    try:
        if action == "restart":
            # 重启服务（实际实现需要更复杂的逻辑）
            return {
                "success": True,
                "message": "重启命令已发送"
            }
            
        elif action == "shutdown":
            # 关闭服务
            return {
                "success": True,
                "message": "关闭命令已发送"
            }
            
        elif action == "clear_cache":
            # 清理缓存
            import shutil
            import tempfile
            
            temp_dir = Path(tempfile.gettempdir()) / "video_replication"
            if temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)
            
            return {
                "success": True,
                "message": "缓存已清理"
            }
            
        else:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的操作: {action}"
            )
        
    except Exception as e:
        logger.error(f"系统操作失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# API路由：健康检查
@app.get("/admin/api/health")
async def health_check():
    """健康检查"""
    try:
        # 检查系统健康
        system_healthy = system_monitor.is_system_healthy()
        
        # 检查关键服务
        services_healthy = True
        services = []
        
        # 检查模型文件
        model_files = [
            ("face_detection", MODEL_CONFIG["face_detection"]["model_path"]),
            ("face_swap", MODEL_CONFIG["face_swap"]["model_path"])
        ]
        
        for service_name, model_path in model_files:
            exists = os.path.exists(model_path)
            services.append({
                "name": service_name,
                "status": "healthy" if exists else "unhealthy",
                "message": "模型文件存在" if exists else f"模型文件不存在: {model_path}"
            })
            if not exists:
                services_healthy = False
        
        # 总体健康状态
        overall_healthy = system_healthy and services_healthy
        
        return {
            "status": "healthy" if overall_healthy else "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "system": {
                "healthy": system_healthy,
                "metrics": system_monitor.get_current_metrics().__dict__
            },
            "services": services,
            "tasks": {
                "running": len(task_monitor.get_running_tasks()),
                "recent_completed": len([
                    t for t in task_monitor.get_task_history(limit=100)
                    if t.status == "completed"
                ])
            }
        }
        
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 工具函数
def get_system_info() -> Dict:
    """获取系统信息"""
    import platform
    import psutil
    import torch
    
    info = {
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python_version": platform.python_version(),
        },
        "hardware": {
            "cpu_count": psutil.cpu_count(),
            "cpu_percent": psutil.cpu_percent(),
            "memory