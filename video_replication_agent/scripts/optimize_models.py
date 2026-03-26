            "python_version": platform.python_version(),
            "cpu_count": psutil.cpu_count(),
            "memory_total_gb": psutil.virtual_memory().total / (1024**3),
            "memory_available_gb": psutil.virtual_memory().available / (1024**3)
        }
        
        # GPU信息
        try:
            import torch
            info["cuda_available"] = torch.cuda.is_available()
            if info["cuda_available"]:
                info["cuda_version"] = torch.version.cuda
                info["gpu_count"] = torch.cuda.device_count()
                info["gpu_names"] = [torch.cuda.get_device_name(i) for i in range(info["gpu_count"])]
        except:
            info["cuda_available"] = False
        
        return info
    
    def _get_optimization_recommendations(self) -> List[Dict]:
        """获取优化推荐"""
        recommendations = []
        
        # 检查系统配置
        sys_info = self._get_system_info()
        
        # GPU优化推荐
        if sys_info.get("cuda_available"):
            recommendations.append({
                "area": "GPU加速",
                "suggestion": "启用CUDA加速可以大幅提升处理速度",
                "improvement": "2-10倍速度提升",
                "command": "在config.json中设置: models.face_detection.provider = 'CUDAExecutionProvider'"
            })
        else:
            recommendations.append({
                "area": "CPU优化",
                "suggestion": "使用多线程和模型量化优化CPU性能",
                "improvement": "30-50%速度提升",
                "command": "python scripts/optimize_models.py --quantize --threads 4"
            })
        
        # 内存优化推荐
        if sys_info["memory_total_gb"] < 8:
            recommendations.append({
                "area": "内存优化",
                "suggestion": "系统内存较小，建议使用轻量级模型",
                "improvement": "减少内存使用50%",
                "command": "python scripts/optimize_models.py --face-size small --quantize"
            })
        
        # 模型优化推荐
        recommendations.extend([
            {
                "area": "人脸检测",
                "suggestion": "根据需求选择模型大小：small(快)、medium(平衡)、large(准)",
                "improvement": "small: 2倍速度，large: 20%精度提升",
                "command": "python scripts/optimize_models.py --face-size medium"
            },
            {
                "area": "人脸替换",
                "suggestion": "调整融合比例和质量设置平衡速度和质量",
                "improvement": "调整融合比例可提升速度30%",
                "command": "在config.json中设置: face_swap.blend_ratio = 0.7"
            },
            {
                "area": "文本生成",
                "suggestion": "使用模型量化减少内存使用",
                "improvement": "减少内存使用50%，速度提升20%",
                "command": "python scripts/optimize_models.py --quantize-text"
            }
        ])
        
        return recommendations


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="模型优化工具")
    parser.add_argument("--face-size", choices=["small", "medium", "large"], 
                       default="medium", help="人脸检测模型大小")
    parser.add_argument("--face-quality", choices=["fast", "balanced", "quality"],
                       default="balanced", help="人脸替换质量")
    parser.add_argument("--quantize", action="store_true", help="量化模型")
    parser.add_argument("--quantize-text", action="store_true", help="量化文本模型")
    parser.add_argument("--prune", action="store_true", help="剪枝模型")
    parser.add_argument("--benchmark", action="store_true", help="运行基准测试")
    parser.add_argument("--iterations", type=int, default=10, help="基准测试迭代次数")
    parser.add_argument("--report", action="store_true", help="生成优化报告")
    parser.add_argument("--all", action="store_true", help="执行所有优化")
    
    args = parser.parse_args()
    
    # 设置日志
    from loguru import logger
    logger.remove()
    logger.add(sys.stderr, level="INFO")
    
    print("=" * 60)
    print("爆款视频复刻智能体 - 模型优化工具")
    print("=" * 60)
    
    optimizer = ModelOptimizer()
    
    try:
        if args.all or args.face_size:
            optimizer.optimize_face_detection(args.face_size)
        
        if args.all or args.face_quality:
            optimizer.optimize_face_swap(args.face_quality)
        
        if args.all or args.quantize or args.quantize_text or args.prune:
            optimizer.optimize_text_model(
                quantization=args.quantize or args.quantize_text,
                pruning=args.prune
            )
        
        if args.all or args.benchmark:
            optimizer.benchmark_models(args.iterations)
        
        if args.all or args.report:
            optimizer.create_optimization_report()
        
        if not any([args.all, args.face_size, args.face_quality, args.quantize, 
                   args.quantize_text, args.prune, args.benchmark, args.report]):
            parser.print_help()
        
        print("\n优化完成! 🎉")
        
    except KeyboardInterrupt:
        print("\n用户中断操作")
    except Exception as e:
        logger.error(f"优化失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()