"""
基本使用示例
"""

import sys
from pathlib import Path

# 添加父目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.video_replicator import VideoReplicator, ReplicationConfig, RewriteStyle
from src.text_rewriter import TextRewriter, RewriteConfig
from src.face_swapper import FaceSwapper
from src.video_editor import VideoEditor


def example_text_rewrite():
    """文案重写示例"""
    print("=" * 60)
    print("文案重写示例")
    print("=" * 60)
    
    # 创建重写器
    rewriter = TextRewriter(use_local_model=True)
    
    # 原始文案
    original_text = "这个产品真的很好用，我非常喜欢它的设计，外观漂亮，使用起来也很开心，对我来说很重要。"
    
    print(f"原始文案: {original_text}")
    print()
    
    # 尝试不同风格的重写
    styles = ["humorous", "formal", "casual", "persuasive"]
    
    for style_name in styles:
        print(f"\n{style_name.upper()} 风格:")
        
        try:
            result = rewriter.rewrite(
                original_text,
                RewriteConfig(style=RewriteStyle(style_name))
            )
            
            print(f"重写后: {result['rewritten_text']}")
            print(f"关键词: {', '.join(result['keywords'])}")
            print(f"相似度: {result['similarity_score']:.2f}")
            
        except Exception as e:
            print(f"重写失败: {e}")
    
    print()


def example_face_swap():
    """人脸替换示例"""
    print("=" * 60)
    print("人脸替换示例")
    print("=" * 60)
    
    # 注意：需要实际的图片和视频文件
    source_image = "examples/data/source_face.jpg"
    target_video = "examples/data/target_video.mp4"
    output_video = "examples/output/face_swapped.mp4"
    
    # 检查文件是否存在
    if not Path(source_image).exists():
        print(f"源图片不存在: {source_image}")
        print("请准备测试图片")
        return
    
    if not Path(target_video).exists():
        print(f"目标视频不存在: {target_video}")
        print("请准备测试视频")
        return
    
    # 创建输出目录
    Path("examples/output").mkdir(exist_ok=True)
    
    # 创建人脸替换器
    swapper = FaceSwapper()
    
    try:
        print("初始化人脸替换模型...")
        swapper.initialize()
        
        print("开始人脸替换...")
        result = swapper.swap_faces_in_video(
            source_image_path=source_image,
            target_video_path=target_video,
            output_video_path=output_video
        )
        
        print(f"人脸替换完成!")
        print(f"输出文件: {output_video}")
        print(f"处理帧数: {result.get('processed_frames', 0)}/{result.get('total_frames', 0)}")
        
    except Exception as e:
        print(f"人脸替换失败: {e}")
    
    print()


def example_video_edit():
    """视频编辑示例"""
    print("=" * 60)
    print("视频编辑示例")
    print("=" * 60)
    
    # 注意：需要实际的视频文件
    input_video = "examples/data/input_video.mp4"
    output_video = "examples/output/edited_video.mp4"
    
    if not Path(input_video).exists():
        print(f"输入视频不存在: {input_video}")
        print("请准备测试视频")
        return
    
    # 创建输出目录
    Path("examples/output").mkdir(exist_ok=True)
    
    # 创建视频编辑器
    editor = VideoEditor()
    
    # 准备字幕
    subtitles = [
        {"text": "欢迎观看本视频", "start": 0, "end": 3},
        {"text": "这是第一段字幕", "start": 3, "end": 6},
        {"text": "这是第二段字幕", "start": 6, "end": 9},
        {"text": "谢谢观看", "start": 9, "end": 12}
    ]
    
    try:
        print("开始视频编辑...")
        result = editor.edit_video(
            video_path=input_video,
            output_path=output_video,
            subtitles=subtitles
        )
        
        print(f"视频编辑完成!")
        print(f"输出文件: {output_video}")
        print(f"文件大小: {result['file_size'] / 1024 / 1024:.2f} MB")
        
    except Exception as e:
        print(f"视频编辑失败: {e}")
    
    print()


def example_full_replication():
    """完整视频复刻示例"""
    print("=" * 60)
    print("完整视频复刻示例")
    print("=" * 60)
    
    # 测试数据
    video_url = "https://www.douyin.com/video/123"  # 示例URL
    user_image = "examples/data/user_face.jpg"
    output_path = "examples/output/replicated_video.mp4"
    
    # 检查文件是否存在
    if not Path(user_image).exists():
        print(f"用户图片不存在: {user_image}")
        print("请准备测试图片")
        return
    
    # 创建输出目录
    Path("examples/output").mkdir(exist_ok=True)
    
    # 创建复刻器
    replicator = VideoReplicator()
    
    # 创建配置
    config = ReplicationConfig(
        rewrite_style=RewriteStyle.HUMOROUS,
        keep_temp_files=False
    )
    
    try:
        print("开始视频复刻...")
        print(f"视频链接: {video_url}")
        print(f"用户图片: {user_image}")
        
        result = replicator.replicate(
            video_url=video_url,
            user_image=user_image,
            output_path=output_path,
            config=config
        )
        
        if result['success']:
            print(f"\n视频复刻成功!")
            print(f"输出文件: {result['output_path']}")
            print(f"处理时间: {result['processing_time']:.2f}秒")
            print(f"原始标题: {result['video_info']['original_title']}")
            print(f"检测到人脸: {result['analysis']['faces_detected']}个")
            print(f"文案风格: {result['rewrite']['style']}")
        else:
            print(f"\n视频复刻失败: {result.get('error', '未知错误')}")
        
    except Exception as e:
        print(f"视频复刻失败: {e}")
    
    print()


def example_batch_replication():
    """批量视频复刻示例"""
    print("=" * 60)
    print("批量视频复刻示例")
    print("=" * 60)
    
    # 测试数据
    video_urls = [
        "https://www.douyin.com/video/123",
        "https://www.douyin.com/video/456",
        "https://www.douyin.com/video/789"
    ]
    
    user_images = [
        "examples/data/user1.jpg",
        "examples/data/user2.jpg",
        "examples/data/user3.jpg"
    ]
    
    output_dir = "examples/output/batch"
    
    # 检查文件是否存在
    for img in user_images:
        if not Path(img).exists():
            print(f"用户图片不存在: {img}")
            print("请准备测试图片")
            return
    
    # 创建输出目录
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # 创建复刻器
    replicator = VideoReplicator()
    
    try:
        print(f"开始批量处理 {len(video_urls)} 个视频...")
        
        result = replicator.batch_replicate(
            video_urls=video_urls,
            user_images=user_images,
            output_dir=output_dir
        )
        
        print(f"\n批量处理完成!")
        print(f"总计: {result['total']} 个视频")
        print(f"成功: {result['successful']} 个")
        print(f"失败: {result['failed']} 个")
        print(f"成功率: {result['success_rate']:.2%}")
        
        # 显示详细结果
        for i, task_result in enumerate(result['results']):
            if task_result['success']:
                print(f"  任务{i+1}: 成功 - {task_result['output_path']}")
            else:
                print(f"  任务{i+1}: 失败 - {task_result.get('error', '未知错误')}")
        
    except Exception as e:
        print(f"批量处理失败: {e}")
    
    print()


def main():
    """主函数"""
    print("爆款视频复刻智能体 - 使用示例")
    print("=" * 60)
    
    # 运行示例
    example_text_rewrite()
    example_face_swap()
    example_video_edit()
    example_full_replication()
    example_batch_replication()
    
    print("所有示例执行完成!")
    print("\n使用说明:")
    print("1. 确保已安装所有依赖: pip install -r requirements.txt")
    print("2. 准备测试数据: 将视频和图片放入 examples/data/ 目录")
    print("3. 运行完整示例: python examples/basic_usage.py")
    print("4. 使用命令行: python main.py --url 视频链接 --image 用户图片")
    print("5. 使用GUI: python main.py --gui")


if __name__ == "__main__":
    main()