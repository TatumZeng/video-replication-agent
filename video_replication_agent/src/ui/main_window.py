"""
主窗口界面
"""

import sys
import os
from pathlib import Path
from typing import Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit,
    QComboBox, QCheckBox, QSpinBox, QDoubleSpinBox,
    QGroupBox, QFileDialog, QProgressBar, QMessageBox,
    QTabWidget, QListWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QPixmap, QIcon

from loguru import logger
from ...config import UI_CONFIG
from ..video_replicator import VideoReplicator, ReplicationConfig, RewriteStyle


class WorkerThread(QThread):
    """工作线程"""
    
    progress = pyqtSignal(int)
    message = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, replicator, video_url, user_image, output_path, config):
        super().__init__()
        self.replicator = replicator
        self.video_url = video_url
        self.user_image = user_image
        self.output_path = output_path
        self.config = config
    
    def run(self):
        try:
            self.message.emit("开始视频复刻...")
            
            # 执行复刻
            result = self.replicator.replicate(
                video_url=self.video_url,
                user_image=self.user_image,
                output_path=self.output_path,
                config=self.config
            )
            
            self.finished.emit(result)
            
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        
        # 初始化复刻器
        self.replicator = VideoReplicator()
        
        # 设置窗口属性
        self.setWindowTitle(UI_CONFIG["window_title"])
        self.setGeometry(100, 100, *UI_CONFIG["window_size"])
        
        # 设置样式
        self._setup_style()
        
        # 创建界面
        self._create_widgets()
        self._setup_layout()
        self._connect_signals()
        
        logger.info("GUI界面初始化完成")
    
    def _setup_style(self):
        """设置样式"""
        # 设置字体
        font = QFont("Microsoft YaHei", 10)
        self.setFont(font)
        
        # 设置样式表
        if UI_CONFIG["theme"] == "dark":
            self.setStyleSheet("""
                QMainWindow {
                    background-color: #2b2b2b;
                    color: #ffffff;
                }
                QGroupBox {
                    border: 1px solid #555;
                    border-radius: 5px;
                    margin-top: 10px;
                    padding-top: 10px;
                    font-weight: bold;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 10px;
                    padding: 0 5px 0 5px;
                }
                QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                    background-color: #3c3c3c;
                    border: 1px solid #555;
                    border-radius: 3px;
                    padding: 5px;
                    color: #ffffff;
                }
                QPushButton {
                    background-color: #4a9cff;
                    border: none;
                    border-radius: 5px;
                    padding: 8px 16px;
                    color: white;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #5aacff;
                }
                QPushButton:disabled {
                    background-color: #555;
                    color: #888;
                }
                QProgressBar {
                    border: 1px solid #555;
                    border-radius: 3px;
                    text-align: center;
                }
                QProgressBar::chunk {
                    background-color: #4a9cff;
                    border-radius: 3px;
                }
            """)
    
    def _create_widgets(self):
        """创建控件"""
        # 视频URL输入
        self.url_label = QLabel("视频链接:")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("请输入抖音、快手等视频链接")
        
        # 用户图片选择
        self.image_label = QLabel("用户图片:")
        self.image_input = QLineEdit()
        self.image_input.setPlaceholderText("选择包含人脸的图片")
        self.image_browse_btn = QPushButton("浏览...")
        
        # 输出路径选择
        self.output_label = QLabel("输出路径:")
        self.output_input = QLineEdit()
        self.output_input.setPlaceholderText("选择输出视频保存位置")
        self.output_browse_btn = QPushButton("浏览...")
        
        # 配置选项
        self._create_config_widgets()
        
        # 控制按钮
        self.start_btn = QPushButton("开始复刻")
        self.start_btn.setMinimumHeight(40)
        
        self.stop_btn = QPushButton("停止")
        self.stop_btn.setEnabled(False)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        
        # 日志显示
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        
        # 预览区域
        self.preview_label = QLabel("预览")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumHeight(200)
        self.preview_label.setStyleSheet("border: 1px solid #555; background-color: #1a1a1a;")
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: #4a9cff; font-weight: bold;")
    
    def _create_config_widgets(self):
        """创建配置控件"""
        # 重写风格
        self.style_label = QLabel("文案风格:")
        self.style_combo = QComboBox()
        for style in RewriteStyle:
            self.style_combo.addItem(style.value.capitalize(), style)
        
        # 人脸替换配置
        self.face_swap_check = QCheckBox("启用人脸替换")
        self.face_swap_check.setChecked(True)
        
        self.blend_label = QLabel("融合比例:")
        self.blend_spin = QDoubleSpinBox()
        self.blend_spin.setRange(0.1, 1.0)
        self.blend_spin.setValue(0.8)
        self.blend_spin.setSingleStep(0.1)
        
        # 字幕配置
        self.subtitle_check = QCheckBox("添加字幕")
        self.subtitle_check.setChecked(True)
        
        self.fontsize_label = QLabel("字幕字号:")
        self.fontsize_spin = QSpinBox()
        self.fontsize_spin.setRange(20, 60)
        self.fontsize_spin.setValue(40)
        
        # 临时文件
        self.keep_temp_check = QCheckBox("保留临时文件")
        self.keep_temp_check.setChecked(False)
    
    def _setup_layout(self):
        """设置布局"""
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # 输入区域
        input_group = QGroupBox("输入设置")
        input_layout = QVBoxLayout()
        
        # 视频URL
        url_layout = QHBoxLayout()
        url_layout.addWidget(self.url_label)
        url_layout.addWidget(self.url_input, 1)
        input_layout.addLayout(url_layout)
        
        # 用户图片
        image_layout = QHBoxLayout()
        image_layout.addWidget(self.image_label)
        image_layout.addWidget(self.image_input, 1)
        image_layout.addWidget(self.image_browse_btn)
        input_layout.addLayout(image_layout)
        
        # 输出路径
        output_layout = QHBoxLayout()
        output_layout.addWidget(self.output_label)
        output_layout.addWidget(self.output_input, 1)
        output_layout.addWidget(self.output_browse_btn)
        input_layout.addLayout(output_layout)
        
        input_group.setLayout(input_layout)
        main_layout.addWidget(input_group)
        
        # 配置区域
        config_group = QGroupBox("复刻配置")
        config_layout = QVBoxLayout()
        
        # 第一行配置
        config_row1 = QHBoxLayout()
        config_row1.addWidget(self.style_label)
        config_row1.addWidget(self.style_combo)
        config_row1.addStretch()
        config_row1.addWidget(self.face_swap_check)
        config_row1.addWidget(self.blend_label)
        config_row1.addWidget(self.blend_spin)
        config_layout.addLayout(config_row1)
        
        # 第二行配置
        config_row2 = QHBoxLayout()
        config_row2.addWidget(self.subtitle_check)
        config_row2.addWidget(self.fontsize_label)
        config_row2.addWidget(self.fontsize_spin)
        config_row2.addStretch()
        config_row2.addWidget(self.keep_temp_check)
        config_layout.addLayout(config_row2)
        
        config_group.setLayout(config_layout)
        main_layout.addWidget(config_group)
        
        # 控制区域
        control_layout = QHBoxLayout()
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.stop_btn)
        control_layout.addStretch()
        control_layout.addWidget(self.status_label)
        main_layout.addLayout(control_layout)
        
        # 进度条
        main_layout.addWidget(self.progress_bar)
        
        # 预览区域
        preview_group = QGroupBox("预览")
        preview_layout = QVBoxLayout()
        preview_layout.addWidget(self.preview_label)
        preview_group.setLayout(preview_layout)
        main_layout.addWidget(preview_group)
        
        # 日志区域
        log_group = QGroupBox("处理日志")
        log_layout = QVBoxLayout()
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        main_layout.addWidget(log_group)
    
    def _connect_signals(self):
        """连接信号"""
        # 按钮点击
        self.image_browse_btn.clicked.connect(self._browse_image)
        self.output_browse_btn.clicked.connect(self._browse_output)
        self.start_btn.clicked.connect(self._start_replication)
        self.stop_btn.clicked.connect(self._stop_replication)
        
        # 输入变化
        self.url_input.textChanged.connect(self._update_status)
        self.image_input.textChanged.connect(self._update_status)
    
    def _browse_image(self):
        """浏览图片"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择用户图片",
            "",
            "图片文件 (*.jpg *.jpeg *.png *.bmp)"
        )
        
        if file_path:
            self.image_input.setText(file_path)
            
            # 显示预览
            self._show_image_preview(file_path)
    
    def _browse_output(self):
        """浏览输出路径"""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存输出视频",
            "",
            "视频文件 (*.mp4 *.avi *.mov)"
        )
        
        if file_path:
            self.output_input.setText(file_path)
    
    def _show_image_preview(self, image_path):
        """显示图片预览"""
        try:
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                # 缩放以适应预览区域
                scaled_pixmap = pixmap.scaled(
                    self.preview_label.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                self.preview_label.setPixmap(scaled_pixmap)
                self.preview_label.setText("")
            else:
                self.preview_label.setText("无法加载图片")
                self.preview_label.setPixmap(QPixmap())
        except Exception as e:
            logger.error(f"加载图片预览失败: {e}")
            self.preview_label.setText("预览加载失败")
    
    def _update_status(self):
        """更新状态"""
        has_url = bool(self.url_input.text().strip())
        has_image = bool(self.image_input.text().strip())
        
        if has_url and has_image:
            self.status_label.setText("就绪")
            self.start_btn.setEnabled(True)
        else:
            self.status_label.setText("请填写视频链接和选择用户图片")
            self.start_btn.setEnabled(False)
    
    def _start_replication(self):
        """开始复刻"""
        # 获取输入
        video_url = self.url_input.text().strip()
        user_image = self.image_input.text().strip()
        output_path = self.output_input.text().strip()
        
        # 验证输入
        if not video_url:
            QMessageBox.warning(self, "警告", "请输入视频链接")
            return
        
        if not user_image or not os.path.exists(user_image):
            QMessageBox.warning(self, "警告", "请选择有效的用户图片")
            return
        
        # 设置默认输出路径
        if not output_path:
            output_dir = Path(user_image).parent
            output_filename = f"replicated_{Path(user_image).stem}.mp4"
            output_path = str(output_dir / output_filename)
            self.output_input.setText(output_path)
        
        # 创建配置
        config = ReplicationConfig(
            rewrite_style=self.style_combo.currentData(),
            face_swap_config=None,  # 使用默认配置
            video_edit_config=None,  # 使用默认配置
            keep_temp_files=self.keep_temp_check.isChecked()
        )
        
        # 禁用控件
        self._set_controls_enabled(False)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        
        # 清空日志
        self.log_text.clear()
        self._log_message("开始视频复刻...")
        
        # 重置进度条
        self.progress_bar.setValue(0)
        
        # 创建工作线程
        self.worker_thread = WorkerThread(
            self.replicator,
            video_url,
            user_image,
            output_path,
            config
        )
        
        # 连接信号
        self.worker_thread.progress.connect(self._update_progress)
        self.worker_thread.message.connect(self._log_message)
        self.worker_thread.finished.connect(self._on_replication_finished)
        self.worker_thread.error.connect(self._on_replication_error)
        
        # 启动线程
        self.worker_thread.start()
    
    def _stop_replication(self):
        """停止复刻"""
        if hasattr(self, 'worker_thread') and self.worker_thread.isRunning():
            self.worker_thread.terminate()
            self.worker_thread.wait()
            self._log_message("用户中断处理")
            self._set_controls_enabled(True)
            self.stop_btn.setEnabled(False)
    
    def _update_progress(self, value):
        """更新进度"""
        self.progress_bar.setValue(value)
    
    def _log_message(self, message):
        """记录日志"""
        self.log_text.append(message)
        # 滚动到底部
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def _on_replication_finished(self, result):
        """复刻完成"""
        if result['success']:
            self._log_message(f"复刻成功! 输出文件: {result['output_path']}")
            self._log_message(f"处理时间: {result['processing_time']:.2f}秒")
            
            # 显示成功消息
            QMessageBox.information(
                self,
                "成功",
                f"视频复刻完成!\n\n"
                f"输出文件: {result['output_path']}\n"
                f"处理时间: {result['processing_time']:.2f}秒"
            )
            
            # 更新进度条
            self.progress_bar.setValue(100)
            
        else:
            self._log_message(f"复刻失败: {result.get('error', '未知错误')}")
            
            # 显示错误消息
            QMessageBox.critical(
                self,
                "错误",
                f"视频复刻失败!\n\n错误信息: {result.get('error', '未知错误')}"
            )
        
        # 恢复控件状态
        self._set_controls_enabled(True)
        self.stop_btn.setEnabled(False)
    
    def _on_replication_error(self, error_message):
        """复刻错误"""
        self._log_message(f"处理错误: {error_message}")
        
        QMessageBox.critical(
            self,
            "错误",
            f"处理过程中发生错误:\n\n{error_message}"
        )
        
        # 恢复控件状态
        self._set_controls_enabled(True)
        self.stop_btn.setEnabled(False)
    
    def _set_controls_enabled(self, enabled):
        """设置控件启用状态"""
        self.url_input.setEnabled(enabled)
        self.image_input.setEnabled(enabled)
        self.image_browse_btn.setEnabled(enabled)
        self.output_input.setEnabled(enabled)
        self.output_browse_btn.setEnabled(enabled)
        self.style_combo.setEnabled(enabled)
        self.face_swap_check.setEnabled(enabled)
        self.blend_spin.setEnabled(enabled)
        self.subtitle_check.setEnabled(enabled)
        self.fontsize_spin.setEnabled(enabled)
        self.keep_temp_check.setEnabled(enabled)
        self.start_btn.setEnabled(enabled)
    
    def closeEvent(self, event):
        """关闭事件"""
        # 停止工作线程
        if hasattr(self, 'worker_thread') and self.worker_thread.isRunning():
            self.worker_thread.terminate()
            self.worker_thread.wait()
        
        event.accept()


if __name__ ==