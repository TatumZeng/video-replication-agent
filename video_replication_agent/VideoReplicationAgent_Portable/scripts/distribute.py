"""
项目分发和发布脚本
"""

import os
import sys
import json
import shutil
import hashlib
import tempfile
import subprocess
from pathlib import Path
import argparse
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import zipfile
import tarfile

from loguru import logger

# 添加父目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_loader import get_config


class ProjectDistributor:
    """项目分发器"""
    
    def __init__(self):
        self.config = get_config()
        self.project_root = Path(__file__).parent.parent
        
    def create_release_package(self, version: Optional[str] = None, 
                             include_models: bool = True,
                             include_data: bool = False) -> str:
        """创建发布包"""
        logger.info("创建发布包")
        
        if version is None:
            version = self.config.app_version
        
        # 创建临时目录
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # 创建版本目录
            release_dir = temp_path / f"video_replication_agent_v{version}"
            release_dir.mkdir()
            
            # 复制文件
            self._copy_release_files(release_dir, include_models, include_data)
            
            # 创建版本信息
            self._create_version_info(release_dir, version)
            
            # 创建校验和
            self._create_checksums(release_dir)
            
            # 创建归档文件
            archive_path = self._create_archive(release_dir, version)
            
            # 计算文件大小
            size_mb = archive_path.stat().st_size / (1024 * 1024)
            
            logger.info(f"发布包创建完成: {archive_path} ({size_mb:.1f} MB)")
            
            return str(archive_path)
    
    def _copy_release_files(self, target_dir: Path, 
                          include_models: bool, 
                          include_data: bool):
        """复制发布文件"""
        logger.info("复制发布文件")
        
        # 必需的文件和目录
        essential_files = [
            "main.py", "run.py", "config.py", "config_loader.py",
            "requirements.txt", "README.md", "QUICK_START.md",
            "USER_GUIDE.md", "INSTALL.md", "PROJECT_SUMMARY.md",
            "PROJECT_COMPLETE.md", "FINAL_SUMMARY.md",
            "start.sh", "start.bat", "Dockerfile",
            "docker-compose.yml", "nginx.conf", ".env.example"
        ]
        
        essential_dirs = [
            "src", "api", "web_admin", "utils", "examples", "scripts"
        ]
        
        # 复制文件
        for file_name in essential_files:
            src = self.project_root / file_name
            if src.exists():
                dst = target_dir / file_name
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                logger.debug(f"复制文件: {file_name}")
        
        # 复制目录
        for dir_name in essential_dirs:
            src = self.project_root / dir_name
            if src.exists():
                dst = target_dir / dir_name
                shutil.copytree(src, dst, dirs_exist_ok=True)
                logger.debug(f"复制目录: {dir_name}")
        
        # 复制模型（可选）
        if include_models:
            models_dir = self.project_root / "models"
            if models_dir.exists():
                target_models = target_dir / "models"
                shutil.copytree(models_dir, target_models, dirs_exist_ok=True)
                logger.debug("复制模型文件")
        
        # 复制数据（可选）
        if include_data:
            data_dir = self.project_root / "data"
            if data_dir.exists():
                target_data = target_dir / "data"
                shutil.copytree(data_dir, target_data, dirs_exist_ok=True)
                logger.debug("复制数据文件")
        
        # 创建必要的空目录
        empty_dirs = ["logs", "temp", "backups"]
        for dir_name in empty_dirs:
            (target_dir / dir_name).mkdir(exist_ok=True)
    
    def _create_version_info(self, target_dir: Path, version: str):
        """创建版本信息"""
        version_info = {
            "version": version,
            "build_date": datetime.now().isoformat(),
            "build_system": sys.platform,
            "python_version": sys.version,
            "dependencies": self._get_dependencies_info(),
            "features": self._get_features_info(),
            "system_requirements": self._get_system_requirements()
        }
        
        version_file = target_dir / "VERSION.json"
        with open(version_file, 'w', encoding='utf-8') as f:
            json.dump(version_info, f, indent=2, ensure_ascii=False)
        
        # 创建简单的版本文件
        simple_version = target_dir / "VERSION"
        with open(simple_version, 'w', encoding='utf-8') as f:
            f.write(f"爆款视频复刻智能体 v{version}\n")
            f.write(f"构建时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Python版本: {sys.version.split()[0]}\n")
    
    def _get_dependencies_info(self) -> Dict:
        """获取依赖信息"""
        try:
            import pkg_resources
            
            dependencies = {}
            requirements_file = self.project_root / "requirements.txt"
            
            if requirements_file.exists():
                with open(requirements_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            # 解析包名
                            package = line.split('>=')[0].split('==')[0].strip()
                            try:
                                dist = pkg_resources.get_distribution(package)
                                dependencies[package] = dist.version
                            except:
                                dependencies[package] = "未知"
            
            return dependencies
        except:
            return {}
    
    def _get_features_info(self) -> List[str]:
        """获取功能信息"""
        return [
            "视频下载（抖音、快手、TikTok等）",
            "视频分析（人脸检测、语音识别）",
            "文案重写（免费大模型）",
            "人脸替换（高质量替换）",
            "视频编辑（字幕、音频、优化）",
            "图形界面（PyQt6）",
            "API服务（RESTful API）",
            "批量处理（自动化批量）",
            "Web管理面板（实时监控）",
            "多平台支持（Windows/Linux/macOS）"
        ]
    
    def _get_system_requirements(self) -> Dict:
        """获取系统要求"""
        return {
            "minimum": {
                "os": "Windows 10 / macOS 10.15 / Ubuntu 18.04",
                "cpu": "4核心",
                "memory": "8GB RAM",
                "storage": "20GB 可用空间",
                "python": "3.8+"
            },
            "recommended": {
                "os": "Windows 11 / macOS 12+ / Ubuntu 20.04+",
                "cpu": "8核心",
                "memory": "16GB RAM",
                "storage": "50GB 可用空间",
                "gpu": "NVIDIA GPU (支持CUDA)",
                "python": "3.10+"
            }
        }
    
    def _create_checksums(self, target_dir: Path):
        """创建校验和"""
        logger.info("创建文件校验和")
        
        checksums = {}
        
        # 计算所有文件的MD5
        for file_path in target_dir.rglob("*"):
            if file_path.is_file():
                relative_path = file_path.relative_to(target_dir)
                
                try:
                    with open(file_path, 'rb') as f:
                        md5_hash = hashlib.md5()
                        for chunk in iter(lambda: f.read(4096), b""):
                            md5_hash.update(chunk)
                        
                        checksums[str(relative_path)] = md5_hash.hexdigest()
                except Exception as e:
                    logger.warning(f"计算校验和失败 {file_path}: {e}")
        
        # 保存校验和文件
        checksum_file = target_dir / "CHECKSUMS.md5"
        with open(checksum_file, 'w', encoding='utf-8') as f:
            for file_path, checksum in checksums.items():
                f.write(f"{checksum}  {file_path}\n")
        
        # 创建JSON格式的校验和
        checksum_json = target_dir / "checksums.json"
        with open(checksum_json, 'w', encoding='utf-8') as f:
            json.dump(checksums, f, indent=2, ensure_ascii=False)
    
    def _create_archive(self, source_dir: Path, version: str) -> Path:
        """创建归档文件"""
        archive_name = f"video_replication_agent_v{version}"
        
        # 确定归档格式
        if sys.platform == "win32":
            archive_format = "zip"
            archive_path = self.project_root / f"{archive_name}.zip"
        else:
            archive_format = "tar.gz"
            archive_path = self.project_root / f"{archive_name}.tar.gz"
        
        logger.info(f"创建{archive_format.upper()}归档: {archive_path}")
        
        if archive_format == "zip":
            with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in source_dir.rglob("*"):
                    if file_path.is_file():
                        arcname = file_path.relative_to(source_dir)
                        zipf.write(file_path, arcname)
        else:  # tar.gz
            import tarfile
            with tarfile.open(archive_path, 'w:gz') as tar:
                tar.add(source_dir, arcname=archive_name)
        
        return archive_path
    
    def create_installer(self, platform: str = "auto") -> Optional[str]:
        """创建安装程序"""
        logger.info(f"创建安装程序，平台: {platform}")
        
        if platform == "auto":
            platform = sys.platform
        
        if platform.startswith("win"):
            return self._create_windows_installer()
        elif platform.startswith("linux"):
            return self._create_linux_installer()
        elif platform.startswith("darwin"):
            return self._create_macos_installer()
        else:
            logger.error(f"不支持的平台: {platform}")
            return None
    
    def _create_windows_installer(self) -> Optional[str]:
        """创建Windows安装程序"""
        logger.info("创建Windows安装程序")
        
        try:
            # 检查Inno Setup
            result = subprocess.run(["iscc", "/?"], capture_output=True, text=True)
            if result.returncode != 0:
                logger.error("Inno Setup未安装或未在PATH中")
                return None
            
            # 创建ISS脚本
            version = self.config.app_version
            iss_content = self._generate_iss_script(version)
            
            iss_file = self.project_root / "installer.iss"
            with open(iss_file, 'w', encoding='utf-8') as f:
                f.write(iss_content)
            
            # 编译安装程序
            cmd = ["iscc", "installer.iss"]
            logger.info(f"执行命令: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                # 查找生成的安装程序
                installer_dir = self.project_root / "installer"
                if installer_dir.exists():
                    for file in installer_dir.glob("*.exe"):
                        size_mb = file.stat().st_size / (1024 * 1024)
                        logger.info(f"安装程序创建完成: {file.name} ({size_mb:.1f} MB)")
                        return str(file)
            
            logger.error(f"创建安装程序失败: {result.stderr}")
            return None
            
        except Exception as e:
            logger.error(f"创建Windows安装程序失败: {e}")
            return None
    
    def _generate_iss_script(self, version: str) -> str:
        """生成Inno Setup脚本"""
        return f"""; 爆款视频复刻智能体 - Inno Setup安装脚本

#define MyAppName "爆款视频复刻智能体"
#define MyAppVersion "{version}"
#define MyAppPublisher "OpenClaw AI"
#define MyAppURL "https://openclaw.ai"
#define MyAppExeName "VideoReplicationAgent.exe"

[Setup]
AppId={{{{MyAppName}}}-{{MyAppVersion}}
AppName={{#MyAppName}}
AppVersion={{#MyAppVersion}}
AppPublisher={{#MyAppPublisher}}
AppPublisherURL={{#MyAppURL}}
AppSupportURL={{#MyAppURL}}
AppUpdatesURL={{#MyAppURL}}
DefaultDirName={{autopf}}\{{#MyAppName}}
DefaultGroupName={{#MyAppName}}
AllowNoIcons=yes
LicenseFile=LICENSE
OutputDir=installer
OutputBaseFilename=VideoReplicationAgent_Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "chinese"; MessagesFile: "compiler:Languages\\Chinese.isl"

[Tasks]
Name: "desktopicon"; Description: "{{cm:CreateDesktopIcon}}"; GroupDescription: "{{cm:AdditionalIcons}}"; Flags: unchecked
Name: "quicklaunchicon"; Description: "{{cm:CreateQuickLaunchIcon}}"; GroupDescription: "{{cm:AdditionalIcons}}"; Flags: unchecked; OnlyBelowVersion: 6.1

[Files]
Source: "dist\\VideoReplicationAgent\\*"; DestDir: "{{app}}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "models\\*"; DestDir: "{{app}}\\models"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "data\\*"; DestDir: "{{app}}\\data"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "examples\\*"; DestDir: "{{app}}\\examples"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{{group}}\{{#MyAppName}}"; Filename: "{{app}}\{{#MyAppExeName}}"
Name: "{{group}}\{{cm:UninstallProgram,{{#MyAppName}}}}"; Filename: "{{uninstallexe}}"
Name: "{{autodesktop}}\{{#MyAppName}}"; Filename: "{{app}}\{{#MyAppExeName}}"; Tasks: desktopicon
Name: "{{userappdata}}\Microsoft\\Internet Explorer\\Quick Launch\\{{#MyAppName}}"; Filename: "{{app}}\{{#MyAppExeName}}"; Tasks: quicklaunchicon

[Run]
Filename: "{{app}}\{{#MyAppExeName}}"; Description: "{{cm:LaunchProgram,{{#StringChange(MyAppName, '&', '&&')}}}}"; Flags: nowait postinstall skipifsilent

[Code]
function InitializeSetup(): Boolean;
begin
  Result := True;
  // 检查Python是否安装
  if not RegKeyExists(HKEY_LOCAL_MACHINE, 'SOFTWARE\\Python\\PythonCore\\3.8\\InstallPath') and
     not RegKeyExists(HKEY_LOCAL_MACHINE, 'SOFTWARE\\Python\\PythonCore\\3.9\\InstallPath') and
     not RegKeyExists(HKEY_LOCAL_MACHINE, 'SOFTWARE\\Python\\PythonCore\\3.10\\InstallPath') and
     not RegKeyExists(HKEY_LOCAL_MACHINE, 'SOFTWARE\\Python\\PythonCore\\3.11\\InstallPath') then
  begin
    if MsgBox('未检测到Python 3.8+，是否继续安装？', mbConfirmation, MB_YESNO) = IDNO then
      Result := False;
  end;
end;
"""
    
    def _create_linux_installer(self) -> Optional[str]:
        """创建Linux安装程序"""
        logger.info("创建Linux安装程序")
        
        try:
            version = self.config.app_version
            
            # 创建DEB包脚本
            deb_script = self._generate_deb_script(version)
            
            deb_dir = self.project_root / "debian"
            deb_dir.mkdir(exist_ok=True)
            
            # 创建control文件
            control_file = deb_dir / "control"
            with open(control_file, 'w', encoding='utf-8') as f:
                f.write(deb_script)
            
            # 创建安装脚本
            install_script = self.project_root / "install_linux.sh"
            install_content = self._generate_linux_install_script(version)
            
            with open(install_script, 'w', encoding='utf-8') as f:
                f.write(install_content)
            
            install_script.chmod(0o755)
            
            logger.info(f"Linux安装脚本创建完成: {install_script}")
            return str(install_script)
            
        except Exception as e:
            logger.error(f"创建Linux安装程序失败: {e}")
            return None
    
    def _generate_deb_script(self, version: str) -> str:
        """生成DEB包脚本"""
        return f"""Package: video-replication-agent
Version: {version}
Section: video
Priority: optional
Architecture: all
Depends: python3 (>= 3.8), python3-pip, ffmpeg
Maintainer: OpenClaw AI <support@openclaw.ai>
Description: 爆款视频复刻智能体
 一个完整的视频处理系统，能够自动下载、分析、修改和复刻热门视频。
 支持人脸替换、文案重写、视频编辑等功能。
Homepage: https://openclaw.ai
"""
    
    def _generate_linux_install_script(self, version: str)