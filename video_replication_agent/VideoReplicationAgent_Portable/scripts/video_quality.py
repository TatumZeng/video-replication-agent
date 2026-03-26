        contrast = metrics.get("contrast", 0)
        if contrast > 50:
            score += 0.25
        elif contrast > 30:
            score += 0.2
        elif contrast > 20:
            score += 0.15
        else:
            score += 0.1
        
        # 色彩丰富度评分
        colorfulness = metrics.get("colorfulness", 0)
        if colorfulness > 50:
            score += 0.2
        elif colorfulness > 30:
            score += 0.15
        elif colorfulness > 20:
            score += 0.1
        else:
            score += 0.05
        
        return min(1.0, score)
    
    def _evaluate_audio_quality(self, metrics: Dict) -> float:
        """评估音频质量"""
        if not metrics.get("has_audio", False):
            return 0.0
        
        score = 0.0
        
        # 音量评分
        volume_mean = metrics.get("volume_mean", 0)
        if 0.1 <= volume_mean <= 0.3:  # 理想范围
            score += 0.4
        elif 0.05 <= volume_mean <= 0.5:  # 可接受范围
            score += 0.3
        elif volume_mean > 0:  # 有声音
            score += 0.2
        else:
            score += 0.1
        
        # 静音比例评分
        silence_ratio = metrics.get("silence_ratio", 0)
        if silence_ratio < 0.1:  # 静音少
            score += 0.3
        elif silence_ratio < 0.3:  # 静音适中
            score += 0.25
        elif silence_ratio < 0.5:  # 静音较多
            score += 0.2
        else:
            score += 0.15
        
        # 采样率评分
        sample_rate = metrics.get("sample_rate", 0)
        if sample_rate >= 44100:  # CD质量
            score += 0.3
        elif sample_rate >= 22050:  # 可接受
            score += 0.25
        elif sample_rate >= 11025:  # 基本
            score += 0.2
        else:
            score += 0.15
        
        return min(1.0, score)
    
    def _calculate_quality_score(self, results: Dict) -> float:
        """计算总体质量分数"""
        weights = {
            "technical": 0.4,
            "visual": 0.4,
            "audio": 0.2
        }
        
        technical_score = results.get("technical_metrics", {}).get("technical_score", 0)
        visual_score = results.get("visual_metrics", {}).get("visual_score", 0)
        audio_score = results.get("audio_metrics", {}).get("audio_score", 0)
        
        total_score = (
            technical_score * weights["technical"] +
            visual_score * weights["visual"] +
            audio_score * weights["audio"]
        )
        
        return min(1.0, total_score)
    
    def _generate_recommendations(self, results: Dict) -> List[Dict]:
        """生成优化建议"""
        recommendations = []
        
        tech_metrics = results.get("technical_metrics", {})
        visual_metrics = results.get("visual_metrics", {})
        audio_metrics = results.get("audio_metrics", {})
        
        # 分辨率建议
        width = tech_metrics.get("width", 0)
        height = tech_metrics.get("height", 0)
        
        if width < 1280 or height < 720:
            recommendations.append({
                "type": "resolution",
                "priority": "high",
                "message": f"分辨率较低 ({width}x{height})，建议提升到至少1280x720",
                "action": "使用视频编辑模块提升分辨率"
            })
        
        # 帧率建议
        fps = tech_metrics.get("fps", 0)
        if fps < 24:
            recommendations.append({
                "type": "framerate",
                "priority": "medium",
                "message": f"帧率较低 ({fps:.1f} FPS)，建议提升到至少24 FPS",
                "action": "使用视频编辑模块调整帧率"
            })
        
        # 锐度建议
        sharpness = visual_metrics.get("sharpness", 0)
        if sharpness < 20:
            recommendations.append({
                "type": "sharpness",
                "priority": "medium",
                "message": f"视频锐度较低 ({sharpness:.1f})，建议增强锐度",
                "action": "应用锐化滤镜"
            })
        
        # 亮度建议
        brightness = visual_metrics.get("brightness", 0)
        if brightness < 70 or brightness > 180:
            recommendations.append({
                "type": "brightness",
                "priority": "medium",
                "message": f"亮度可能不理想 ({brightness:.1f})，建议调整",
                "action": "调整亮度和对比度"
            })
        
        # 音频建议
        if audio_metrics.get("has_audio", False):
            volume_mean = audio_metrics.get("volume_mean", 0)
            if volume_mean < 0.05:
                recommendations.append({
                    "type": "audio_volume",
                    "priority": "high",
                    "message": "音频音量过低，建议增强",
                    "action": "使用音频增益功能"
                })
            elif volume_mean > 0.5:
                recommendations.append({
                    "type": "audio_volume",
                    "priority": "high",
                    "message": "音频音量过高，可能产生削波",
                    "action": "降低音频音量"
                })
        else:
            recommendations.append({
                "type": "audio_missing",
                "priority": "low",
                "message": "视频没有音频轨道",
                "action": "考虑添加背景音乐或配音"
            })
        
        # 比特率建议
        bitrate = tech_metrics.get("bitrate", 0)
        if bitrate < 1000:
            recommendations.append({
                "type": "bitrate",
                "priority": "medium",
                "message": f"比特率较低 ({bitrate:.0f} kbps)，可能影响质量",
                "action": "提高视频编码比特率"
            })
        
        return recommendations
    
    def optimize_video(self, input_path: str, output_path: str, 
                      target_resolution: Optional[Tuple[int, int]] = None,
                      target_fps: Optional[int] = None,
                      target_bitrate: Optional[int] = None,
                      enhance_quality: bool = True) -> bool:
        """优化视频质量"""
        logger.info(f"优化视频: {input_path} -> {output_path}")
        
        if not Path(input_path).exists():
            logger.error(f"输入视频不存在: {input_path}")
            return False
        
        try:
            from moviepy.editor import VideoFileClip, CompositeVideoClip
            import cv2
            import numpy as np
            
            # 分析原始视频
            analysis = self.analyze_video(input_path)
            
            with VideoFileClip(input_path) as clip:
                # 获取原始参数
                original_resolution = (clip.w, clip.h)
                original_fps = clip.fps
                
                # 确定目标参数
                if target_resolution is None:
                    # 基于原始分辨率选择目标
                    if original_resolution[0] < 1280:
                        target_resolution = (1280, 720)  # 提升到720p
                    else:
                        target_resolution = original_resolution
                
                if target_fps is None:
                    if original_fps < 24:
                        target_fps = 24  # 提升到标准帧率
                    else:
                        target_fps = original_fps
                
                # 应用优化
                optimized_clip = clip
                
                # 1. 调整分辨率
                if original_resolution != target_resolution:
                    logger.info(f"调整分辨率: {original_resolution} -> {target_resolution}")
                    optimized_clip = optimized_clip.resize(target_resolution)
                
                # 2. 调整帧率
                if original_fps != target_fps:
                    logger.info(f"调整帧率: {original_fps:.1f} -> {target_fps:.1f}")
                    # MoviePy会自动处理帧率
                
                # 3. 增强质量
                if enhance_quality:
                    # 锐化
                    def sharpen_frame(frame):
                        kernel = np.array([[-1, -1, -1],
                                          [-1,  9, -1],
                                          [-1, -1, -1]])
                        return cv2.filter2D(frame, -1, kernel)
                    
                    # 应用锐化
                    logger.info("应用锐化滤镜")
                    optimized_clip = optimized_clip.fl_image(sharpen_frame)
                    
                    # 调整对比度
                    def enhance_contrast(frame):
                        lab = cv2.cvtColor(frame, cv2.COLOR_RGB2LAB)
                        l, a, b = cv2.split(lab)
                        
                        # CLAHE对比度限制自适应直方图均衡化
                        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
                        l = clahe.apply(l)
                        
                        enhanced = cv2.merge([l, a, b])
                        return cv2.cvtColor(enhanced, cv2.COLOR_LAB2RGB)
                    
                    logger.info("增强对比度")
                    optimized_clip = optimized_clip.fl_image(enhance_contrast)
                
                # 4. 音频优化
                if clip.audio is not None:
                    logger.info("优化音频")
                    # 标准化音频音量
                    audio = clip.audio.volumex(1.2)  # 稍微提高音量
                    optimized_clip = optimized_clip.set_audio(audio)
                
                # 5. 写入输出文件
                logger.info(f"写入输出文件: {output_path}")
                
                # 确定编码参数
                codec = 'libx264'
                audio_codec = 'aac'
                
                # 确定比特率
                if target_bitrate is None:
                    # 基于分辨率估算比特率
                    if target_resolution[0] >= 1920:
                        target_bitrate = '5000k'  # 5 Mbps for 1080p
                    elif target_resolution[0] >= 1280:
                        target_bitrate = '2500k'  # 2.5 Mbps for 720p
                    else:
                        target_bitrate = '1000k'  # 1 Mbps for lower
                
                # 写入视频
                optimized_clip.write_videofile(
                    output_path,
                    codec=codec,
                    audio_codec=audio_codec,
                    bitrate=target_bitrate,
                    fps=target_fps,
                    preset='medium',  # 平衡速度和质量
                    threads=4,
                    logger=None  # 禁用详细日志
                )
            
            # 分析优化后的视频
            optimized_analysis = self.analyze_video(output_path)
            
            # 打印优化结果
            print("\n" + "=" * 60)
            print("视频优化结果")
            print("=" * 60)
            
            print(f"\n原始视频质量分数: {analysis.get('quality_score', 0):.2%}")
            print(f"优化后质量分数: {optimized_analysis.get('quality_score', 0):.2%}")
            
            improvement = optimized_analysis.get('quality_score', 0) - analysis.get('quality_score', 0)
            if improvement > 0:
                print(f"质量提升: +{improvement:.2%} 🎉")
            else:
                print(f"质量变化: {improvement:.2%}")
            
            print("\n技术指标对比:")
            orig_tech = analysis.get('technical_metrics', {})
            opt_tech = optimized_analysis.get('technical_metrics', {})
            
            print(f"  分辨率: {orig_tech.get('resolution', 'N/A')} -> {opt_tech.get('resolution', 'N/A')}")
            print(f"  帧率: {orig_tech.get('fps', 0):.1f} -> {opt_tech.get('fps', 0):.1f} FPS")
            print(f"  比特率: {orig_tech.get('bitrate', 0):.0f} -> {opt_tech.get('bitrate', 0):.0f} kbps")
            
            print("\n" + "=" * 60)
            
            return True
            
        except ImportError as e:
            logger.error(f"缺少依赖: {e}")
            return False
        except Exception as e:
            logger.error(f"优化视频失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def batch_optimize(self, input_dir: str, output_dir: str, 
                      recursive: bool = False, **kwargs) -> Dict:
        """批量优化视频"""
        logger.info(f"批量优化视频: {input_dir} -> {output_dir}")
        
        input_path = Path(input_dir)
        output_path = Path(output_dir)
        
        if not input_path.exists():
            logger.error(f"输入目录不存在: {input_dir}")
            return {}
        
        output_path.mkdir(parents=True, exist_ok=True)
        
        # 查找视频文件
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm']
        
        if recursive:
            video_files = []
            for ext in video_extensions:
                video_files.extend(input_path.rglob(f"*{ext}"))
                video_files.extend(input_path.rglob(f"*{ext.upper()}"))
        else:
            video_files = []
            for ext in video_extensions:
                video_files.extend(input_path.glob(f"*{ext}"))
                video_files.extend(input_path.glob(f"*{ext.upper()}"))
        
        logger.info(f"找到 {len(video_files)} 个视频文件")
        
        results = {
            "total": len(video_files),
            "success": 0,
            "failed": 0,
            "details": []
        }
        
        for i, video_file in enumerate(video_files, 1):
            logger.info(f"处理文件 {i}/{len(video_files)}: {video_file.name}")
            
            # 构建输出路径
            relative_path = video_file.relative_to(input_path)
            output_file = output_path / relative_path.with_suffix('.optimized.mp4')
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            try:
                success = self.optimize_video(
                    str(video_file),
                    str(output_file),
                    **kwargs
                )
                
                if success:
                    results["success"] += 1
                    results["details"].append({
                        "input": str(video_file),
                        "output": str(output_file),
                        "status": "success"
                    })
                else:
                    results["failed"] += 1
                    results["details"].append({
                        "input": str(video_file),
                        "output": str(output_file),
                        "status": "failed"
                    })
                    
            except Exception as e:
                logger.error(f"处理文件失败 {video_file}: {e}")
                results["failed"] += 1
                results["details"].append({
                    "input": str(video_file),
                    "output": str(output_file),
                    "status": "error",
                    "error": str(e)
                })
        
        # 打印摘要
        print("\n" + "=" * 60)
        print("批量优化完成")
        print("=" * 60)
        
        print(f"\n处理统计:")
        print(f"  总计: {results['total']}")
        print(f"  成功: {results['success']}")
        print(f"  失败: {results['failed']}")
        print(f"  成功率: {results['success']/max(1, results['total']):.1%}")
        
        if results['failed'] > 0:
            print(f"\n失败文件:")
            for detail in results['details']:
                if detail['status'] != 'success':
                    print(f"  - {detail['input']}")
        
        print("\n" + "=" * 60)
        
        return results


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="视频质量分析和优化工具")
    parser.add_argument("action", choices=["analyze", "optimize", "batch"], 
                       help="执行的操作")
    parser.add_argument("input", help="输入视频文件或目录")
    parser.add_argument("--output", help="输出视频文件或目录")
    parser.add_argument("--width", type=int, help="目标宽度")
    parser.add_argument("--height", type=int, help="目标高度")
    parser.add_argument("--fps", type=int, help="目标帧率")
    parser.add_argument("--bitrate", type=int, help="目标比特率(kbps)")
    parser.add_argument("--no-enhance", action="store_true", help="不增强质量")
    parser.add_argument("--recursive", action="store_true", help="递归处理目录")
    parser.add_argument("--json", action="store_true", help="输出JSON格式")
    
    args = parser.parse_args()
    
    # 设置日志
    from loguru import logger
    logger.remove()
    logger.add(sys.stderr, level="INFO")
    
    analyzer = VideoQualityAnalyzer()
    
    try:
        if args.action == "analyze":
            results = analyzer.analyze_video(args.input)
            
            if args.json:
                print(json.dumps(results, indent=2, ensure_ascii=False))
            else:
                print("\n" + "=" * 60)
                print("视频质量分析报告")
                print("=" * 60)
                
                # 文件信息
                print(f"\n📁 文件信息:")
                for key, value in results.get("file_info", {}).items():
                    print(f"  {key}: {value}")
                
                # 技术指标
                print(f"\n🔧 技术指标:")
                tech = results.get("technical