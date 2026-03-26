"""
API服务模块
提供RESTful API接口
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import tempfile
import os
from pathlib import Path

from loguru import logger
from src.video_replicator import VideoReplicator, ReplicationConfig, RewriteStyle
from src.face_swapper import FaceSwapConfig
from src.video_editor import VideoEditConfig

# 创建FastAPI应用
app = FastAPI(
    title="爆款视频复刻智能体API",
    description="提供视频复刻、人脸替换、文案重写等功能的RESTful API",
    version="1.0.0"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化复刻器
replicator = VideoReplicator()


# 数据模型
class VideoReplicateRequest(BaseModel):
    video_url: str
    user_image_url: Optional[str] = None
    rewrite_style: str = "casual"
    enable_face_swap: bool = True
    enable_subtitles: bool = True
    keep_temp_files: bool = False


class BatchReplicateRequest(BaseModel):
    tasks: List[VideoReplicateRequest]


class FaceSwapRequest(BaseModel):
    source_image_url: str
    target_video_url: str
    blend_ratio: float = 0.8


class TextRewriteRequest(BaseModel):
    text: str
    style: str = "casual"
    max_length: int = 500


# 健康检查
@app.get("/")
async def root():
    return {
        "service": "爆款视频复刻智能体API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


# 视频复刻API
@app.post("/api/v1/replicate")
async def replicate_video(request: VideoReplicateRequest):
    """
    复刻视频
    
    Args:
        request: 复刻请求参数
        
    Returns:
        复刻结果
    """
    try:
        logger.info(f"收到视频复刻请求: {request.video_url}")
        
        # 创建配置
        config = ReplicationConfig(
            rewrite_style=RewriteStyle(request.rewrite_style),
            swap_faces=request.enable_face_swap,
            edit_video=request.enable_subtitles,
            keep_temp_files=request.keep_temp_files
        )
        
        # 执行复刻
        result = replicator.replicate(
            video_url=request.video_url,
            user_image=request.user_image_url,
            config=config
        )
        
        if result['success']:
            return {
                "success": True,
                "data": {
                    "output_path": result['output_path'],
                    "processing_time": result['processing_time'],
                    "video_info": result['video_info'],
                    "file_info": result['file_info']
                }
            }
        else:
            raise HTTPException(status_code=500, detail=result.get('error', '复刻失败'))
            
    except Exception as e:
        logger.error(f"视频复刻API错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/replicate/upload")
async def replicate_video_upload(
    video_file: UploadFile = File(...),
    image_file: UploadFile = File(...),
    rewrite_style: str = Form("casual"),
    enable_face_swap: bool = Form(True),
    enable_subtitles: bool = Form(True)
):
    """
    上传文件进行视频复刻
    
    Args:
        video_file: 视频文件
        image_file: 用户图片文件
        rewrite_style: 文案风格
        enable_face_swap: 是否启用人脸替换
        enable_subtitles: 是否启用字幕
        
    Returns:
        复刻结果
    """
    try:
        # 创建临时目录
        with tempfile.TemporaryDirectory() as temp_dir:
            # 保存上传的文件
            video_path = os.path.join(temp_dir, video_file.filename)
            image_path = os.path.join(temp_dir, image_file.filename)
            
            with open(video_path, "wb") as f:
                f.write(await video_file.read())
            
            with open(image_path, "wb") as f:
                f.write(await image_file.read())
            
            logger.info(f"文件上传完成: {video_file.filename}, {image_file.filename}")
            
            # 创建配置
            config = ReplicationConfig(
                rewrite_style=RewriteStyle(rewrite_style),
                swap_faces=enable_face_swap,
                edit_video=enable_subtitles,
                keep_temp_files=False
            )
            
            # 执行复刻
            result = replicator.replicate(
                video_url=video_path,  # 使用本地文件路径
                user_image=image_path,
                config=config
            )
            
            if result['success']:
                # 返回文件
                return FileResponse(
                    path=result['output_path'],
                    filename=Path(result['output_path']).name,
                    media_type='video/mp4'
                )
            else:
                raise HTTPException(status_code=500, detail=result.get('error', '复刻失败'))
                
    except Exception as e:
        logger.error(f"上传文件复刻错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 批量复刻API
@app.post("/api/v1/replicate/batch")
async def batch_replicate(request: BatchReplicateRequest):
    """
    批量复刻视频
    
    Args:
        request: 批量复刻请求
        
    Returns:
        批量处理结果
    """
    try:
        logger.info(f"收到批量复刻请求: {len(request.tasks)}个任务")
        
        # 准备数据
        video_urls = []
        user_images = []
        
        for task in request.tasks:
            video_urls.append(task.video_url)
            user_images.append(task.user_image_url)
        
        # 创建输出目录
        output_dir = tempfile.mkdtemp(prefix="batch_replicate_")
        
        # 执行批量复刻
        result = replicator.batch_replicate(
            video_urls=video_urls,
            user_images=user_images,
            output_dir=output_dir
        )
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"批量复刻API错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 人脸替换API
@app.post("/api/v1/face-swap")
async def face_swap(request: FaceSwapRequest):
    """
    人脸替换
    
    Args:
        request: 人脸替换请求
        
    Returns:
        替换结果
    """
    try:
        logger.info(f"收到人脸替换请求")
        
        # 初始化人脸替换器
        from src.face_swapper import get_swapper
        swapper = get_swapper()
        swapper.initialize()
        
        # 创建临时目录
        with tempfile.TemporaryDirectory() as temp_dir:
            # 创建输出路径
            output_path = os.path.join(temp_dir, "face_swapped.mp4")
            
            # 创建配置
            config = FaceSwapConfig(blend_ratio=request.blend_ratio)
            
            # 执行人脸替换
            result = swapper.swap_faces_in_video(
                source_image_path=request.source_image_url,
                target_video_path=request.target_video_url,
                output_video_path=output_path,
                config=config
            )
            
            # 返回文件
            return FileResponse(
                path=output_path,
                filename="face_swapped.mp4",
                media_type='video/mp4'
            )
            
    except Exception as e:
        logger.error(f"人脸替换API错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 文案重写API
@app.post("/api/v1/text-rewrite")
async def text_rewrite(request: TextRewriteRequest):
    """
    文案重写
    
    Args:
        request: 文案重写请求
        
    Returns:
        重写结果
    """
    try:
        logger.info(f"收到文案重写请求，文本长度: {len(request.text)}")
        
        # 获取重写器
        from src.text_rewriter import get_rewriter
        rewriter = get_rewriter(use_local_model=True)
        
        # 创建配置
        from src.text_rewriter import RewriteConfig, RewriteStyle
        config = RewriteConfig(
            style=RewriteStyle(request.style),
            max_length=request.max_length
        )
        
        # 执行重写
        result = rewriter.rewrite(request.text, config)
        
        return {
            "success": True,
            "data": {
                "original_text": result['original_text'],
                "rewritten_text": result['rewritten_text'],
                "keywords": result['keywords'],
                "variants": result['variants'],
                "similarity_score": result['similarity_score']
            }
        }
        
    except Exception as e:
        logger.error(f"文案重写API错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 视频分析API
@app.post("/api/v1/video-analyze")
async def video_analyze(video_url: str = Form(...)):
    """
    视频分析
    
    Args:
        video_url: 视频链接或路径
        
    Returns:
        分析结果
    """
    try:
        logger.info(f"收到视频分析请求: {video_url}")
        
        # 获取分析器
        from src.video_analyzer import get_analyzer
        analyzer = get_analyzer()
        analyzer.initialize_face_detection()
        
        # 执行分析
        result = analyzer.analyze(video_url)
        
        return {
            "success": True,
            "data": {
                "video_info": result['video_info'],
                "face_statistics": result['frame_analysis']['face_statistics'],
                "audio_text": result['audio_text'],
                "summary": result['summary']
            }
        }
        
    except Exception as e:
        logger.error(f"视频分析API错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 错误处理
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.detail
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"未处理的异常: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "内部服务器错误"
        }
    )


if __name__ == "__main__":
    # 启动API服务
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )