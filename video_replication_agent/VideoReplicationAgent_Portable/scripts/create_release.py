"""
创建发布版本脚本
"""

import os
import sys
import json
import shutil
import subprocess
import tempfile
import zipfile
import tarfile
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import argparse

from loguru import logger

# 添加父目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_loader import get_config


class ReleaseCreator:
    """发布版本创建器"""
    
    def __init__(self):
        self.config = get_config()
        self.version = self.config.app_version
        self.release_dir = Path("releases")
        self.release_dir.mkdir(exist_ok=True)
        
    def create_source_release(self) -> Optional[str]:
        """创建源代码发布"""
        logger.info(f"创建源代码发布 v{self.version}")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        release_name = f"video_replication_agent_v{self.version}_{timestamp}_source"
        
        try:
            # 创建临时目录
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                # 复制源代码
                self._copy_source_files(temp_path)
                
                # 创建版本信息
                self._create_version_info(temp_path)
                
                # 创建归档文件
                archive_path = self.release_dir / f"{release_name}.zip"
                
                with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for file_path in temp_path.rglob("*"):
                        if file_path.is_file():
                            arcname = file_path.relative_to(temp_path)
                            zipf.write(file_path, arcname)
                
                size_mb = archive_path.stat().st_size / (1024 * 1024)
                logger.info(f"源代码发布创建完成: {archive_path} ({size_mb:.2f} MB)")
                
                return str(archive_path)
                
        except Exception as e:
            logger.error(f"创建源代码发布失败: {e}")
            return None
    
    def create_executable_release(self, platform: str = "auto") -> Optional[str]:
        """创建可执行文件发布"""
        logger.info(f"创建可执行文件发布 v{self.version}")
        
        # 确定平台
        if platform == "auto":
            import platform
            system = platform.system().lower()
            if system == "windows":
                platform = "windows"
            elif system == "linux":
                platform = "linux"
            elif system == "darwin":
                platform = "macos"
            else:
                platform = "unknown"
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        release_name = f"video_replication_agent_v{self.version}_{timestamp}_{platform}"
        
        try:
            # 构建可执行文件
            if not self._build_executable(platform):
                logger.error("构建可执行文件失败")
                return None
            
            # 创建临时目录
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                # 复制可执行文件和必要文件
                self._copy_executable_files(temp_path, platform)
                
                # 创建版本信息
                self._create_version_info(temp_path)
                
                # 创建安装说明
                self._create_install_instructions(temp_path, platform)
                
                # 创建归档文件
                if platform == "windows":
                    archive_path = self.release_dir / f"{release_name}.zip"
                    with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        for file_path in temp_path.rglob("*"):
                            if file_path.is_file():
                                arcname = file_path.relative_to(temp_path)
                                zipf.write(file_path, arcname)
                else:
                    archive_path = self.release_dir / f"{release_name}.tar.gz"
                    with tarfile.open(archive_path, 'w:gz') as tar:
                        tar.add(temp_path, arcname=release_name)
                
                size_mb = archive_path.stat().st_size / (1024 * 1024)
                logger.info(f"可执行文件发布创建完成: {archive_path} ({size_mb:.2f} MB)")
                
                return str(archive_path)
                
        except Exception as e:
            logger.error(f"创建可执行文件发布失败: {e}")
            return None
    
    def create_docker_release(self) -> Optional[str]:
        """创建Docker发布"""
        logger.info(f"创建Docker发布 v{self.version}")
        
        try:
            # 构建Docker镜像
            if not self._build_docker_image():
                logger.error("构建Docker镜像失败")
                return None
            
            # 保存Docker镜像
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_name = f"openclaw/video-replication-agent:{self.version}"
            tar_path = self.release_dir / f"video_replication_agent_v{self.version}_{timestamp}_docker.tar"
            
            cmd = ["docker", "save", "-o", str(tar_path), image_name]
            
            logger.info(f"执行命令: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                size_mb = tar_path.stat().st_size / (1024 * 1024)
                logger.info(f"Docker发布创建完成: {tar_path} ({size_mb:.2f} MB)")
                
                # 压缩文件
                gz_path = Path(f"{tar_path}.gz")
                with open(tar_path, 'rb') as f_in:
                    import gzip
                    with gzip.open(gz_path, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                
                tar_path.unlink()  # 删除未压缩的文件
                
                size_mb = gz_path.stat().st_size / (1024 * 1024)
                logger.info(f"Docker发布压缩完成: {gz_path} ({size_mb:.2f} MB)")
                
                return str(gz_path)
            else:
                logger.error(f"保存Docker镜像失败: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"创建Docker发布失败: {e}")
            return None
    
    def create_full_release(self) -> Dict[str, Optional[str]]:
        """创建完整发布（所有格式）"""
        logger.info(f"创建完整发布 v{self.version}")
        
        releases = {
            "source": None,
            "executable_windows": None,
            "executable_linux": None,
            "executable_macos": None,
            "docker": None
        }
        
        # 源代码发布
        releases["source"] = self.create_source_release()
        
        # 可执行文件发布（当前平台）
        import platform
        current_platform = platform.system().lower()
        
        if current_platform == "windows":
            releases["executable_windows"] = self.create_executable_release("windows")
        elif current_platform == "linux":
            releases["executable_linux"] = self.create_executable_release("linux")
        elif current_platform == "darwin":
            releases["executable_macos"] = self.create_executable_release("macos")
        
        # Docker发布
        releases["docker"] = self.create_docker_release()
        
        # 创建发布清单
        self._create_release_manifest(releases)
        
        return releases
    
    def _copy_source_files(self, target_dir: Path):
        """复制源代码文件"""
        logger.info("复制源代码文件...")
        
        # 要包含的文件和目录
        include_patterns = [
            "*.py",
            "*.md",
            "*.txt",
            "*.json",
            "*.yaml",
            "*.yml",
            "*.sh",
            "*.bat",
            "Dockerfile",
            "docker-compose.yml",
            "nginx.conf",
            ".env.example"
        ]
        
        include_dirs = [
            "src",
            "api",
            "web_admin",
            "examples",
            "tests",
            "utils",
            "monitor",
            "scripts"
        ]
        
        exclude_patterns = [
            "__pycache__",
            "*.pyc",
            "*.pyo",
            "*.pyd",
            ".git",
            ".vscode",
            ".idea",
            "venv",
            "env",
            "node_modules",
            "dist",
            "build",
            "*.egg-info"
        ]
        
        # 复制文件
        for pattern in include_patterns:
            for file in Path(".").glob(pattern):
                if not any(exclude in str(file) for exclude in exclude_patterns):
                    target_file = target_dir / file
                    target_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(file, target_file)
        
        # 复制目录
        for dir_name in include_dirs:
            src_dir = Path(dir_name)
            if src_dir.exists():
                target_subdir = target_dir / dir_name
                shutil.copytree(src_dir, target_subdir, 
                              ignore=shutil.ignore_patterns(*exclude_patterns),
                              dirs_exist_ok=True)
        
        logger.info("源代码文件复制完成")
    
    def _copy_executable_files(self, target_dir: Path, platform: str):
        """复制可执行文件"""
        logger.info(f"复制可执行文件 ({platform})...")
        
        # 复制可执行文件
        if platform == "windows":
            exe_source = Path("dist") / "VideoReplicationAgent.exe"
            if exe_source.exists():
                shutil.copy2(exe_source, target_dir / "VideoReplicationAgent.exe")
            else:
                logger.warning(f"可执行文件不存在: {exe_source}")
        else:
            # Linux/macOS
            exe_source = Path("dist") / "VideoReplicationAgent"
            if exe_source.exists():
                shutil.copy2(exe_source, target_dir / "video_replication_agent")
                # 设置执行权限
                (target_dir / "video_replication_agent").chmod(0o755)
        
        # 复制必要的数据文件
        data_dirs = ["models", "data", "web_admin"]
        for dir_name in data_dirs:
            src_dir = Path(dir_name)
            if src_dir.exists():
                target_subdir = target_dir / dir_name
                shutil.copytree(src_dir, target_subdir, dirs_exist_ok=True)
        
        # 复制配置文件
        config_files = ["config.example.json", "config.example.yaml", ".env.example"]
        for file in config_files:
            src_file = Path(file)
            if src_file.exists():
                shutil.copy2(src_file, target_dir / file)
        
        # 复制文档
        doc_files = ["README.md", "USER_GUIDE.md", "INSTALL.md", "LICENSE"]
        for file in doc_files:
            src_file = Path(file)
            if src_file.exists():
                shutil.copy2(src_file, target_dir / file)
        
        logger.info("可执行文件复制完成")
    
    def _create_version_info(self, target_dir: Path):
        """创建版本信息文件"""
        version_info = {
            "version": self.version,
            "build_date": datetime.now().isoformat(),
            "build_system": sys.platform,
            "python_version": sys.version,
            "dependencies": self._get_dependencies_info()
        }
        
        version_file = target_dir / "VERSION.json"
        with open(version_file, 'w', encoding='utf-8') as f:
            json.dump(version_info, f, indent=2, ensure_ascii=False)
        
        logger.info(f"版本信息文件创建完成: {version_file}")
    
    def _create_install_instructions(self, target_dir: Path, platform: str):
        """创建安装说明"""
        if platform == "windows":
            instructions = """# 爆款视频复刻智能体 - Windows 安装说明

## 快速开始

1. 解压下载的ZIP文件到任意目录
2. 双击运行 `VideoReplicationAgent.exe`
3. 按照界面提示操作

## 详细安装

### 系统要求
- Windows 10 或更高版本
- 8GB 内存（推荐16GB）
- 10GB 可用磁盘空间
- NVIDIA GPU（可选，用于加速）

### 首次运行
1. 程序会自动下载必要的模型文件（约1-2GB）
2. 请确保网络连接稳定
3. 下载完成后即可开始使用

### 使用方式
- 图形界面：直接运行程序
- 命令行：打开命令提示符，进入程序目录，运行：
  ```
  VideoReplicationAgent.exe cli --url "视频链接" --image "用户图片.jpg"
  ```

### 常见问题
1. 如果程序无法启动，请安装 [Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)
2. 如果模型下载失败，请检查网络连接或防火墙设置
3. 如需技术支持，请访问项目GitHub页面

## 更新
- 新版本发布时，请下载最新版本并替换旧文件
- 配置文件和数据会自动迁移

祝您使用愉快！ 🎬
"""
            filename = "INSTALL_WINDOWS.md"
            
        elif platform == "linux":
            instructions = """# 爆款视频复刻智能体 - Linux 安装说明

## 快速开始

1. 解压下载的tar.gz文件：
   ```bash
   tar -xzf video_replication_agent_*.tar.gz
   cd video_replication_agent_*
   ```

2. 运行程序：
   ```bash
   ./video_replication_agent
   ```

3. 按照界面提示操作

## 详细安装

### 系统要求
- Ubuntu 20.04 或更高版本 / CentOS 8 或更高版本
- 8GB 内存（推荐16GB）
- 10GB 可用磁盘空间
- NVIDIA GPU（可选，需要安装CUDA）

### 依赖安装
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y python3 python3-pip ffmpeg

# CentOS/RHEL
sudo yum install -y python3 python3-pip ffmpeg
```

### 首次运行
1. 程序会自动下载必要的模型文件（约1-2GB）
2. 请确保网络连接稳定
3. 下载完成后即可开始使用

### 使用方式
- 图形界面：直接运行程序（需要GUI环境）
- 命令行：运行：
  ```bash
  ./video_replication_agent cli --url "视频链接" --image "用户图片.jpg"
  ```
- 服务模式：运行：
  ```bash
  ./video_replication_agent service
  ```

### 系统服务（可选）
```bash
# 创建服务文件
sudo cp video_replication_agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable video_replication_agent
sudo systemctl start video_replication_agent
```

## 更新
- 新版本发布时，请下载最新版本并替换旧文件
- 配置文件和数据会自动迁移

祝您使用愉快！ 🎬
"""
            filename = "INSTALL_LINUX.md"
            
        else:  # macOS
            instructions = """# 爆款视频复刻智能体 - macOS 安装说明

## 快速开始

1. 解压下载的tar.gz文件：
   ```bash
   tar -xzf video_replication_agent_*.tar.gz
   cd video_replication_agent_*
   ```

2. 运行程序：
   ```bash
   ./video_replication_agent
   ```

3. 按照界面提示操作

## 详细安装

### 系统要求
- macOS 11.0 (Big Sur) 或更高版本
- 8GB 内存（推荐16GB）
- 10GB 可用磁盘空间
- Apple Silicon (M1/M2) 或 Intel 处理器

### 依赖安装
```bash
# 安装Homebrew（如果未安装）
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 安装必要工具
brew install python3 ffmpeg
```

### 首次运行
1. 程序会自动下载必要的模型文件（约1-2GB）
2. 请确保网络连接稳定
3. 下载完成后即可开始使用

### 使用方式
- 图形界面：直接运行程序
- 命令行：运行：
  ```bash
  ./video_replication_agent cli --url "视频链接" --image "用户图片.jpg"
  ```
- 服务模式：运行：
  ```bash
  ./video_replication_agent service
  ```

### 安全设置
首次运行时，macOS可能会阻止程序运行：
1. 前往"系统偏好设置" > "安全性与隐私"
2. 点击"仍要打开"
3. 输入管理员密码确认

## 更新
- 新版本发布时，请下载最新版本并替换旧文件
- 配置文件和数据会自动迁移

祝您使用愉快！ 🎬
"""
            filename = "INSTALL_MACOS.md"
        
        install_file = target_dir / filename
        with open(install_file, 'w', encoding='utf-8') as f:
            f.write(instructions)
        
        logger.info(f"安装说明文件创建完成: {install_file}")
    
    def _get_dependencies_info(self) -> Dict:
        """获取依赖信息"""
        try:
            import pkg_resources
            
            dependencies = {}
            for dist in pkg_resources.working_set:
                dependencies[dist.key] = dist.version
            
            return dependencies
        except:
            return {}
    
    def _build_executable(self, platform: str) -> bool:
        """构建可执行文件"""
        logger.info(f"构建可执行文件 ({platform})...")
        
        try:
            # 清理之前的构建
            build_dirs = ["build", "dist"]
            for dir_name in build_dirs:
                dir_path = Path(dir_name)
                if dir_path.exists():
                    shutil.rm